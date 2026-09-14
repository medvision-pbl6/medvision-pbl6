from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import DomainError
from app.modules.auth.dependencies import Actor
from app.modules.patients.models import Patient
from app.modules.studies.models import Study
from app.repositories.common import get_row


async def accessible_study(db: AsyncSession, study_id: UUID, actor: Actor, lock: bool = False) -> Study:
    study = await get_row(db, Study, study_id, lock=lock)
    if "studies.read" not in actor.permissions:
        patient = await db.scalar(select(Patient).where(Patient.id == study.patient_id, Patient.user_id == actor.id))
        if patient is None or "studies.read-own" not in actor.permissions:
            raise DomainError("NOT_FOUND", "Study not found", 404)
    return study


def editable(study: Study) -> None:
    if study.status not in {"DRAFT", "UPLOADING", "NEED_MORE_DATA"}:
        raise DomainError("STUDY_LOCKED", "Clinical data is locked at this workflow stage")
