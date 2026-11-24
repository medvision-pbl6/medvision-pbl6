import re
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import Permission, Role, RolePermission, User, UserRole
from app.modules.patients.models import Patient


async def by_email(db: AsyncSession, email: str) -> User | None:
    return await db.scalar(select(User).where(User.email == email.lower()))


async def by_identity(db: AsyncSession, identity: str) -> User | None:
    normalized = identity.strip().lower()
    user = await db.scalar(select(User).where(or_(
        func.lower(User.email) == normalized,
        func.lower(User.username) == normalized,
    )))
    if user is not None:
        return user

    cleaned = re.sub(r"[^\d+]", "", identity.strip())
    if cleaned.startswith("+84"):
        cleaned = "0" + cleaned[3:]
    if re.fullmatch(r"0\d{9,10}", cleaned):
        candidates = list((await db.scalars(
            select(Patient).where(
                or_(
                    Patient.phone == cleaned,
                    Patient.phone == identity.strip(),
                    func.replace(func.replace(Patient.phone, " ", ""), "-", "") == cleaned,
                ),
                Patient.user_id.is_not(None),
                Patient.is_active.is_(True),
            )
        )).all())
        if len(candidates) == 1:
            return await db.get(User, candidates[0].user_id)

    return None


async def grants(db: AsyncSession, user_id: UUID) -> tuple[list[str], set[str]]:
    roles = list((await db.scalars(select(Role.name).join(UserRole, UserRole.role_id == Role.id)
                                  .where(UserRole.user_id == user_id))).all())
    permissions = set((await db.scalars(select(Permission.code)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(UserRole, UserRole.role_id == RolePermission.role_id)
        .where(UserRole.user_id == user_id))).all())
    return roles, permissions
