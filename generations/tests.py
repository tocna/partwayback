import uuid
from datetime import timedelta
from io import BytesIO
from unittest.mock import MagicMock, patch

import fal_client
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone
from PIL import Image
from rest_framework.test import APIClient

from common.authentication import SupabaseUser
from credits import services as credit_services
from credits.models import CreditTransaction, Wallet

from .models import Generation


def image_file(name="photo.png"):
    buf = BytesIO()
    Image.new("RGB", (200, 200), (200, 50, 50)).save(buf, "PNG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")


class GenerationFlowTests(TestCase):
    def setUp(self):
        self.user = uuid.uuid4()
        self.client = APIClient()
        self.client.force_authenticate(user=SupabaseUser(self.user, "a@b.com"))

        self.fal = MagicMock()
        self.fal.submit.return_value.request_id = "req-1"

        patches = [
            patch("generations.services._fal", return_value=self.fal),
            patch("generations.storage.upload"),
            patch("generations.storage.delete"),
            patch(
                "generations.storage.sign_urls",
                side_effect=lambda paths, expires_in=3600: {p: f"https://signed/{p}" for p in paths if p},
            ),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def balance(self):
        return Wallet.objects.get(user_id=self.user).balance

    def post(self, style="bob", file=None, color=None):
        data = {"image": file or image_file(), "style": style}
        if color is not None:
            data["color"] = color
        return self.client.post("/api/generations/", data, format="multipart")

    def test_success_flow(self):
        res = self.post()
        self.assertEqual(res.status_code, 202)
        self.assertEqual(res.json()["status"], "processing")
        self.assertEqual(res.json()["color"], "original")
        self.assertEqual(self.balance(), 1)

        self.fal.status.return_value = MagicMock(spec=fal_client.Completed)
        self.fal.result.return_value = {"images": [{"url": "https://fal/img.jpg"}]}
        with patch("generations.services.httpx.get") as get:
            get.return_value.content = b"jpg-bytes"
            res = self.client.get(f"/api/generations/{res.json()['id']}/")

        self.assertEqual(res.json()["status"], "succeeded")
        self.assertIsNotNone(res.json()["result_url"])
        self.assertEqual(self.balance(), 1)

    def test_color_is_saved_and_used_in_prompt(self):
        res = self.post(style="bob", color="rose_gold")
        self.assertEqual(res.status_code, 202)
        self.assertEqual(res.json()["color"], "rose_gold")
        self.assertEqual(Generation.objects.get().color, "rose_gold")
        prompt = self.fal.submit.call_args.kwargs["arguments"]["prompt"]
        self.assertIn("rose gold", prompt)
        self.assertNotIn("Keep the current hair colour", prompt)

    def test_default_color_keeps_current_colour_in_prompt(self):
        self.post(style="bob")
        prompt = self.fal.submit.call_args.kwargs["arguments"]["prompt"]
        self.assertIn("Keep the current hair colour", prompt)

    def test_unknown_color_rejected_without_charge(self):
        res = self.post(style="bob", color="nope")
        self.assertEqual(res.status_code, 400)
        self.fal.submit.assert_not_called()
        self.assertEqual(Generation.objects.count(), 0)
        self.assertFalse(Wallet.objects.filter(user_id=self.user, balance__lt=2).exists())

    def test_still_processing_keeps_credit_spent(self):
        res = self.post()
        self.fal.status.return_value = MagicMock()  # not Completed
        res = self.client.get(f"/api/generations/{res.json()['id']}/")
        self.assertEqual(res.json()["status"], "processing")
        self.assertEqual(self.balance(), 1)

    def test_fal_submit_failure_refunds(self):
        self.fal.submit.side_effect = RuntimeError("fal down")
        res = self.post()
        self.assertEqual(res.status_code, 502)
        self.assertEqual(self.balance(), 2)
        self.assertEqual(CreditTransaction.objects.filter(kind="refund").count(), 1)
        self.assertEqual(Generation.objects.get().status, "failed")

    def test_result_failure_refunds(self):
        res = self.post()
        self.fal.status.return_value = MagicMock(spec=fal_client.Completed)
        self.fal.result.side_effect = RuntimeError("model error")
        res = self.client.get(f"/api/generations/{res.json()['id']}/")
        self.assertEqual(res.json()["status"], "failed")
        self.assertEqual(self.balance(), 2)

    def test_timeout_refunds(self):
        res = self.post()
        Generation.objects.update(created_at=timezone.now() - timedelta(seconds=10_000))
        res = self.client.get(f"/api/generations/{res.json()['id']}/")
        self.assertEqual(res.json()["status"], "failed")
        self.assertEqual(self.balance(), 2)

    def test_polling_after_failure_never_double_refunds(self):
        res = self.post()
        Generation.objects.update(created_at=timezone.now() - timedelta(seconds=10_000))
        url = f"/api/generations/{res.json()['id']}/"
        self.client.get(url)
        self.client.get(url)
        self.assertEqual(self.balance(), 2)
        self.assertEqual(CreditTransaction.objects.filter(kind="refund").count(), 1)

    def test_no_credits_returns_402_and_does_not_call_fal(self):
        credit_services.adjust_credits(self.user, -2)
        res = self.post()
        self.assertEqual(res.status_code, 402)
        self.fal.submit.assert_not_called()
        self.assertEqual(Generation.objects.count(), 0)

    def test_bad_file_rejected_without_charge(self):
        bad = SimpleUploadedFile("x.png", b"not an image", content_type="image/png")
        res = self.post(file=bad)
        self.assertEqual(res.status_code, 400)
        self.assertFalse(Wallet.objects.filter(user_id=self.user, balance__lt=2).exists())

    def test_unknown_style_rejected(self):
        self.assertEqual(self.post(style="nope").status_code, 400)

    def test_styles_endpoint_lists_styles_and_colors(self):
        data = APIClient().get("/api/generations/styles/").json()
        self.assertGreater(len(data["styles"]), 50)
        self.assertGreater(len(data["colors"]), 30)
        self.assertEqual(data["colors"][0]["id"], "original")

    def test_other_users_cannot_see_generation(self):
        res = self.post()
        other = APIClient()
        other.force_authenticate(user=SupabaseUser(uuid.uuid4(), "x@y.com"))
        self.assertEqual(other.get(f"/api/generations/{res.json()['id']}/").status_code, 404)

    def test_delete_removes_generation(self):
        res = self.post()
        self.fal.status.return_value = MagicMock(spec=fal_client.Completed)
        self.fal.result.return_value = {"images": [{"url": "https://fal/img.jpg"}]}
        with patch("generations.services.httpx.get") as get:
            get.return_value.content = b"jpg"
            self.client.get(f"/api/generations/{res.json()['id']}/")
        gen_id = res.json()["id"]
        self.assertEqual(self.client.delete(f"/api/generations/{gen_id}/").status_code, 204)
        self.assertEqual(Generation.objects.count(), 0)