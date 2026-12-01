from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import DomainError
from app.db.base import utcnow
from app.db.session import get_db
from app.modules.auth.models import AuthSession, User
from app.modules.auth.repository import grants
from app.modules.auth.security import decode_access

Db = Annotated[AsyncSession, Depends(get_db)]
bearer = HTTPBearer(auto_error=False)


@dataclass
class Actor:
    user: User
    roles: list[str]
    permissions: set[str]
    user_id: UUID | None = None
    session_id: UUID | None = None

    def __post_init__(self) -> None:
        if self.user_id is None:
            self.user_id = self.user.id

    @property
    def id(self) -> UUID:
        assert self.user_id is not None
        return self.user_id

    @property
    def display_name(self) -> str:
        return (self.user.display_name or self.user.email or "").strip()


async def current_actor(db: Db, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> Actor:
    if credentials is None:
        raise DomainError("UNAUTHENTICATED", "Please sign in", 401)
    user_id, session_id = decode_access(credentials.credentials)
    user = await db.get(User, user_id)
    session = await db.get(AuthSession, session_id)
    if (user is None or not user.is_active or session is None or session.user_id != user_id
            or session.revoked_at is not None or session.expires_at <= utcnow()):
        raise DomainError("UNAUTHENTICATED", "Session expired or invalid", 401)
    roles, permissions = await grants(db, user_id)
    return Actor(user, roles, permissions, user_id=user.id, session_id=session.id)


AuthenticatedActor = Annotated[Actor, Depends(current_actor)]


async def password_ready(actor: AuthenticatedActor) -> Actor:
    if actor.user.must_change_password:
        raise DomainError(
            "PASSWORD_CHANGE_REQUIRED",
            "Change your temporary password before continuing",
            403,
        )
    return actor


CurrentActor = Annotated[Actor, Depends(password_ready)]


def require(permission: str) -> Callable[..., Awaitable[Actor]]:
    async def check(actor: CurrentActor) -> Actor:
        if permission not in actor.permissions:
            raise DomainError("FORBIDDEN", "You do not have permission for this action", 403)
        return actor
    return check
