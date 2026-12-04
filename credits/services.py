"""All credit logic lives here. Views and other apps should only call these functions.

Rules
-----
1. Every balance change is one ledger row plus one atomic update of the wallet.
2. Spending uses a conditional UPDATE (balance >= amount), so two requests racing
   for the last credit cannot both succeed and the balance can never go negative.
3. (wallet, kind, reference) is unique, so retrying a spend, refund, bonus or
   payment webhook with the same reference never applies twice.
4. Generation flow: spend first, call Replicate, and if it fails call refund_spend.
"""

import logging

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone

from .exceptions import InsufficientCredits, TransactionNotFound
from .models import CreditTransaction, Wallet

log = logging.getLogger(__name__)
Kind = CreditTransaction.Kind


def _apply(wallet, delta, kind, reference="", description="", metadata=None):
    """Apply a signed change. Returns (transaction, applied).

    applied is False when the same (wallet, kind, reference) was already recorded,
    in which case the original transaction is returned and nothing changes.
    """
    try:
        with transaction.atomic():
            qs = Wallet.objects.filter(pk=wallet.pk)
            if delta < 0:
                qs = qs.filter(balance__gte=-delta)
            updated = qs.update(balance=F("balance") + delta, updated_at=timezone.now())
            if not updated:
                available = Wallet.objects.values_list("balance", flat=True).get(pk=wallet.pk)
                raise InsufficientCredits(required=-delta, available=available)

            balance_after = Wallet.objects.values_list("balance", flat=True).get(pk=wallet.pk)
            txn = CreditTransaction.objects.create(
                wallet=wallet,
                kind=kind,
                amount=delta,
                balance_after=balance_after,
                reference=reference,
                description=description,
                metadata=metadata or {},
            )
            return txn, True
    except IntegrityError:
        # Duplicate reference: the whole block above was rolled back, so nothing was applied.
        if reference:
            existing = CreditTransaction.objects.filter(
                wallet=wallet, kind=kind, reference=reference
            ).first()
            if existing:
                return existing, False
        raise


def get_or_create_wallet(user_id, email=""):
    """Return the user's wallet. A brand new wallet receives the signup bonus exactly once."""
    wallet = Wallet.objects.filter(user_id=user_id).first()
    if wallet:
        return wallet

    try:
        with transaction.atomic():
            wallet = Wallet.objects.create(user_id=user_id, email=email)
            if settings.FREE_SIGNUP_CREDITS > 0:
                _apply(
                    wallet,
                    settings.FREE_SIGNUP_CREDITS,
                    Kind.SIGNUP_BONUS,
                    reference="signup",
                    description="Free credits on signup",
                )
    except IntegrityError:
        # Another request created the wallet first.
        return Wallet.objects.get(user_id=user_id)

    wallet.refresh_from_db()
    return wallet


def spend_credits(user_id, amount, reference, description="", metadata=None):
    """Charge credits for one generation. `reference` should be the generation id.

    Raises InsufficientCredits if the balance is too low. Calling again with the
    same reference does not charge twice.
    """
    if amount <= 0:
        raise ValueError("amount must be positive")
    if not reference:
        raise ValueError("reference is required so retries are safe")

    wallet = get_or_create_wallet(user_id)
    txn, _ = _apply(wallet, -amount, Kind.SPEND, str(reference), description, metadata)
    return txn


def refund_spend(user_id, reference, reason=""):
    """Give back a previous spend, once. Use when the generation failed."""
    wallet = Wallet.objects.get(user_id=user_id)
    spend = CreditTransaction.objects.filter(
        wallet=wallet, kind=Kind.SPEND, reference=str(reference)
    ).first()
    if not spend:
        raise TransactionNotFound(f"No spend found for reference {reference}")

    txn, _ = _apply(
        wallet,
        -spend.amount,
        Kind.REFUND,
        str(reference),
        reason or "Refund for failed generation",
    )
    return txn


def grant_purchased_credits(user_id, credits, reference, description="Credit purchase", metadata=None):
    """Add paid credits. Call this only after the payment provider confirms payment.

    `reference` is the payment reference, so a repeated webhook adds credits only once.
    """
    if credits <= 0:
        raise ValueError("credits must be positive")
    if not reference:
        raise ValueError("reference is required so webhooks are safe to retry")

    wallet = get_or_create_wallet(user_id)
    txn, _ = _apply(wallet, credits, Kind.PURCHASE, str(reference), description, metadata)
    return txn


def adjust_credits(user_id, delta, reason=""):
    """Manual support or promo adjustment (positive or negative)."""
    if delta == 0:
        raise ValueError("delta must not be zero")
    wallet = get_or_create_wallet(user_id)
    txn, _ = _apply(wallet, delta, Kind.ADJUSTMENT, description=reason)
    return txn
