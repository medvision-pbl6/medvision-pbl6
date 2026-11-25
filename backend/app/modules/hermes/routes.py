from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select

from app.core.config import settings
from app.core.errors import DomainError
from app.db.base import utcnow
from app.modules.ai_results.models import AIResult
from app.modules.auth.dependencies import Actor, Db, require
from app.modules.clinical.models import ClinicalInformation
from app.modules.hermes.models import (
    HermesAssessment,
    HermesCitation,
    HermesEvidence,
    HermesRun,
    MissingDataRequest,
)
from app.modules.studies.service import accessible_study
from app.modules.studies.state_machine import transition
from app.repositories.common import serialize

router = APIRouter(prefix="/studies", tags=["Hermes"])
Reader = Annotated[Actor, Depends(require("images.read"))]
Writer = Annotated[Actor, Depends(require("jobs.write"))]


@router.get("/{study_id}/hermes")
async def assessments(study_id: UUID, db: Db, actor: Reader) -> dict[str, Any]:
    await accessible_study(db, study_id, actor)
    outputs = []
    for row in await db.scalars(select(HermesAssessment).where(HermesAssessment.study_id == study_id)
                                .order_by(HermesAssessment.created_at.desc())):
        evidence = []
        for item in await db.scalars(select(HermesEvidence).where(HermesEvidence.assessment_id == row.id)):
            citations = await db.scalars(select(HermesCitation).where(HermesCitation.evidence_id == item.id))
            evidence.append({**serialize(item), "citations": [serialize(c) for c in citations]})
        missing = await db.scalars(select(MissingDataRequest).where(MissingDataRequest.assessment_id == row.id))
        outputs.append({**serialize(row), "evidence": evidence, "missing_data": [serialize(m) for m in missing]})
    runs = await db.scalars(select(HermesRun).where(HermesRun.study_id == study_id).order_by(HermesRun.created_at.desc()))
    return {"runs": [serialize(run) for run in runs], "assessments": outputs}


@router.post("/{study_id}/hermes-runs", status_code=202)
async def queue(study_id: UUID, request: Request, db: Db, actor: Writer) -> dict[str, Any]:
    study = await accessible_study(db, study_id, actor, lock=True)
    result = await db.scalar(select(AIResult).where(AIResult.study_id == study_id).order_by(AIResult.created_at.desc()))
    if result is None:
        raise DomainError("AI_REQUIRED", "AI result is required before Hermes", 422)
    if not result.is_mock:
        raise DomainError(
            "HERMES_CLINICAL_PROVIDER_NOT_APPROVED",
            "A verified clinical Hermes provider and immutable evidence binding are required for real AI results",
            409,
        )
    if study.status == "NEED_MORE_DATA":
        clinical = await db.scalar(select(ClinicalInformation).where(ClinicalInformation.study_id == study_id))
        assessment_ids = select(HermesAssessment.id).where(HermesAssessment.study_id == study_id)
        missing = await db.scalars(select(MissingDataRequest).where(MissingDataRequest.assessment_id.in_(assessment_ids),
                                                                  MissingDataRequest.is_resolved.is_(False)))
        for field in missing:
            if clinical is None or not getattr(clinical, field.field_name, "").strip():
                raise DomainError("MISSING_CLINICAL_DATA", "Complete the requested clinical fields first", 422)
            field.is_resolved = True
    pending = await db.scalar(select(HermesRun).where(HermesRun.study_id == study_id, HermesRun.status == "QUEUED"))
    if pending:
        return serialize(pending)
    transition(db, study, "HERMES_PROCESSING", actor.id, request=request)
    run = HermesRun(study_id=study_id, ai_result_id=result.id, adapter=settings.hermes_provider, status="QUEUED")
    db.add(run)
    await db.commit()
    return serialize(run)


@router.post("/{study_id}/review-without-hermes")
async def fallback(study_id: UUID, request: Request, db: Db,
                   actor: Annotated[Actor, Depends(require("reviews.write"))]) -> dict[str, str]:
    study = await accessible_study(db, study_id, actor, lock=True)
    transition(db, study, "READY_FOR_REVIEW", actor.id, reason="Doctor elected independent review without Hermes", request=request)
    for pending_run in await db.scalars(
        select(HermesRun)
        .where(HermesRun.study_id == study_id, HermesRun.status == "QUEUED")
        .with_for_update()
    ):
        pending_run.status = "SKIPPED"
        pending_run.completed_at = utcnow()
    await db.commit()
    return {"status": study.status}
