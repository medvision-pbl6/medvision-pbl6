from typing import Any

import httpx

from app.core.config import settings


async def post_json(base_url: str, path: str, payload: dict[str, Any], key: str) -> bytes:
    if not base_url:
        raise ValueError("Integration service is not configured")
    headers = {"Idempotency-Key": key}
    if settings.INTEGRATION_API_TOKEN:
        headers["Authorization"] = "Bearer " + settings.INTEGRATION_API_TOKEN
    async with (
        httpx.AsyncClient(timeout=settings.INTEGRATION_TIMEOUT_SECONDS, follow_redirects=False) as client,
        client.stream("POST", base_url.rstrip("/") + path, json=payload, headers=headers) as response,
    ):
        response.raise_for_status()
        data = bytearray()
        async for chunk in response.aiter_bytes():
            data.extend(chunk)
            if len(data) > 2 * 1024 * 1024:
                raise ValueError("Integration response is too large")
        return bytes(data)
