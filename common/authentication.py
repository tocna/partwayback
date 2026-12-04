"""Verify Supabase Auth access tokens (JWTs) on incoming API requests.

The frontend signs users in with Supabase Auth and sends the access token as
`Authorization: Bearer <token>`. Django never sees passwords. It only verifies
the token and reads the user id (`sub`) from it.
"""

import functools
import logging
import uuid

import jwt
from django.conf import settings
from jwt import PyJWKClient
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

log = logging.getLogger(__name__)

# Seconds of clock difference tolerated between this server and Supabase.
CLOCK_LEEWAY_SECONDS = 30


class SupabaseUser:
    """Minimal stand-in for a Django user. Supabase owns the real user record."""

    is_authenticated = True
    is_anonymous = False

    def __init__(self, user_id: uuid.UUID, email: str = ""):
        self.id = user_id
        self.pk = user_id
        self.email = email

    def __str__(self) -> str:
        return str(self.id)


@functools.lru_cache(maxsize=4)
def _jwks_client(url: str) -> PyJWKClient:
    return PyJWKClient(url, cache_keys=True, lifespan=3600)


def decode_supabase_token(token: str) -> dict:
    issuer = f"{settings.SUPABASE_URL}/auth/v1" if settings.SUPABASE_URL else None
    try:
        alg = jwt.get_unverified_header(token).get("alg")

        if alg == "HS256":
            # Legacy projects: tokens signed with the shared JWT secret.
            if not settings.SUPABASE_JWT_SECRET:
                raise AuthenticationFailed("This token type is not accepted by the server.")
            key = settings.SUPABASE_JWT_SECRET
            algorithms = ["HS256"]
        elif alg in ("ES256", "RS256"):
            # Newer projects: asymmetric signing keys published at the JWKS endpoint.
            if not issuer:
                raise AuthenticationFailed("Server authentication is not configured.")
            client = _jwks_client(f"{issuer}/.well-known/jwks.json")
            key = client.get_signing_key_from_jwt(token).key
            algorithms = [alg]
        else:
            raise AuthenticationFailed("Unsupported token algorithm.")

        return jwt.decode(
            token,
            key,
            algorithms=algorithms,
            audience="authenticated",
            issuer=issuer,
            leeway=CLOCK_LEEWAY_SECONDS,
            options={"require": ["exp", "sub"]},
        )
    except jwt.PyJWTError as exc:
        # The client only sees a generic message. The real reason goes to the server log.
        log.warning("JWT rejected: %s: %s", type(exc).__name__, exc)
        raise AuthenticationFailed("Invalid or expired token.")


class SupabaseJWTAuthentication(BaseAuthentication):
    def authenticate(self, request):
        parts = get_authorization_header(request).split()
        if not parts or parts[0].lower() != b"bearer":
            return None
        if len(parts) != 2:
            raise AuthenticationFailed("Invalid Authorization header.")

        claims = decode_supabase_token(parts[1].decode("utf-8", errors="ignore"))

        # Anonymous sign-ins must not be able to farm free credits.
        if claims.get("is_anonymous"):
            raise AuthenticationFailed("Please sign in with an account.")

        try:
            user_id = uuid.UUID(claims["sub"])
        except (ValueError, TypeError):
            raise AuthenticationFailed("Invalid token subject.")

        # NOTE: user_metadata is client-editable, so this check is not secure.
        # Prefer enabling "Confirm email" in Supabase instead.
        if settings.REQUIRE_VERIFIED_EMAIL:
            verified = (claims.get("user_metadata") or {}).get("email_verified")
            if verified is not True:
                raise AuthenticationFailed("Please confirm your email address first.")

        return SupabaseUser(user_id, claims.get("email") or ""), claims

    def authenticate_header(self, request):
        return 'Bearer realm="api"'