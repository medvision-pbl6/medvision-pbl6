from uuid import UUID

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import DomainError
from app.modules.audit.service import record
from app.modules.studies.models import Study, StudyEvent

TRANSITIONS: dict[str, set[str]] = {
    "DRAFT": {"UPLOADING"},
    "UPLOADING": {"INGESTED"},
    "INGESTED": {"AI_QUEUED"},
    "AI_QUEUED": {"AI_PROCESSING"},
    "AI_PROCESSING": {"AI_COMPLETED", "INGESTED"},
    "AI_COMPLETED": {"HERMES_PROCESSING", "READY_FOR_REVIEW"},
    "HERMES_PROCESSING": {"NEED_MORE_DATA", "READY_FOR_REVIEW", "AI_COMPLETED"},
    "NEED_MORE_DATA": {"HERMES_PROCESSING"},
    "READY_FOR_REVIEW": {"DOCTOR_REVIEWING"},
    "DOCTOR_REVIEWING": {"REVIEWED"},
    "REVIEWED": {"SIGNED"},
    "SIGNED": {"RELEASED"},
    "RELEASED": {"ARCHIVED"},
    "ARCHIVED": set(),
}


def transition(db: AsyncSession, study: Study, target: str, actor_id: UUID | None,
               reason: str = "", request: Request | None = None) -> None:
    if target not in TRANSITIONS.get(study.status, set()):
        raise DomainError("INVALID_TRANSITION", f"Cannot transition from {study.status} to {target}")
    old = study.status
    study.status = target
    study.version += 1
    db.add(StudyEvent(study_id=study.id, actor_id=actor_id, from_state=old,
                      to_state=target, reason=reason))
    record(db, actor_id, f"study.{target.lower()}", "study", study.id, study.id, request)
