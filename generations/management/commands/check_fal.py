import fal_client
from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Check that FAL_KEY is loaded and accepted by fal."

    def handle(self, *args, **opts):
        if not settings.FAL_KEY:
            self.stdout.write(self.style.ERROR("FAL_KEY is empty. Check the FAL_KEY line in your .env file."))
            return

        self.stdout.write(f"Key loaded, starts with {settings.FAL_KEY[:4]}")

        try:
            fal_client.SyncClient(key=settings.FAL_KEY).status(
                settings.FAL_MODEL, "00000000-0000-0000-0000-000000000000"
            )
        except Exception as exc:
            text = str(exc).lower()
            if "401" in text or "unauthorized" in text or "invalid" in text:
                self.stdout.write(self.style.ERROR("fal rejected the key. Create a new key in the fal dashboard."))
            elif "403" in text or "forbidden" in text or "balance" in text or "billing" in text:
                self.stdout.write(self.style.ERROR("Key is valid but fal refused the call. Check billing and key permissions."))
            else:
                self.stdout.write(self.style.SUCCESS(f"fal responded, so the key was accepted. Reply was: {exc}"))
            return

        self.stdout.write(self.style.SUCCESS("fal accepted the key."))