import httpx
from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Check that REPLICATE_API_TOKEN is loaded and accepted by Replicate."

    def handle(self, *args, **opts):
        if not settings.REPLICATE_API_TOKEN:
            self.stdout.write(
                self.style.ERROR("REPLICATE_API_TOKEN is empty. Check your .env file.")
            )
            return

        self.stdout.write(f"Token loaded, starts with {settings.REPLICATE_API_TOKEN[:4]}")

        try:
            res = httpx.get(
                f"https://api.replicate.com/v1/models/{settings.REPLICATE_MODEL}",
                headers={"Authorization": f"Bearer {settings.REPLICATE_API_TOKEN}"},
                timeout=30,
            )
        except httpx.HTTPError as exc:
            self.stdout.write(self.style.ERROR(f"Could not reach Replicate: {exc}"))
            return

        if res.status_code == 401:
            self.stdout.write(self.style.ERROR("Replicate rejected the token. Create a new one."))
        elif res.status_code == 404:
            self.stdout.write(self.style.ERROR(f"Model {settings.REPLICATE_MODEL} was not found."))
        elif res.is_success:
            self.stdout.write(
                self.style.SUCCESS("Replicate accepted the token and found the model.")
            )
        else:
            self.stdout.write(self.style.ERROR(f"Unexpected status {res.status_code}"))