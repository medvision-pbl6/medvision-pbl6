from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import func, or_, select

from app.core.errors import DomainError
from app.core.rate_limit import client_ip, enforce_rate_limit
from app.db.base import utcnow
from app.modules.audit.service import record
from app.modules.auth.dependencies import Actor, Db, require
from app.modules.hospital.models import Department
from app.modules.public_content.models import HospitalProfile, PublicPost
from app.modules.public_content.schemas import HospitalProfileInput, PublicPostInput
from app.repositories.common import get_row, serialize

router = APIRouter(tags=["public-content"])
ContentAdmin = Annotated[Actor, Depends(require("hospital.admin"))]


def public_filter():
    now = utcnow()
    return (
        PublicPost.status == "PUBLISHED",
        PublicPost.published_at.is_not(None),
        PublicPost.published_at <= now,
        or_(PublicPost.expires_at.is_(None), PublicPost.expires_at > now),
    )


def public_profile(row: HospitalProfile) -> dict[str, Any]:
    return {key: getattr(row, key) for key in (
        "id", "name_vi", "name_en", "summary_vi", "summary_en", "address", "phone",
        "email", "opening_hours_vi", "opening_hours_en", "updated_at",
    )}


def public_post_projection(row: PublicPost) -> dict[str, Any]:
    return {key: getattr(row, key) for key in (
        "id", "slug", "kind", "title_vi", "title_en", "summary_vi", "summary_en",
        "body_vi", "body_en", "status", "priority", "published_at", "expires_at", "updated_at",
    )}


@router.get("/public/content")
async def public_content(request: Request, db: Db) -> dict[str, Any]:
    await enforce_rate_limit(f"public_content_ip:{client_ip(request)}", 240, 60)
    profile = await db.scalar(select(HospitalProfile).where(HospitalProfile.key == "default"))
    posts = await db.scalars(
        select(PublicPost).where(*public_filter())
        .order_by(PublicPost.published_at.desc()).limit(12)
    )
    department_rows = await db.scalars(
        select(Department).where(Department.is_active.is_(True), Department.kind == "CLINICAL")
        .order_by(Department.name_vi).limit(12)
    )
    departments = list(dict.fromkeys(
        (department.name_vi, department.name_en) for department in department_rows
    ))
    return {
        "profile": public_profile(profile) if profile else None,
        "posts": [public_post_projection(post) for post in posts],
        "departments": [
            {"name_vi": name_vi, "name_en": name_en}
            for name_vi, name_en in departments
        ],
        "refreshed_at": utcnow(),
    }


@router.get("/public/posts/{slug}")
async def public_post(slug: str, request: Request, db: Db) -> dict[str, Any]:
    await enforce_rate_limit(f"public_post_ip:{client_ip(request)}", 240, 60)
    post = await db.scalar(select(PublicPost).where(PublicPost.slug == slug, *public_filter()))
    if post is None:
        raise DomainError("NOT_FOUND", "Published article not found", 404)
    return public_post_projection(post)


@router.get("/admin/public-content/profile")
async def admin_profile(db: Db, actor: ContentAdmin) -> dict[str, Any] | None:
    row = await db.scalar(select(HospitalProfile).where(HospitalProfile.key == "default"))
    return serialize(row) if row else None


@router.put("/admin/public-content/profile")
async def save_profile(payload: HospitalProfileInput, request: Request, db: Db,
                       actor: ContentAdmin) -> dict[str, Any]:
    row = await db.scalar(select(HospitalProfile).where(HospitalProfile.key == "default").with_for_update())
    if row is None:
        row = HospitalProfile(key="default", updated_by=actor.id, **payload.model_dump())
        db.add(row)
        await db.flush()
        action = "public_content.profile.create"
    else:
        for key, value in payload.model_dump().items():
            setattr(row, key, value)
        row.updated_by = actor.id
        action = "public_content.profile.update"
    record(db, actor.id, action, "hospital_profile", row.id, request=request)
    await db.commit()
    return serialize(row)


@router.get("/admin/public-content/posts")
async def admin_posts(db: Db, actor: ContentAdmin, status: str | None = Query(None),
                      page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)) -> dict[str, Any]:
    statement = select(PublicPost)
    if status:
        if status not in {"DRAFT", "PUBLISHED", "ARCHIVED"}:
            raise DomainError("INVALID_STATUS", "Unsupported post status", 422)
        statement = statement.where(PublicPost.status == status)
    total = await db.scalar(select(func.count()).select_from(statement.subquery()))
    rows = await db.scalars(statement.order_by(PublicPost.updated_at.desc())
                            .offset((page - 1) * page_size).limit(page_size))
    return {"items": [serialize(row) for row in rows], "total": total,
            "page": page, "page_size": page_size}


@router.post("/admin/public-content/posts", status_code=201)
async def create_post(payload: PublicPostInput, request: Request, db: Db,
                      actor: ContentAdmin) -> dict[str, Any]:
    if await db.scalar(select(PublicPost.id).where(PublicPost.slug == payload.slug)):
        raise DomainError("SLUG_EXISTS", "Slug is already in use", 409)
    row = PublicPost(**payload.model_dump(), status="DRAFT", created_by=actor.id, updated_by=actor.id)
    db.add(row)
    await db.flush()
    record(db, actor.id, "public_content.post.create", "public_post", row.id, request=request)
    await db.commit()
    return serialize(row)


@router.put("/admin/public-content/posts/{post_id}")
async def update_post(post_id: UUID, payload: PublicPostInput, request: Request, db: Db,
                      actor: ContentAdmin) -> dict[str, Any]:
    row = await get_row(db, PublicPost, post_id, lock=True)
    duplicate = await db.scalar(select(PublicPost.id).where(
        PublicPost.slug == payload.slug, PublicPost.id != post_id))
    if duplicate:
        raise DomainError("SLUG_EXISTS", "Slug is already in use", 409)
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    row.updated_by = actor.id
    record(db, actor.id, "public_content.post.update", "public_post", row.id, request=request)
    await db.commit()
    return serialize(row)


@router.post("/admin/public-content/posts/{post_id}/publish")
async def publish_post(post_id: UUID, request: Request, db: Db,
                       actor: ContentAdmin) -> dict[str, Any]:
    row = await get_row(db, PublicPost, post_id, lock=True)
    if row.expires_at is not None and row.expires_at <= utcnow():
        raise DomainError("POST_EXPIRED", "Set a future expiry before publishing", 409)
    row.status = "PUBLISHED"
    row.published_at = utcnow()
    row.updated_by = actor.id
    record(db, actor.id, "public_content.post.publish", "public_post", row.id, request=request)
    await db.commit()
    return serialize(row)


@router.post("/admin/public-content/posts/{post_id}/unpublish")
async def unpublish_post(post_id: UUID, request: Request, db: Db,
                         actor: ContentAdmin) -> dict[str, Any]:
    row = await get_row(db, PublicPost, post_id, lock=True)
    row.status = "DRAFT"
    row.published_at = None
    row.updated_by = actor.id
    record(db, actor.id, "public_content.post.unpublish", "public_post", row.id, request=request)
    await db.commit()
    return serialize(row)


@router.post("/admin/public-content/posts/{post_id}/archive")
async def archive_post(post_id: UUID, request: Request, db: Db,
                       actor: ContentAdmin) -> dict[str, Any]:
    row = await get_row(db, PublicPost, post_id, lock=True)
    row.status = "ARCHIVED"
    row.updated_by = actor.id
    record(db, actor.id, "public_content.post.archive", "public_post", row.id, request=request)
    await db.commit()
    return serialize(row)
