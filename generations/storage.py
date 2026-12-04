"""Private Supabase Storage helpers. Uses the service key, so server side only."""

import httpx
from django.conf import settings


class StorageError(Exception):
    pass


def _base() -> str:
    return f"{settings.SUPABASE_URL}/storage/v1"


def _headers(extra: dict | None = None) -> dict:
    key = settings.SUPABASE_SERVICE_KEY
    headers = {"apikey": key}
    # Legacy service_role keys are JWTs and also go in Authorization.
    # New sb_secret_ keys are not JWTs, so they go in apikey only.
    if not key.startswith("sb_"):
        headers["Authorization"] = f"Bearer {key}"
    if extra:
        headers.update(extra)
    return headers


def _check(response: httpx.Response) -> None:
    if response.status_code >= 400:
        raise StorageError(f"Storage request failed with status {response.status_code}")


def upload(path: str, data: bytes, content_type: str = "image/jpeg") -> None:
    response = httpx.post(
        f"{_base()}/object/{settings.SUPABASE_BUCKET}/{path}",
        content=data,
        headers=_headers({"Content-Type": content_type, "x-upsert": "true"}),
        timeout=60,
    )
    _check(response)


def sign_urls(paths: list[str], expires_in: int = 3600) -> dict[str, str]:
    """Return {path: temporary url} using one batched request."""
    paths = [p for p in paths if p]
    if not paths:
        return {}
    response = httpx.post(
        f"{_base()}/object/sign/{settings.SUPABASE_BUCKET}",
        json={"expiresIn": expires_in, "paths": paths},
        headers=_headers(),
        timeout=30,
    )
    _check(response)
    urls = {}
    for item in response.json():
        if item.get("signedURL"):
            urls[item["path"]] = f"{_base()}{item['signedURL']}"
    return urls


def delete(paths: list[str]) -> None:
    paths = [p for p in paths if p]
    if not paths:
        return
    response = httpx.request(
        "DELETE",
        f"{_base()}/object/{settings.SUPABASE_BUCKET}",
        json={"prefixes": paths},
        headers=_headers(),
        timeout=30,
    )
    _check(response)