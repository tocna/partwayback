import hashlib
import hmac
import json
import uuid
from unittest.mock import patch

from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from common.authentication import SupabaseUser
from credits.models import CreditTransaction, Wallet

from . import paystack
from .models import Payment

KEY = "sk_test_abc"


def sign(body: bytes) -> str:
    return hmac.new(KEY.encode(), body, hashlib.sha512).hexdigest()


@override_settings(PAYSTACK_SECRET_KEY=KEY, PAYSTACK_CALLBACK_URL="")
class PaymentFlowTests(TestCase):
    def setUp(self):
        self.user = uuid.uuid4()
        self.client = APIClient()
        self.client.force_authenticate(user=SupabaseUser(self.user, "a@b.com"))

    def balance(self):
        return Wallet.objects.get(user_id=self.user).balance

    def checkout(self, pack="popular"):
        with patch(
            "payments.paystack.initialize_transaction",
            return_value={"authorization_url": "https://paystack.test/pay"},
        ):
            return self.client.post("/api/payments/checkout/", {"pack_id": pack}, format="json")

    def webhook(self, reference, signature=None):
        body = json.dumps({"event": "charge.success", "data": {"reference": reference}}).encode()
        return APIClient().post(
            "/api/payments/webhook/paystack/",
            data=body,
            content_type="application/json",
            HTTP_X_PAYSTACK_SIGNATURE=signature if signature is not None else sign(body),
        )

    def paid(self, payment, **over):
        data = {"status": "success", "amount": payment.amount_kobo, "currency": "NGN"}
        data.update(over)
        return patch("payments.paystack.verify_transaction", return_value=data)

    def test_packs_listed_publicly(self):
        res = APIClient().get("/api/payments/packs/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()["packs"]), 3)

    def test_checkout_uses_server_price(self):
        res = self.checkout("popular")
        self.assertEqual(res.status_code, 201)
        pay = Payment.objects.get()
        self.assertEqual((pay.credits, pay.amount_kobo), (15, 250000))
        self.assertEqual(res.json()["payment_url"], "https://paystack.test/pay")

    def test_unknown_pack_rejected(self):
        self.assertEqual(self.checkout("free-money").status_code, 400)
        self.assertEqual(Payment.objects.count(), 0)

    def test_webhook_grants_credits_once(self):
        ref = self.checkout().json()["reference"]
        pay = Payment.objects.get()
        with self.paid(pay):
            self.assertEqual(self.webhook(ref).status_code, 200)
            self.assertEqual(self.webhook(ref).status_code, 200)  # Paystack retry
        self.assertEqual(self.balance(), 2 + 15)
        self.assertEqual(CreditTransaction.objects.filter(kind="purchase").count(), 1)
        self.assertEqual(Payment.objects.get().status, "succeeded")

    def test_bad_signature_rejected(self):
        ref = self.checkout().json()["reference"]
        self.assertEqual(self.webhook(ref, signature="nope").status_code, 401)
        self.assertEqual(self.webhook(ref, signature="").status_code, 401)
        self.assertFalse(CreditTransaction.objects.filter(kind="purchase").exists())

    def test_wrong_amount_not_granted(self):
        ref = self.checkout().json()["reference"]
        pay = Payment.objects.get()
        with self.paid(pay, amount=100):
            self.webhook(ref)
        self.assertFalse(CreditTransaction.objects.filter(kind="purchase").exists())
        self.assertEqual(Payment.objects.get().status, "pending")

    def test_unsuccessful_status_not_granted(self):
        ref = self.checkout().json()["reference"]
        pay = Payment.objects.get()
        with self.paid(pay, status="abandoned"):
            self.webhook(ref)
        self.assertFalse(CreditTransaction.objects.filter(kind="purchase").exists())
        self.assertEqual(Payment.objects.get().status, "failed")

    def test_unknown_reference_ignored(self):
        self.assertEqual(self.webhook("cp_unknown").status_code, 200)

    def test_verify_fallback_grants_and_does_not_double_grant(self):
        ref = self.checkout().json()["reference"]
        pay = Payment.objects.get()
        with self.paid(pay):
            res = self.client.get(f"/api/payments/verify/{ref}/")
            self.assertEqual(res.json()["status"], "succeeded")
            self.webhook(ref)  # webhook arrives late
            self.client.get(f"/api/payments/verify/{ref}/")
        self.assertEqual(self.balance(), 2 + 15)
        self.assertEqual(CreditTransaction.objects.filter(kind="purchase").count(), 1)

    def test_verify_still_pending_when_paystack_unreachable(self):
        ref = self.checkout().json()["reference"]
        with patch("payments.paystack.verify_transaction", side_effect=paystack.PaystackError("down")):
            res = self.client.get(f"/api/payments/verify/{ref}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "pending")

    def test_cannot_verify_someone_elses_payment(self):
        ref = self.checkout().json()["reference"]
        other = APIClient()
        other.force_authenticate(user=SupabaseUser(uuid.uuid4(), "x@y.com"))
        self.assertEqual(other.get(f"/api/payments/verify/{ref}/").status_code, 404)

    def test_checkout_requires_auth(self):
        self.assertEqual(APIClient().post("/api/payments/checkout/", {"pack_id": "starter"}).status_code, 401)
