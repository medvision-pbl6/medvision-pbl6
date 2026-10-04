"""Explicit development-only accounts; never invoked by migrations/startup."""
import asyncio
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import AsyncSessionLocal
from app.modules.auth.models import Permission, Role, RolePermission, User, UserRole
from app.modules.auth.security import hash_password
from app.modules.patients.models import Patient

ROLE_GRANTS = {
    "PATIENT": {
        "studies.read-own", "reports.read-own", "encounters.read-own",
        "notifications.read-own",
    },
    "RECEPTIONIST": {
        "patients.read", "patients.write", "encounters.read", "encounters.write",
        "queues.read", "queues.write",
    },
    "STAFF": {
        "patients.read", "patients.write", "encounters.read", "encounters.write",
        "queues.read", "queues.write", "studies.read", "studies.write",
        "clinical.read", "clinical.write", "images.read", "images.write", "jobs.write",
    },
    "DOCTOR": {
        "patients.read", "encounters.read", "consultations.write", "orders.read",
        "orders.write", "results.read", "queues.read", "queues.write", "studies.read",
        "images.read", "clinical.read", "reviews.write", "reports.write",
        "reports.sign", "reports.release", "jobs.write",
    },
    "LAB_STAFF": {
        "patients.read", "encounters.read", "orders.read", "results.write",
        "queues.read", "queues.write",
    },
    "IMAGING_STAFF": {
        "patients.read", "encounters.read", "orders.read", "results.write",
        "queues.read", "queues.write", "studies.read", "studies.write",
        "images.read", "images.write", "jobs.write",
    },
    "CASHIER": {"encounters.read", "billing.read", "billing.write", "queues.read", "queues.write"},
    "PHARMACIST": {"encounters.read", "pharmacy.read", "pharmacy.write"},
    "INPATIENT_STAFF": {
        "patients.read", "encounters.read", "queues.read", "queues.write",
        "admissions.read", "admissions.write",
    },
    "ADMIN": {
        "admin.manage", "audit.read", "hospital.admin", "patients.read",
        "patients.write", "encounters.read", "encounters.write", "queues.read",
        "queues.write", "consultations.write", "orders.read", "orders.write",
        "results.read", "results.write", "billing.read", "billing.write",
        "pharmacy.read", "pharmacy.write", "admissions.read", "admissions.write",
        "studies.read", "studies.write", "images.read", "images.write",
    },
}

async def seed(db: AsyncSession, password: str) -> None:
    if settings.APP_ENV != "development" or len(password) < 12:
        raise ValueError("Development seed requires APP_ENV=development and DEV_SEED_PASSWORD of at least 12 characters")
    permissions = {}
    for code in sorted(set.union(*ROLE_GRANTS.values())):
        permission = await db.scalar(select(Permission).where(Permission.code == code))
        if permission is None:
            permission = Permission(code=code)
            db.add(permission)
            await db.flush()
        permissions[code] = permission
    for name, codes in ROLE_GRANTS.items():
        role = await db.scalar(select(Role).where(Role.name == name))
        if role is None:
            role = Role(name=name)
            db.add(role)
            await db.flush()
        for code in codes:
            existing = await db.scalar(select(RolePermission).where(
                RolePermission.role_id == role.id, RolePermission.permission_id == permissions[code].id))
            if existing is None:
                db.add(RolePermission(role_id=role.id, permission_id=permissions[code].id))
        emails = [f"{name.lower()}@example.com"] if name != "PATIENT" else ["patient1@example.com", "patient2@example.com"]
        for index, email in enumerate(emails, start=1):
            user = await db.scalar(select(User).where(User.email == email))
            if user is None:
                user = User(email=email, display_name=f"Demo {name.title()} {index}", password_hash=await hash_password(password))
                db.add(user)
                await db.flush()
            if not await db.scalar(select(UserRole).where(UserRole.user_id == user.id, UserRole.role_id == role.id)):
                db.add(UserRole(user_id=user.id, role_id=role.id))
            if name == "PATIENT" and not await db.scalar(select(Patient).where(Patient.user_id == user.id)):
                db.add(Patient(code=f"DEMO-P00{index}", full_name=f"Demo Patient {index}",
                               date_of_birth=date(1990 + index, 1, 1), sex="UNKNOWN",
                               user_id=user.id))
    await db.commit()


async def main() -> None:
    async with AsyncSessionLocal() as db:
        await seed(db, settings.DEV_SEED_PASSWORD)
    print("Development accounts seeded (passwords not printed).")


if __name__ == "__main__":
    asyncio.run(main())
