from datetime import date
from typing import Annotated, Any, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, or_, select

from app.core.errors import DomainError
from app.modules.audit.service import record
from app.modules.auth.dependencies import Actor, CurrentActor, Db, require
from app.modules.patients.models import Patient
from app.modules.studies.models import Study, StudyEvent
from app.modules.studies.service import accessible_study
from app.repositories.common import get_row, serialize

router = APIRouter(prefix="/studies", tags=["studies"])
Writer = Annotated[Actor, Depends(require("studies.write"))]


class StudyInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    patient_id: UUID
    description: str = Field(min_length=1, max_length=500)
    modality: Literal["DX", "CR", "CT", "MR"] = "DX"
    priority: Literal["ROUTINE", "URGENT", "EMERGENCY"] = "ROUTINE"


@router.get("")
async def list_studies(db: Db, actor: CurrentActor, q: str = Query("", max_length=100),
                       own: bool = False, status: str | None = None, priority: str | None = None,
                       patient_id: UUID | None = None, from_date: date | None = None,
                       to_date: date | None = None, page: int = Query(1, ge=1),
                       page_size: int = Query(20, ge=1, le=100)) -> dict[str, Any]:
    statement = select(Study, Patient.full_name).join(Patient, Patient.id == Study.patient_id)
    conditions = [or_(Study.code.ilike(f"%{q}%"), Patient.full_name.ilike(f"%{q}%"))]
    if own or "studies.read" not in actor.permissions:
        if "studies.read-own" not in actor.permissions:
            raise DomainError("FORBIDDEN", "Study access is not permitted", 403)
        conditions.append(Patient.user_id == actor.id)
    if status:
        conditions.append(Study.status == status)
    if priority:
        conditions.append(Study.priority == priority)
    if patient_id:
        conditions.append(Study.patient_id == patient_id)
    if from_date:
        conditions.append(func.date(Study.created_at) >= from_date)
    if to_date:
        conditions.append(func.date(Study.created_at) <= to_date)
    filtered = statement.where(*conditions)
    total = await db.scalar(select(func.count()).select_from(filtered.subquery()))
    rows = (await db.execute(filtered.order_by(Study.created_at.desc())
                            .offset((page - 1) * page_size).limit(page_size))).all()
    return {"items": [{**serialize(s), "patient_name": name} for s, name in rows],
            "total": total, "page": page, "page_size": page_size}


@router.post("", status_code=201)
async def create_study(payload: StudyInput, request: Request, db: Db, actor: Writer) -> dict[str, Any]:
    patient = await get_row(db, Patient, payload.patient_id)
    if not patient.is_active:
        raise DomainError("INACTIVE_PATIENT", "Patient is inactive")
    study = Study(code="S-" + uuid4().hex[:12].upper(), created_by=actor.id, status="DRAFT", **payload.model_dump())
    db.add(study)
    await db.flush()
    db.add(StudyEvent(study_id=study.id, actor_id=actor.id, from_state="", to_state="DRAFT", reason="Created"))
    record(db, actor.id, "study.create", "study", study.id, study.id, request)
    await db.commit()
    return serialize(study)


@router.get("/{study_id}")
async def study_detail(study_id: UUID, db: Db, actor: CurrentActor, own: bool = False) -> dict[str, Any]:
    study = await accessible_study(db, study_id, actor)
    patient = await get_row(db, Patient, study.patient_id)
    if own and patient.user_id != actor.id:
        raise DomainError("NOT_FOUND", "Study not found", 404)
    return {**serialize(study), "patient_name": patient.full_name}


@router.get("/{study_id}/timeline")
async def timeline(study_id: UUID, db: Db, actor: CurrentActor) -> list[dict[str, Any]]:
    await accessible_study(db, study_id, actor)
    if "studies.read" not in actor.permissions:
        raise DomainError("FORBIDDEN", "Internal timeline is not available in the patient portal", 403)
    return [serialize(r) for r in await db.scalars(select(StudyEvent)
            .where(StudyEvent.study_id == study_id).order_by(StudyEvent.created_at))]
