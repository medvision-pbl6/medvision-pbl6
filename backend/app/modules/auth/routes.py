import secrets
from datetime import timedelta
from uuid import uuid4

from fastapi import APIRouter, Request, Response
from sqlalchemy import select, update

from app.core.config import settings
from app.core.errors import DomainError
from app.core.rate_limit import (
    check_count,
    client_ip,
    enforce_rate_limit,
    increment_window,
)
from app.db.base import utcnow
from app.modules.audit.service import record
from app.modules.auth.dependencies import AuthenticatedActor, Db
from app.modules.auth.models import AuthSession, PasswordRecoveryRequest, User
from app.modules.auth.repository import by_identity, grants
from app.modules.auth.schemas import (
    ChangePasswordInput,
    LoginInput,
    PasswordRecoveryRequestInput,
    TokenOutput,
    UserOutput,
)
from app.modules.auth.security import (
    DUMMY_HASH,
    access_token,
    digest,
    hash_password,
    verify_password,
)
from app.modules.patients.models import Patient

router = APIRouter(prefix="/auth", tags=["auth"])
COOKIE = "medvision_refresh"


def check_origin(request: Request) -> None:
    if request.headers.get("origin") not in settings.CORS_ORIGINS:
        raise DomainError("FORBIDDEN", "Request origin is not allowed", 403)


async def user_output(db: Db, user: User) -> UserOutput:
    roles, permissions = await grants(db, user.id)
    return UserOutput(id=user.id, email=user.email, username=user.username, display_name=user.display_name,
                      is_active=user.is_active, must_change_password=user.must_change_password,
                      roles=roles, permissions=sorted(permissions))


async def issue(db: Db, user: User, response: Response, family_id=None) -> TokenOutput:
    token = secrets.token_urlsafe(48)
    session = AuthSession(user_id=user.id, family_id=family_id or uuid4(),
                          refresh_digest=digest(token),
                          expires_at=utcnow() + timedelta(days=settings.REFRESH_TOKEN_DAYS))
    db.add(session)
    await db.flush()
    encoded = access_token(user.id, session.id)
    response.set_cookie(COOKIE, token, httponly=True, secure=settings.COOKIE_SECURE,
                        samesite="strict", path="/api/v1/auth",
                        max_age=settings.REFRESH_TOKEN_DAYS * 86400)
    return TokenOutput(access_token=encoded, user=await user_output(db, user))


@router.post("/login", response_model=TokenOutput)
async def login(payload: LoginInput, request: Request, response: Response, db: Db) -> TokenOutput:
    check_origin(request)
    host = client_ip(request)
    identity = digest(payload.email + ":" + host)
    if await check_count(f"login_fail_ip:{host}") >= 20:
        raise DomainError("RATE_LIMITED", "Too many sign-in attempts; try later", 429)
    await enforce_rate_limit(
        f"login:{identity}",
        10,
        900,
        rate_message="Too many sign-in attempts; try later",
        fail_closed_message="Sign-in is temporarily unavailable",
    )
    user = await by_identity(db, payload.email)
    valid = await verify_password(payload.password, user.password_hash if user else DUMMY_HASH)
    if not valid or user is None or not user.is_active:
        await increment_window(f"login_fail_ip:{host}", 900)
        record(db, None, "login.failed", "auth", request=request)
        await db.commit()
        raise DomainError("INVALID_CREDENTIALS", "Invalid email or password", 401)
    result = await issue(db, user, response)
    record(db, user.id, "login", "user", user.id, request=request)
    await db.commit()
    return result


@router.post("/password-recovery-requests", status_code=202)
async def request_password_recovery(payload: PasswordRecoveryRequestInput, request: Request, db: Db) -> dict[str, str]:
    """Record a patient recovery request without disclosing account existence."""
    check_origin(request)
    host = client_ip(request)
    identity = digest(payload.identity + ":" + host)
    await enforce_rate_limit(
        f"password-recovery-ip:{host}",
        20,
        900,
        rate_message="Too many recovery attempts; try later",
        fail_closed_message="Password recovery is temporarily unavailable",
    )
    await enforce_rate_limit(
        f"password-recovery:{identity}",
        5,
        900,
        rate_message="Too many recovery attempts; try later",
        fail_closed_message="Password recovery is temporarily unavailable",
    )
    user = await by_identity(db, payload.identity)
    clean_citizen_id = payload.citizen_id.strip()
    patient = None if (user is None or not clean_citizen_id) else await db.scalar(select(Patient).where(
        Patient.user_id == user.id,
        Patient.citizen_id.is_not(None),
        Patient.citizen_id == clean_citizen_id,
        Patient.date_of_birth == payload.date_of_birth,
        Patient.is_active.is_(True),
    ))
    if user is not None and patient is not None and "PATIENT" in (await grants(db, user.id))[0]:
        existing = await db.scalar(select(PasswordRecoveryRequest).where(
            PasswordRecoveryRequest.user_id == user.id,
            PasswordRecoveryRequest.status == "PENDING",
            PasswordRecoveryRequest.expires_at > utcnow(),
        ))
        if existing is None:
            db.add(PasswordRecoveryRequest(
                patient_id=patient.id, user_id=user.id,
                expires_at=utcnow() + timedelta(hours=24),
            ))
        record(db, user.id, "password.recovery.request", "user", user.id, request=request)
        await db.commit()
    return {"message": "If the details match an active patient portal account, a reception recovery request has been recorded."}


@router.post("/refresh", response_model=TokenOutput)
async def refresh(request: Request, response: Response, db: Db) -> TokenOutput:
    check_origin(request)
    await enforce_rate_limit(f"refresh_ip:{client_ip(request)}", 120, 60)
    token = request.cookies.get(COOKIE, "")
    session = await db.scalar(select(AuthSession).where(AuthSession.refresh_digest == digest(token)).with_for_update())
    if session is None:
        raise DomainError("UNAUTHENTICATED", "Please sign in", 401)
    if session.revoked_at is not None:
        await db.execute(update(AuthSession).where(AuthSession.family_id == session.family_id)
                         .values(revoked_at=utcnow()))
        await db.commit()
        raise DomainError("UNAUTHENTICATED", "Refresh token was already used", 401)
    user = await db.get(User, session.user_id)
    if user is None or not user.is_active or session.expires_at <= utcnow():
        raise DomainError("UNAUTHENTICATED", "Please sign in", 401)
    session.revoked_at = utcnow()
    result = await issue(db, user, response, session.family_id)
    record(db, user.id, "refresh", "auth", session.id, request=request)
    await db.commit()
    return result


@router.post("/logout", status_code=204)
async def logout(request: Request, response: Response, db: Db) -> None:
    check_origin(request)
    session = await db.scalar(select(AuthSession).where(
        AuthSession.refresh_digest == digest(request.cookies.get(COOKIE, ""))))
    if session:
        await db.execute(update(AuthSession).where(AuthSession.family_id == session.family_id).values(revoked_at=utcnow()))
        record(db, session.user_id, "logout", "auth", session.id, request=request)
        await db.commit()
    response.delete_cookie(COOKIE, path="/api/v1/auth", secure=settings.COOKIE_SECURE,
                           httponly=True, samesite="strict")


@router.get("/me", response_model=UserOutput)
async def me(actor: AuthenticatedActor, db: Db) -> UserOutput:
    return await user_output(db, actor.user)


@router.post("/change-password", status_code=204)
async def change_password(payload: ChangePasswordInput, request: Request,
                          actor: AuthenticatedActor, db: Db) -> None:
    check_origin(request)
    user = await db.scalar(select(User).where(User.id == actor.id).with_for_update())
    if user is None or not user.is_active:
        raise DomainError("UNAUTHENTICATED", "Session expired or invalid", 401)
    if not await verify_password(payload.current_password, user.password_hash):
        raise DomainError("INVALID_PASSWORD", "Current password is incorrect", 422)
    user.password_hash = await hash_password(payload.new_password)
    user.must_change_password = False
    user.token_version += 1
    revoke_other_sessions = update(AuthSession).where(
        AuthSession.user_id == user.id,
        AuthSession.revoked_at.is_(None),
    )
    if actor.session_id is not None:
        revoke_other_sessions = revoke_other_sessions.where(AuthSession.id != actor.session_id)
    await db.execute(revoke_other_sessions.values(revoked_at=utcnow()))
    record(db, actor.id, "password.change", "user", actor.id, request=request)
    await db.commit()
