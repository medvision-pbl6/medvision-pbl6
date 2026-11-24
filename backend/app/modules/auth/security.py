import hashlib
import secrets
from datetime import timedelta
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from starlette.concurrency import run_in_threadpool

from app.core.config import settings
from app.core.errors import DomainError
from app.db.base import utcnow

hasher = PasswordHasher()
DUMMY_HASH = hasher.hash(secrets.token_urlsafe(32))


async def hash_password(password: str) -> str:
    return await run_in_threadpool(hasher.hash, password)


async def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bool(await run_in_threadpool(hasher.verify, password_hash, password))
    except (VerificationError, InvalidHashError):
        return False


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def access_token(user_id: UUID, session_id: UUID) -> str:
    if len(settings.AUTH_SECRET_KEY) < 32:
        raise DomainError("AUTH_CONFIG", "Authentication is not configured", 503)
    now = utcnow()
    return jwt.encode({"sub": str(user_id), "sid": str(session_id), "iat": now,
                       "exp": now + timedelta(minutes=settings.ACCESS_TOKEN_MINUTES),
                       "iss": "medvision", "aud": "medvision-web", "type": "access"},
                      settings.AUTH_SECRET_KEY, algorithm="HS256")


def decode_access(token: str) -> tuple[UUID, UUID]:
    try:
        data = jwt.decode(token, settings.AUTH_SECRET_KEY, algorithms=["HS256"],
                          issuer="medvision", audience="medvision-web",
                          leeway=timedelta(seconds=5),
                          options={"require": ["exp", "iat", "sub", "sid", "type"]})
        if data["type"] != "access":
            raise ValueError("Wrong token type")
        return UUID(data["sub"]), UUID(data["sid"])
    except (jwt.InvalidTokenError, ValueError, KeyError, TypeError):
        raise DomainError("UNAUTHENTICATED", "Session expired or invalid", 401) from None
