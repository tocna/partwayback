import os
import time

import jwt
from django.conf import settings
from django.core.management.base import BaseCommand
from jwt import PyJWKClient


class Command(BaseCommand):
    help = "Diagnose why a Supabase token is rejected. Put the token in the TOKEN env var."

    def handle(self, *args, **opts):
        token = os.environ.get("TOKEN", "").strip()
        if not token:
            self.stdout.write(self.style.ERROR("Set the TOKEN environment variable first."))
            return

        issuer = f"{settings.SUPABASE_URL}/auth/v1"
        self.stdout.write(f"SUPABASE_URL in use: {settings.SUPABASE_URL!r}")

        header = jwt.get_unverified_header(token)
        claims = jwt.decode(token, options={"verify_signature": False})
        now = int(time.time())
        self.stdout.write(f"Algorithm: {header.get('alg')}")
        self.stdout.write(f"Token issuer: {claims.get('iss')}")
        self.stdout.write(f"Expected issuer: {issuer}")
        self.stdout.write(f"Token expires at: {claims.get('exp')}  Server clock now: {now}")
        self.stdout.write(f"Seconds left on token: {claims.get('exp', 0) - now}")

        try:
            key = PyJWKClient(f"{issuer}/.well-known/jwks.json").get_signing_key_from_jwt(token).key
            jwt.decode(
                token,
                key,
                algorithms=[header["alg"]],
                audience="authenticated",
                issuer=issuer,
                leeway=30,
            )
        except Exception as exc:
            self.stdout.write(self.style.ERROR(f"REJECTED: {type(exc).__name__}: {exc}"))
            return

        self.stdout.write(self.style.SUCCESS("Token verified. Authentication will work."))