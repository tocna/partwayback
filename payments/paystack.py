"""Thin Paystack client. Server side only: the secret key never goes to the app."""

import hashlib
import hmac

import httpx
from django.conf import settings

API = "https://api.paystack.co"


class PaystackError(Exception):
    pass


def _headers() -> dict:
    return {"Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}"}


def verify_signature(raw_body: bytes, signature: str) -> bool:
    """Paystack signs the raw request body with HMAC SHA512 using your secret key."""
    if not settings.PAYSTACK_SECRET_KEY or not signature:
        return False
    expected = hmac.new(
        settings.PAYSTACK_SECRET_KEY.encode(), raw_body, hashlib.sha512
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def initialize_transaction(email: str, amount_kobo: int, reference: str, metadata: dict | None = None) -> dict:
    payload = {
        "email": email,
        "amount": amount_kobo,
        "currency": "NGN",
        "reference": reference,
        "metadata": metadata or {},
    }
    if settings.PAYSTACK_CALLBACK_URL:
        payload["callback_url"] = settings.PAYSTACK_CALLBACK_URL
    try:
        res = httpx.post(f"{API}/transaction/initialize", json=payload, headers=_headers(), timeout=30)
        body = res.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise PaystackError("Could not reach Paystack.") from exc
    if res.status_code >= 400 or not body.get("status"):
        raise PaystackError(body.get("message", "Paystack rejected the request."))
    return body["data"]  # authorization_url, access_code, reference


def verify_transaction(reference: str) -> dict:
    """Ask Paystack directly what happened to this reference. This is the source of truth."""
    try:
        res = httpx.get(f"{API}/transaction/verify/{reference}", headers=_headers(), timeout=30)
        body = res.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise PaystackError("Could not reach Paystack.") from exc
    if res.status_code == 404:
        return {"status": "not_found"}
    if res.status_code >= 400 or not body.get("status"):
        raise PaystackError(body.get("message", "Paystack verification failed."))
    return body["data"]  # status, amount, currency, reference, ...
