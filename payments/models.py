import uuid

from django.db import models


class Payment(models.Model):
    """One checkout attempt. The credits and amount are frozen at creation time,
    so later price changes never affect an in-flight payment."""

    class Status(models.TextChoices):
        PENDING = "pending"
        SUCCEEDED = "succeeded"
        FAILED = "failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField(db_index=True, help_text="Supabase auth user id.")
    pack_id = models.CharField(max_length=64)
    credits = models.PositiveIntegerField()
    amount_kobo = models.PositiveIntegerField()
    currency = models.CharField(max_length=3, default="NGN")
    # Sent to Paystack as the transaction reference and used as the credit ledger reference.
    reference = models.CharField(max_length=100, unique=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.reference} {self.pack_id} {self.status}"
