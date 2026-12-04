import uuid

from django.db import models
from django.db.models import Q


class Wallet(models.Model):
    """One wallet per Supabase user. `balance` is a cache of the ledger total."""

    user_id = models.UUIDField(unique=True, help_text="Supabase auth user id (the JWT `sub`).")
    email = models.EmailField(blank=True)
    # PositiveIntegerField adds a database CHECK (balance >= 0), so it can never go negative.
    balance = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.user_id} ({self.balance})"


class CreditTransaction(models.Model):
    """Append only ledger. Every balance change is exactly one row here."""

    class Kind(models.TextChoices):
        SIGNUP_BONUS = "signup_bonus"
        SPEND = "spend"
        REFUND = "refund"
        PURCHASE = "purchase"
        ADJUSTMENT = "adjustment"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    wallet = models.ForeignKey(Wallet, on_delete=models.PROTECT, related_name="transactions")
    kind = models.CharField(max_length=20, choices=Kind.choices)
    amount = models.IntegerField(help_text="Signed. Negative for spends.")
    balance_after = models.PositiveIntegerField()
    # Idempotency key: a generation id, a payment reference, etc.
    reference = models.CharField(max_length=128, blank=True)
    description = models.CharField(max_length=255, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["wallet", "-created_at"])]
        constraints = [
            # The same (wallet, kind, reference) can only ever be recorded once.
            # This is what makes spends, refunds, bonuses and webhooks safe to retry.
            models.UniqueConstraint(
                fields=["wallet", "kind", "reference"],
                condition=~Q(reference=""),
                name="uniq_wallet_kind_reference",
            ),
            models.CheckConstraint(condition=~Q(amount=0), name="credit_txn_nonzero_amount"),
        ]

    def __str__(self) -> str:
        return f"{self.kind} {self.amount:+d}"
