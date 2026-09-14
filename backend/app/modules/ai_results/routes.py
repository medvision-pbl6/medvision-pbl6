from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.core.errors import DomainError
from app.modules.ai_results.models import (
    AIFinding,
    AIJob,
    AILocalization,
    AIResult,
    AIRun,
    ModelVersion,
    ThresholdVersion,
)
from app.modules.auth.dependencies import Actor, Db, require
from app.modules.studies.service import accessible_study
from app.modules.studies.state_machine import transition
from app.repositories.common import serialize

router = APIRouter(prefix="/studies", tags=["AI"])
Reader = Annotated[Actor, Depends(require("images.read"))]
Writer = Annotated[Actor, Depends(require("jobs.write"))]


class JobInput(BaseModel):
    idempotency_key: str = Field(min_length=16, max_length=100, pattern=r"^[a-zA-Z0-9_-]+$")


@router.post("/{study_id}/ai-jobs", status_code=202)
async def queue(study_id: UUID, payload: JobInput, request: Request, db: Db, actor: Writer) -> dict[str, Any]:
    study = await accessible_study(db, study_id, actor, lock=True)
    existing = await db.scalar(select(AIJob).where(AIJob.idempotency_key == payload.idempotency_key))
    if existing:
        if existing.study_id != study_id:
            raise DomainError("IDEMPOTENCY_CONFLICT", "Key already used for another study")
        return serialize(existing)
    transition(db, study, "AI_QUEUED", actor.id, request=request)
    job = AIJob(study_id=study_id, requested_by=actor.id, idempotency_key=payload.idempotency_key)
    db.add(job)
    await db.commit()
    return serialize(job)


@router.get("/{study_id}/ai")
async def results(study_id: UUID, db: Db, actor: Reader) -> dict[str, Any]:
    await accessible_study(db, study_id, actor)
    jobs = list(await db.scalars(select(AIJob).where(AIJob.study_id == study_id).order_by(AIJob.created_at.desc())))
    outputs = []
    for result in await db.scalars(select(AIResult).where(AIResult.study_id == study_id).order_by(AIResult.created_at.desc())):
        findings = []
        for finding in await db.scalars(select(AIFinding).where(AIFinding.result_id == result.id)):
            locations = await db.scalars(select(AILocalization).where(AILocalization.finding_id == finding.id))
            findings.append({**serialize(finding), "localizations": [serialize(row) for row in locations]})
        model = await db.get(ModelVersion, result.model_version_id)
        threshold = await db.get(ThresholdVersion, result.threshold_version_id)
        outputs.append({**serialize(result), "model": serialize(model) if model else None,
                        "threshold": serialize(threshold) if threshold else None, "findings": findings})
    runs = await db.scalars(select(AIRun).where(AIRun.job_id.in_([j.id for j in jobs])))
    return {"jobs": [serialize(j) for j in jobs], "runs": [serialize(r) for r in runs], "results": outputs}
