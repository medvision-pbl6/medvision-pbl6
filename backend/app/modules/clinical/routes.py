from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import delete, select

from app.modules.audit.service import record
from app.modules.auth.dependencies import Actor, Db, require
from app.modules.clinical.models import ClinicalInformation, Symptom
from app.modules.studies.service import accessible_study, editable
from app.repositories.common import serialize

router = APIRouter(prefix="/studies", tags=["clinical"])
Reader = Annotated[Actor, Depends(require("clinical.read"))]
Writer = Annotated[Actor, Depends(require("clinical.write"))]


class SymptomInput(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    duration: str = Field(default="", max_length=100)
    severity: str = Field(default="", max_length=30)


class ClinicalInput(BaseModel):
    chief_complaint: str = Field(min_length=1, max_length=5000)
    history: str = Field(default="", max_length=10000)
    notes: str = Field(default="", max_length=10000)
    symptoms: list[SymptomInput] = Field(default_factory=list, max_length=100)


@router.get("/{study_id}/clinical")
async def clinical(study_id: UUID, db: Db, actor: Reader) -> dict[str, Any]:
    await accessible_study(db, study_id, actor)
    row = await db.scalar(select(ClinicalInformation).where(ClinicalInformation.study_id == study_id))
    symptoms = await db.scalars(select(Symptom).where(Symptom.study_id == study_id))
    return {**(serialize(row) if row else {"chief_complaint": "", "history": "", "notes": ""}),
            "symptoms": [serialize(s) for s in symptoms]}


@router.put("/{study_id}/clinical")
async def save_clinical(study_id: UUID, payload: ClinicalInput, request: Request, db: Db, actor: Writer) -> dict[str, Any]:
    study = await accessible_study(db, study_id, actor, lock=True)
    editable(study)
    row = await db.scalar(select(ClinicalInformation).where(ClinicalInformation.study_id == study_id))
    if row is None:
        row = ClinicalInformation(study_id=study_id, updated_by=actor.id)
        db.add(row)
    for key, value in payload.model_dump(exclude={"symptoms"}).items():
        setattr(row, key, value)
    row.updated_by = actor.id
    await db.execute(delete(Symptom).where(Symptom.study_id == study_id))
    for symptom in payload.symptoms:
        db.add(Symptom(study_id=study_id, **symptom.model_dump()))
    record(db, actor.id, "clinical.update", "study", study_id, study_id, request)
    await db.commit()
    return {"status": "saved"}
