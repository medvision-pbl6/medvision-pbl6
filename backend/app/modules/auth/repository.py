from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import Permission, Role, RolePermission, User, UserRole


async def by_email(db: AsyncSession, email: str) -> User | None:
    return await db.scalar(select(User).where(User.email == email.lower()))


async def grants(db: AsyncSession, user_id: UUID) -> tuple[list[str], set[str]]:
    roles = list((await db.scalars(select(Role.name).join(UserRole, UserRole.role_id == Role.id)
                                  .where(UserRole.user_id == user_id))).all())
    permissions = set((await db.scalars(select(Permission.code)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(UserRole, UserRole.role_id == RolePermission.role_id)
        .where(UserRole.user_id == user_id))).all())
    return roles, permissions
