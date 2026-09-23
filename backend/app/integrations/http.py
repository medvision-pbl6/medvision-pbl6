from typing import Any

import httpx

from app.core.config import settings


async def post_json(base_url: str, path: str, payload: dict[str, Any], key: str, *, timeout: int | None = None,
                    token: str | None = None, max_bytes: int = 2 * 1024 * 1024) -> bytes:
    if not base_url:
        raise ValueError("Integration service is not configured")
    headers = {"Idempotency-Key": key, "X-Request-ID": key}
    secret = settings.INTEGRATION_API_TOKEN if token is None else token
    if secret:
        headers["Authorization"] = "Bearer " + secret
    async with (
        httpx.AsyncClient(timeout=httpx.Timeout(timeout or settings.INTEGRATION_TIMEOUT_SECONDS, connect=5), follow_redirects=False) as client,
        client.stream("POST", base_url.rstrip("/") + path, json=payload, headers=headers) as response,
    ):
        response.raise_for_status()
        data = bytearray()
        async for chunk in response.aiter_bytes():
            data.extend(chunk)
            if len(data) > max_bytes:
                raise ValueError("Integration response is too large")
        return bytes(data)
