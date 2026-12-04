"""Payment lifecycle.

create_checkout: freeze pack price into a Payment row, ask Paystack for a pay link.
fulfill_payment: the ONLY place credits are granted. Both the webhook and the
verify endpoint call it. It asks Paystack for the real status and amount, then
grants credits once. Calling it any number of times is safe:
  - the row lock stops two requests finishing the same payment together
  - grant_purchased_credits is idempotent on the payment reference
"""

import logging
import uuid

from django.db import transaction
from django.utils import timezone

from credits import services as credit_services

from . import paystack
from .models import Payment
from .packs import CreditPack

log = logging.getLogger(__name__)
Status = Payment.Status


class CheckoutError(Exception):
    pass


def create_checkout(user_id, email: str, pack: CreditPack) -> tuple[Payment, str]:
    if not email:
        raise CheckoutError("Your account has no email address, which Paystack requires.")

    payment = Payment.objects.create(
        user_id=user_id,
        pack_id=pack.id,
        credits=pack.credits,
        amount_kobo=pack.amount_kobo,
        reference=f"cp_{uuid.uuid4().hex}",
    )
    try:
        data = paystack.initialize_transaction(
            email=email,
            amount_kobo=payment.amount_kobo,
            reference=payment.reference,
            metadata={"user_id": str(user_id), "pack_id": pack.id},
        )
    except paystack.PaystackError as exc:
        log.exception("Paystack initialize failed for %s", payment.reference)
        payment.status = Status.FAILED
        payment.save(update_fields=["status", "updated_at"])
        raise CheckoutError("Could not start the payment. Please try again.") from exc

    return payment, data["authorization_url"]


def fulfill_payment(reference: str) -> Payment | None:
    """Verify with Paystack and grant credits if (and only if) the payment is genuine.

    Returns the Payment, or None if the reference is unknown to us.
    Raises paystack.PaystackError if Paystack could not be reached (caller may retry).
    """
    if not Payment.objects.filter(reference=reference).exists():
        return None

    data = paystack.verify_transaction(reference)  # network call, kept outside the lock

    with transaction.atomic():
        payment = Payment.objects.select_for_update().get(reference=reference)
        if payment.status == Status.SUCCEEDED:
            return payment

        pstatus = data.get("status")
        if pstatus == "success":
            if data.get("amount") != payment.amount_kobo or data.get("currency") != payment.currency:
                # Never grant for a wrong amount. Leave it pending and flag it loudly.
                log.error(
                    "Payment %s amount mismatch: paid %s %s, expected %s %s",
                    reference, data.get("amount"), data.get("currency"),
                    payment.amount_kobo, payment.currency,
                )
                return payment

            credit_services.grant_purchased_credits(
                payment.user_id,
                payment.credits,
                reference=payment.reference,
                description=f"Credit pack: {payment.pack_id}",
                metadata={"provider": "paystack", "pack_id": payment.pack_id},
            )
            payment.status = Status.SUCCEEDED
            payment.paid_at = timezone.now()
            payment.save(update_fields=["status", "paid_at", "updated_at"])
        elif pstatus in ("failed", "abandoned", "reversed"):
            payment.status = Status.FAILED
            payment.save(update_fields=["status", "updated_at"])
        # anything else (pending, ongoing, not_found): leave as is

        return payment
