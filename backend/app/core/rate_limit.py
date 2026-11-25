"""Shared pooled async Redis rate limiter keyed per running event loop."""
import asyncio
from weakref import WeakKeyDictionary

import redis.asyncio as redis
from fastapi import Request

from app.core.config import settings
from app.core.errors import DomainError

_LUA_INCR_WINDOW = (
    "local n = redis.call('INCR', KEYS[1]); "
    "if n == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end; "
    "return n"
)

_pools: WeakKeyDictionary[asyncio.AbstractEventLoop, redis.ConnectionPool] = WeakKeyDictionary()


def _client() -> redis.Redis:
    loop = asyncio.get_running_loop()
    pool = _pools.get(loop)
    if pool is None:
        pool = redis.ConnectionPool.from_url(settings.REDIS_URL, max_connections=50, decode_responses=True)
        _pools[loop] = pool
    return redis.Redis(connection_pool=pool)


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


async def check_count(key: str) -> int:
    try:
        val = await _client().get(key)
        return int(val) if val is not None else 0
    except redis.RedisError:
        return 0


async def increment_window(
    key: str,
    window_seconds: int,
    *,
    fail_closed_message: str | None = None,
) -> int:
    try:
        count = await _client().eval(_LUA_INCR_WINDOW, 1, key, str(window_seconds))  # type: ignore[misc]
        return int(count)
    except redis.RedisError:
        if fail_closed_message is not None:
            raise DomainError("UNAVAILABLE", fail_closed_message, 503) from None
        return 0


async def enforce_rate_limit(
    key: str,
    limit: int,
    window_seconds: int,
    *,
    rate_message: str = "Too many requests; try again later",
    fail_closed_message: str | None = None,
) -> None:
    count = await increment_window(key, window_seconds, fail_closed_message=fail_closed_message)
    if count > limit:
        raise DomainError("RATE_LIMITED", rate_message, 429)
