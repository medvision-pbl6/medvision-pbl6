from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import delete, func, or_, select, text, update

from app.core.config import settings
from app.core.errors import DomainError
from app.db.base import utcnow
from app.modules.ai_results.models import AIJob, AIRun, ModelVersion, ThresholdVersion
from app.modules.audit.models import AuditLog
from app.modules.audit.service import record
from app.modules.auth.dependencies import Actor, Db, require
from app.modules.auth.models import (
    AuthSession,
    Permission,
    Role,
    RolePermission,
    User,
    UserRole,
)
from app.modules.auth.repository import grants
from app.modules.auth.schemas import LoginInput
from app.modules.auth.security import hash_password
from app.modules.imaging.models import ImagingInstance
from app.modules.studies.models import Study
from app.repositories.common import get_row, serialize

router = APIRouter(prefix="/admin", tags=["admin"])
Admin = Annotated[Actor, Depends(require("admin.manage"))]
RoleName = Literal[
    "PATIENT",
    "RECEPTIONIST",
    "STAFF",
    "DOCTOR",
    "LAB_STAFF",
    "IMAGING_STAFF",
    "CASHIER",
    "PHARMACIST",
    "INPATIENT_STAFF",
    "ADMIN",
]


class UserInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(min_length=3, max_length=254)
    display_name: str = Field(min_length=1, max_length=150)
    password: str = Field(min_length=12, max_length=128)
    roles: list[RoleName] = Field(min_length=1, max_length=10)

    @field_validator("email")
    @classmethod
    def email_valid(cls, value: str) -> str:
        return LoginInput.normalize_email(value)

    @field_validator("roles")
    @classmethod
    def deduplicate_roles(cls, value: list[RoleName]) -> list[RoleName]:
        return list(dict.fromkeys(value))


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    display_name: str = Field(min_length=1, max_length=150)
    is_active: bool
    roles: list[RoleName] = Field(min_length=1, max_length=10)
    password: str | None = Field(default=None, min_length=12, max_length=128)

    @field_validator("roles")
    @classmethod
    def deduplicate_roles(cls, value: list[RoleName]) -> list[RoleName]:
        return list(dict.fromkeys(value))


async def set_roles(db: Db, user: User, names: list[str]) -> None:
    roles = list(await db.scalars(select(Role).where(Role.name.in_(names))))
    if {role.name for role in roles} != set(names):
        raise DomainError("INVALID_ROLE", "Role is not configured", 422)
    await db.execute(delete(UserRole).where(UserRole.user_id == user.id))
    for role in roles:
        db.add(UserRole(user_id=user.id, role_id=role.id))


@router.get("/users")
async def users(db: Db, actor: Admin, q: str = Query("", max_length=100),
                page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)) -> dict[str, Any]:
    statement = select(User)
    if q.strip():
        statement = statement.where(or_(User.email.ilike(f"%{q}%"), User.display_name.ilike(f"%{q}%")))
    total = await db.scalar(select(func.count()).select_from(statement.subquery()))
    rows = list(await db.scalars(statement.order_by(User.email).offset((page - 1) * page_size).limit(page_size)))
    user_ids = [r.id for r in rows]
    roles_by_user: dict[UUID, list[str]] = {}
    if user_ids:
        for uid, role_name in (
            await db.execute(
                select(UserRole.user_id, Role.name)
                .join(Role, Role.id == UserRole.role_id)
                .where(UserRole.user_id.in_(user_ids))
                .order_by(Role.name)
            )
        ).all():
            roles_by_user.setdefault(uid, []).append(role_name)
    return {"items": [{**serialize(row), "roles": roles_by_user.get(row.id, [])} for row in rows],
            "total": total, "page": page, "page_size": page_size}


@router.post("/users", status_code=201)
async def create_user(payload: UserInput, request: Request, db: Db, actor: Admin) -> dict[str, Any]:
    row = User(email=payload.email, display_name=payload.display_name, password_hash=await hash_password(payload.password))
    db.add(row)
    await db.flush()
    await set_roles(db, row, list(payload.roles))
    record(db, actor.id, "admin.user.create", "user", row.id, request=request)
    await db.commit()
    return {**serialize(row), "roles": payload.roles}


@router.patch("/users/{user_id}")
async def update_user(user_id: UUID, payload: UserUpdate, request: Request, db: Db, actor: Admin) -> dict[str, Any]:
    await db.execute(text("SELECT pg_advisory_xact_lock(76190315)"))
    row = await get_row(db, User, user_id, lock=True)
    current_roles, _ = await grants(db, user_id)
    if "ADMIN" in current_roles and (not payload.is_active or "ADMIN" not in payload.roles):
        admins = await db.scalar(select(func.count()).select_from(User).join(UserRole, UserRole.user_id == User.id)
                                 .join(Role, Role.id == UserRole.role_id)
                                 .where(User.is_active.is_(True), Role.name == "ADMIN", User.id != user_id))
        if not admins:
            raise DomainError("LAST_ADMIN", "Keep at least one active administrator")
    row.display_name = payload.display_name
    row.is_active = payload.is_active
    if payload.password is not None:
        row.password_hash = await hash_password(payload.password)
        row.token_version += 1
    await set_roles(db, row, list(payload.roles))
    await db.execute(update(AuthSession).where(AuthSession.user_id == row.id, AuthSession.revoked_at.is_(None))
                      .values(revoked_at=utcnow()))
    record(db, actor.id, "admin.user.update", "user", row.id, request=request)
    await db.commit()
    return {**serialize(row), "roles": payload.roles}


@router.get("/roles")
async def roles(db: Db, actor: Admin) -> list[dict[str, Any]]:
    output = []
    for role in await db.scalars(select(Role).order_by(Role.name)):
        permissions = await db.scalars(select(Permission.code).join(RolePermission, RolePermission.permission_id == Permission.id)
                                        .where(RolePermission.role_id == role.id).order_by(Permission.code))
        output.append({**serialize(role), "permissions": list(permissions)})
    return output


@router.get("/audit")
async def audit(db: Db, actor: Annotated[Actor, Depends(require("audit.read"))],
                action: str = Query("", max_length=100), study_id: UUID | None = None,
                page: int = Query(1, ge=1), page_size: int = Query(50, ge=1, le=100)) -> dict[str, Any]:
    statement = select(AuditLog).where(AuditLog.action.ilike(f"%{action}%"))
    if study_id:
        statement = statement.where(AuditLog.study_id == study_id)
    total = await db.scalar(select(func.count()).select_from(statement.subquery()))
    rows = await db.scalars(statement.order_by(AuditLog.created_at.desc()).offset((page - 1) * page_size).limit(page_size))
    return {"items": [serialize(row) for row in rows], "total": total, "page": page, "page_size": page_size}


@router.get("/dashboard")
async def dashboard(db: Db, actor: Admin) -> dict[str, Any]:
    statuses = (await db.execute(select(Study.status, func.count()).group_by(Study.status))).all()
    jobs = (await db.execute(select(AIJob.status, func.count()).group_by(AIJob.status))).all()
    return {"users": await db.scalar(select(func.count()).select_from(User)),
            "studies": {status: count for status, count in statuses}, "ai_jobs": {status: count for status, count in jobs},
            "image_bytes": await db.scalar(select(func.coalesce(func.sum(ImagingInstance.size_bytes), 0))),
            "integration_mode": settings.INTEGRATION_MODE,
            "ai_provider": settings.ai_provider, "hermes_provider": settings.hermes_provider,
            "ai_configured": bool(settings.AI_SERVICE_BASE_URL), "hermes_configured": bool(settings.HERMES_SERVICE_BASE_URL),
            "models": [serialize(row) for row in await db.scalars(select(ModelVersion))],
            "thresholds": [serialize(row) for row in await db.scalars(select(ThresholdVersion))]}


@router.get("/permissions")
async def permissions(db: Db, actor: Admin) -> list[dict[str, Any]]:
    output = []
    for permission in await db.scalars(select(Permission).order_by(Permission.code)):
        names = await db.scalars(select(Role.name).join(RolePermission, RolePermission.role_id == Role.id)
                                 .where(RolePermission.permission_id == permission.id).order_by(Role.name))
        output.append({"id": permission.id, "code": permission.code, "roles": list(names)})
    return output


@router.get("/ai-jobs")
async def ai_jobs(db: Db, actor: Admin, q: str = Query("", max_length=100),
                  status: Literal["QUEUED", "PROCESSING", "COMPLETED", "FAILED"] | None = None,
                  page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)) -> dict[str, Any]:
    statement = select(AIJob, Study.code).join(Study, Study.id == AIJob.study_id).where(Study.code.ilike(f"%{q}%"))
    if status:
        statement = statement.where(AIJob.status == status)
    total = await db.scalar(select(func.count()).select_from(statement.subquery()))
    rows = (await db.execute(statement.order_by(AIJob.created_at.desc(), AIJob.id)
                            .offset((page - 1) * page_size).limit(page_size))).all()
    return {"items": [{**serialize(job), "study_code": code} for job, code in rows],
            "total": total, "page": page, "page_size": page_size}


@router.get("/ai-jobs/{job_id}")
async def ai_job(job_id: UUID, db: Db, actor: Admin) -> dict[str, Any]:
    job = await get_row(db, AIJob, job_id)
    study = await get_row(db, Study, job.study_id)
    runs = await db.scalars(select(AIRun).where(AIRun.job_id == job_id).order_by(AIRun.attempt))
    return {**serialize(job), "study_code": study.code, "runs": [serialize(run) for run in runs]}
