from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.modules.audit.service import record
from app.modules.auth.dependencies import Actor, Db, require
from app.modules.laboratory.models import LaboratoryResult
from app.modules.studies.service import accessible_study, editable
from app.repositories.common import serialize

router = APIRouter(prefix="/studies", tags=["laboratory"])
Reader = Annotated[Actor, Depends(require("clinical.read"))]
Writer = Annotated[Actor, Depends(require("clinical.write"))]


class LaboratoryInput(BaseModel):
    test_name: str = Field(min_length=1, max_length=200)
    value: str = Field(min_length=1, max_length=100)
    unit: str = Field(default="", max_length=50)
    reference_range: str = Field(default="", max_length=100)
    notes: str = Field(default="", max_length=5000)


@router.get("/{study_id}/laboratory")
async def laboratory(study_id: UUID, db: Db, actor: Reader) -> list[dict[str, Any]]:
    await accessible_study(db, study_id, actor)
    return [serialize(r) for r in await db.scalars(select(LaboratoryResult).where(LaboratoryResult.study_id == study_id))]


@router.post("/{study_id}/laboratory", status_code=201)
async def add_laboratory(study_id: UUID, payload: LaboratoryInput, request: Request, db: Db, actor: Writer) -> dict[str, Any]:
    study = await accessible_study(db, study_id, actor, lock=True)
    editable(study)
    row = LaboratoryResult(study_id=study_id, **payload.model_dump())
    db.add(row)
    await db.flush()
    record(db, actor.id, "laboratory.add", "laboratory", row.id, study_id, request)
    await db.commit()
    return serialize(row)
