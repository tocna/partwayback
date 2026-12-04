"""Generation lifecycle.

start_generation: spend a credit, store the original, queue the job on fal.
refresh_generation: called on every status poll. If fal is done, store the result.
Any failure refunds the credit exactly once (refund_spend is idempotent).
"""

import logging
from datetime import timedelta

import fal_client
import httpx
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from credits import services as credit_services
from credits.exceptions import InsufficientCredits
from credits.pricing import cost_for_style

from . import storage
from .models import Generation
from .styles import DEFAULT_COLOR, build_prompt

log = logging.getLogger(__name__)
Status = Generation.Status


class GenerationStartError(Exception):
    pass


def _fal() -> fal_client.SyncClient:
    return fal_client.SyncClient(key=settings.FAL_KEY)


def _mark_failed(gen: Generation, message: str) -> Generation:
    gen.status = Status.FAILED
    gen.error = message
    gen.save()
    credit_services.refund_spend(gen.user_id, gen.id, "Refund for failed generation")
    return gen


def start_generation(user_id, email: str, style: str, image_bytes: bytes, color: str = DEFAULT_COLOR) -> Generation:
    cost = cost_for_style(style)
    credit_services.get_or_create_wallet(user_id, email)

    gen = Generation.objects.create(user_id=user_id, style=style, color=color, cost=cost)

    # Spend first. The generation id is the idempotency reference.
    try:
        credit_services.spend_credits(
            user_id, cost, reference=str(gen.id), description=f"Style: {style}, colour: {color}"
        )
    except InsufficientCredits:
        gen.delete()
        raise

    try:
        original_path = f"{user_id}/{gen.id}/original.jpg"
        storage.upload(original_path, image_bytes)
        gen.original_path = original_path

        image_url = storage.sign_urls([original_path], expires_in=3600)[original_path]
        handler = _fal().submit(
            settings.FAL_MODEL,
            arguments={
                "prompt": build_prompt(style, color),
                "image_urls": [image_url],
                "num_images": 1,
                "output_format": "jpeg",
            },
        )
        gen.fal_request_id = handler.request_id
        gen.save()
    except Exception:
        log.exception("Could not start generation %s", gen.id)
        _mark_failed(gen, "Could not start the generation. Your credit was refunded.")
        raise GenerationStartError()

    return gen


def refresh_generation(gen: Generation) -> Generation:
    if gen.status != Status.PROCESSING:
        return gen

    age = timezone.now() - gen.created_at
    timed_out = age > timedelta(seconds=settings.GENERATION_TIMEOUT_SECONDS)

    if not timed_out:
        try:
            status = _fal().status(settings.FAL_MODEL, gen.fal_request_id)
        except Exception:
            log.exception("fal status check failed for %s", gen.id)
            return gen  # transient, the next poll will try again
        if not isinstance(status, fal_client.Completed):
            return gen

    return _settle(gen.pk, timed_out)


def _settle(gen_id, timed_out: bool) -> Generation:
    # The row lock stops two simultaneous polls from finishing the same job twice.
    with transaction.atomic():
        gen = Generation.objects.select_for_update().get(pk=gen_id)
        if gen.status != Status.PROCESSING:
            return gen

        if timed_out:
            return _mark_failed(gen, "The generation timed out. Your credit was refunded.")

        try:
            result = _fal().result(settings.FAL_MODEL, gen.fal_request_id)
            image_url = result["images"][0]["url"]
            response = httpx.get(image_url, timeout=60, follow_redirects=True)
            response.raise_for_status()

            result_path = f"{gen.user_id}/{gen.id}/result.jpg"
            storage.upload(result_path, response.content)
        except Exception:
            log.exception("Finishing generation %s failed", gen.id)
            return _mark_failed(gen, "The generation failed. Your credit was refunded.")

        gen.result_path = result_path
        gen.status = Status.SUCCEEDED
        gen.save()
        return gen


def serialize_many(gens: list[Generation]) -> list[dict]:
    paths = [p for g in gens for p in (g.original_path, g.result_path) if p]
    try:
        urls = storage.sign_urls(paths)
    except (storage.StorageError, httpx.HTTPError):
        log.exception("Could not sign storage urls")
        urls = {}

    return [
        {
            "id": str(g.id),
            "style": g.style,
            "color": g.color,
            "status": g.status,
            "error": g.error,
            "created_at": g.created_at,
            "original_url": urls.get(g.original_path),
            "result_url": urls.get(g.result_path),
        }
        for g in gens
    ]