import uuid

from django.db import models


class Generation(models.Model):
    class Status(models.TextChoices):
        PROCESSING = "processing"
        SUCCEEDED = "succeeded"
        FAILED = "failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField(db_index=True, help_text="Supabase auth user id.")
    style = models.CharField(max_length=64)
    color = models.CharField(max_length=64, default="original")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PROCESSING)
    cost = models.PositiveIntegerField()
    original_path = models.CharField(max_length=255, blank=True)
    result_path = models.CharField(max_length=255, blank=True)
    fal_request_id = models.CharField(max_length=128, blank=True)
    error = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user_id", "-created_at"])]

    def __str__(self) -> str:
        return f"{self.id} {self.style} {self.color} {self.status}"