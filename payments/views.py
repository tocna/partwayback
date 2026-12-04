import json
import logging

from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from . import paystack, services
from .models import Payment
from .packs import CREDIT_PACKS, get_pack

log = logging.getLogger(__name__)


def _serialize(payment: Payment) -> dict:
    return {
        "reference": payment.reference,
        "pack_id": payment.pack_id,
        "credits": payment.credits,
        "amount_naira": payment.amount_kobo // 100,
        "status": payment.status,
        "paid_at": payment.paid_at,
    }


class PackListView(APIView):
    """GET /api/payments/packs/  (public, so the buy screen can load before sign in)."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(
            {
                "packs": [
                    {"id": p.id, "label": p.label, "credits": p.credits, "price_naira": p.price_naira}
                    for p in CREDIT_PACKS.values()
                ]
            }
        )


class CheckoutView(APIView):
    """POST /api/payments/checkout/  json: {"pack_id": "popular"}

    Returns the Paystack payment link. Open it in a browser or webview.
    """

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "checkout"

    def post(self, request):
        pack = get_pack(str(request.data.get("pack_id", "")))
        if not pack:
            return Response({"detail": "Unknown credit pack."}, status=400)

        try:
            payment, url = services.create_checkout(request.user.id, request.user.email, pack)
        except services.CheckoutError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        return Response(
            {"reference": payment.reference, "payment_url": url, "pack_id": pack.id},
            status=status.HTTP_201_CREATED,
        )


class VerifyView(APIView):
    """GET /api/payments/verify/<reference>/

    Fallback if the webhook is slow. Call it when the user returns from Paystack
    and keep polling every few seconds while status is "pending".
    """

    def get(self, request, reference):
        payment = Payment.objects.filter(reference=reference, user_id=request.user.id).first()
        if not payment:
            return Response({"detail": "Payment not found."}, status=404)

        if payment.status == Payment.Status.PENDING:
            try:
                payment = services.fulfill_payment(reference) or payment
            except paystack.PaystackError:
                pass  # Paystack unreachable: report the current state, the client will retry

        return Response(_serialize(payment))


class PaystackWebhookView(APIView):
    """POST /api/payments/webhook/paystack/

    Set this URL in the Paystack dashboard (Settings > API Keys & Webhooks).
    No login here: Paystack calls it, so the HMAC signature is the authentication.
    """

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        raw = request.body  # must be the untouched bytes, so never read request.data first
        if not paystack.verify_signature(raw, request.headers.get("x-paystack-signature", "")):
            return Response(status=status.HTTP_401_UNAUTHORIZED)

        try:
            event = json.loads(raw)
        except ValueError:
            return Response(status=status.HTTP_400_BAD_REQUEST)

        if event.get("event") == "charge.success":
            reference = (event.get("data") or {}).get("reference")
            if reference:
                try:
                    # Re-verifies with Paystack and checks the amount before granting anything.
                    services.fulfill_payment(reference)
                except paystack.PaystackError:
                    # Non-200 makes Paystack retry the webhook later.
                    return Response(status=status.HTTP_503_SERVICE_UNAVAILABLE)

        return Response(status=status.HTTP_200_OK)
