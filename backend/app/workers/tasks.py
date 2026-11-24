"""PostgreSQL rows are the durable queue; Celery Beat only wakes the consumer."""
import asyncio
import base64
import struct
from collections.abc import AsyncIterator
from datetime import timedelta
from typing import Any

import httpx
from celery import Celery  # type: ignore[import-untyped]
from sqlalchemy import and_, or_, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.db import (
    models,  # noqa: F401 -- register every foreign-key target in standalone workers
)
from app.db.base import utcnow
from app.integrations.ai.client import AIIntegrationFailure, get_ai_adapter
from app.integrations.hermes.client import get_hermes_adapter
from app.modules.ai_results.models import (
    AIFinding,
    AIJob,
    AILocalization,
    AIResult,
    AIRun,
    ModelVersion,
    ThresholdVersion,
)
from app.modules.audit.service import record
from app.modules.clinical.models import ClinicalInformation, Symptom
from app.modules.hermes.models import (
    HermesAssessment,
    HermesCitation,
    HermesClinicalWorkup,
    HermesClinicalWorkupTest,
    HermesEvidence,
    HermesRun,
    MissingDataRequest,
)
from app.modules.imaging.models import ImagingInstance
from app.modules.laboratory.models import LaboratoryResult
from app.modules.studies.models import Study
from app.modules.studies.state_machine import transition
from app.repositories.common import serialize
from app.services.storage import storage

celery_app = Celery("medvision", broker=settings.REDIS_URL)
celery_app.conf.update(
    task_serializer="json", accept_content=["json"], result_serializer="json",
    task_ignore_result=True, worker_prefetch_multiplier=1,
    beat_schedule={"drain-durable-jobs": {"task": "medvision.drain", "schedule": 5.0}},
    broker_connection_retry_on_startup=True,
)


async def clinical_payload(db: AsyncSession, study: Study) -> dict[str, Any]:
    clinical = await db.scalar(select(ClinicalInformation).where(ClinicalInformation.study_id == study.id))
    symptoms = await db.scalars(select(Symptom).where(Symptom.study_id == study.id))
    labs = await db.scalars(select(LaboratoryResult).where(LaboratoryResult.study_id == study.id))
    return {"study_id": str(study.id),
            "clinical": {key: getattr(clinical, key, "") for key in ("chief_complaint", "history", "notes")},
            "symptoms": [serialize(row) for row in symptoms], "laboratory": [serialize(row) for row in labs]}



async def process_ai(db: AsyncSession) -> bool:
    stale_before = utcnow() - timedelta(seconds=settings.AI_JOB_LEASE_SECONDS)
    job = await db.scalar(select(AIJob).where(or_(AIJob.status == "QUEUED",
                           and_(AIJob.status == "PROCESSING", AIJob.updated_at < stale_before)))
                           .order_by(AIJob.created_at).with_for_update(skip_locked=True).limit(1))
    if job is None:
        return False
    study = await db.scalar(select(Study).where(Study.id == job.study_id).with_for_update())
    if study is None:
        raise ValueError("Missing study")
    previous = list(await db.scalars(select(AIRun).where(AIRun.job_id == job.id)))
    for interrupted in previous:
        if interrupted.status == "PROCESSING":
            interrupted.status = "FAILED"
            interrupted.completed_at = utcnow()
    attempt = len(previous) + 1
    if attempt > settings.AI_MAX_ATTEMPTS:
        job.status = "FAILED"
        job.error_code = "AI_WORKER_INTERRUPTED"
        transition(db, study, "INGESTED", job.requested_by, reason="AI recovery exhausted bounded attempts")
        await db.commit()
        return True
    run = AIRun(job_id=job.id, attempt=attempt, adapter=settings.ai_provider)
    db.add(run)
    job.status = "PROCESSING"
    job.updated_at = utcnow()
    if study.status != "AI_PROCESSING":
        transition(db, study, "AI_PROCESSING", job.requested_by)
    await db.commit()  # Observable running state; expired claims are recoverable after a crash.
    await db.refresh(run)
    await db.refresh(job, with_for_update=True)
    await db.refresh(study, with_for_update=True)
    artifact_keys: list[str] = []
    try:
        async with db.begin_nested():
            instances = list(await db.scalars(select(ImagingInstance).where(ImagingInstance.study_id == study.id)
                                               .order_by(ImagingInstance.id)))
            if not instances or sum(row.size_bytes for row in instances) > settings.MAX_UPLOAD_BYTES:
                raise ValueError("Study exceeds integration payload limit")
            payload = await clinical_payload(db, study)
            payload["images"] = [
                {**serialize(row), "dicom_base64": base64.b64encode(storage.path(row.storage_key).read_bytes()).decode()}
                for row in instances]
            output = await get_ai_adapter().analyze(payload, str(job.id))
            for finding in output.findings:
                if finding.instance_id is not None and not any(row.id == finding.instance_id for row in instances):
                    raise ValueError("Finding references another study")
                for loc in finding.localizations:
                    image = next((row for row in instances if row.id == loc.instance_id), None)
                    if (image is None or loc.frame >= image.frames or loc.x + loc.width > image.columns
                            or loc.y + loc.height > image.rows or (finding.instance_id and finding.instance_id != loc.instance_id)):
                        raise ValueError("AI localization does not match study image")
                    if loc.kind == "HEATMAP" and (loc.x != 0 or loc.y != 0 or loc.width != image.columns or loc.height != image.rows):
                        raise ValueError("Heatmap must map the complete original image")
            model = await db.scalar(select(ModelVersion).where(ModelVersion.name == output.model_name,
                ModelVersion.version == output.model_version, ModelVersion.preprocessing_version == output.preprocessing_version))
            if model is None:
                model = ModelVersion(name=output.model_name, version=output.model_version,
                                     preprocessing_version=output.preprocessing_version, is_mock=output.is_mock)
                db.add(model)
                await db.flush()
            if model.is_mock != output.is_mock:
                raise ValueError("Model provenance mismatch")
            threshold = await db.scalar(select(ThresholdVersion).where(ThresholdVersion.version == output.threshold_version))
            if threshold is None:
                threshold = ThresholdVersion(version=output.threshold_version)
                db.add(threshold)
                await db.flush()
            provenance = output.provenance.model_dump() if output.provenance else {"provider": "mock" if output.is_mock else "legacy"}
            result = AIResult(study_id=study.id, run_id=run.id, model_version_id=model.id,
                              threshold_version_id=threshold.id, preprocessing_version=output.preprocessing_version,
                              summary=output.summary, is_mock=output.is_mock, provenance=provenance, warnings=output.warnings)
            db.add(result)
            await db.flush()
            for item in output.findings:
                finding_row = AIFinding(result_id=result.id, label=item.label, instance_id=item.instance_id,
                                        probability=item.probability, description=item.description,
                                        threshold=item.threshold, positive=item.positive)
                db.add(finding_row)
                await db.flush()
                for loc in item.localizations:
                    geometry = loc.model_dump(exclude={"instance_id", "kind", "heatmap_png_base64"})
                    artifact_key = ""
                    if loc.kind == "HEATMAP":
                        raw = base64.b64decode(loc.heatmap_png_base64 or "", validate=True)
                        if (len(raw) < 45 or len(raw) > 1024 * 1024 or raw[:8] != bytes.fromhex("89504e470d0a1a0a")
                                or raw[12:16] != b"IHDR" or raw[24:26] != bytes([8, 6])
                                or tuple(struct.unpack(">II", raw[16:24])) != (loc.map_width, loc.map_height)):
                            raise ValueError("Invalid PNG heatmap")
                        stored = await storage.save(study.id, artifact_chunks(raw))
                        artifact_key = stored.key
                        artifact_keys.append(stored.key)
                        geometry["artifact_sha256"] = stored.checksum
                        geometry["pixel_mapping"] = "half_pixel_full_image"
                    elif loc.heatmap_png_base64 is not None:
                        raise ValueError("Unexpected artifact for a box")
                    db.add(AILocalization(finding_id=finding_row.id, instance_id=loc.instance_id,
                                          kind=loc.kind, geometry=geometry, artifact_key=artifact_key))
            await db.flush()
    except (httpx.HTTPError, ValueError, OSError, SQLAlchemyError) as exc:
        for key in artifact_keys:
            storage.delete(key)
        artifact_keys.clear()
        run.status = "FAILED"
        run.completed_at = utcnow()
        job.error_code = exc.code if isinstance(exc, AIIntegrationFailure) else "AI_UNAVAILABLE_OR_INVALID_OUTPUT"
        retryable = exc.retryable if isinstance(exc, AIIntegrationFailure) else not isinstance(exc, ValueError)
        transition(db, study, "INGESTED", job.requested_by, reason="AI attempt failed")
        if retryable and attempt < settings.AI_MAX_ATTEMPTS:
            job.status = "QUEUED"
            transition(db, study, "AI_QUEUED", job.requested_by, reason="Bounded retry")
        else:
            job.status = "FAILED"
        record(db, job.requested_by, "ai.failed", "ai_job", job.id, study.id)
    else:
        run.status = "COMPLETED"
        run.completed_at = utcnow()
        job.status = "COMPLETED"
        job.error_code = ""
        transition(db, study, "AI_COMPLETED", job.requested_by)
        record(db, job.requested_by, "ai.completed", "ai_result", result.id, study.id)
    try:
        await db.commit()
    except BaseException:
        for key in artifact_keys:
            storage.delete(key)
        raise
    return True


async def artifact_chunks(raw: bytes) -> AsyncIterator[bytes]:
    yield raw

async def process_hermes(db: AsyncSession) -> bool:
    run = await db.scalar(select(HermesRun).where(HermesRun.status == "QUEUED")
                           .order_by(HermesRun.created_at).with_for_update(skip_locked=True).limit(1))
    if run is None:
        return False
    study = await db.scalar(select(Study).where(Study.id == run.study_id).with_for_update())
    if study is None:
        raise ValueError("Missing study")
    ai = await db.get(AIResult, run.ai_result_id) if run.ai_result_id else None
    if ai is not None and not ai.is_mock:
        run.status = "FAILED"
        run.error_code = "HERMES_CLINICAL_PROVIDER_NOT_APPROVED"
        run.completed_at = utcnow()
        transition(db, study, "AI_COMPLETED", None, reason="Clinical Hermes provider and evidence binding are not approved")
        record(db, None, "hermes.failed", "hermes_run", run.id, study.id)
        await db.commit()
        return True
    try:
        async with db.begin_nested():
            payload = await clinical_payload(db, study)
            findings = await db.scalars(select(AIFinding).where(AIFinding.result_id == run.ai_result_id))
            payload["ai_result"] = {**serialize(ai), "findings": [serialize(f) for f in findings]} if ai else None
            output = await get_hermes_adapter().assess(payload, str(run.id))
            if output.workup_tests and (ai is None or ai.is_mock or study.encounter_id is None):
                raise ValueError("Clinical workup requires a real AI result and encounter-linked study")
            assessment = HermesAssessment(run_id=run.id, study_id=study.id, assessment=output.assessment,
                                          draft_report=output.draft_report, service_version=output.service_version,
                                          is_mock=output.is_mock)
            db.add(assessment)
            await db.flush()
            for evidence in output.evidence:
                row = HermesEvidence(assessment_id=assessment.id, description=evidence.description, category=evidence.category)
                db.add(row)
                await db.flush()
                for citation in evidence.citations:
                    db.add(HermesCitation(evidence_id=row.id, title=citation.title, url=str(citation.url)))
            for missing in output.missing_data:
                db.add(MissingDataRequest(assessment_id=assessment.id, **missing.model_dump()))
            if output.workup_tests:
                workup = HermesClinicalWorkup(assessment_id=assessment.id, study_id=study.id,
                                              ai_result_id=ai.id, encounter_id=study.encounter_id,
                                              status="PROPOSED")
                db.add(workup)
                await db.flush()
                for suggested in output.workup_tests:
                    db.add(HermesClinicalWorkupTest(workup_id=workup.id,
                                                    service_code=suggested.service_code,
                                                    reason=suggested.reason, status="CANDIDATE"))
            await db.flush()
    except (httpx.HTTPError, ValueError, OSError, SQLAlchemyError):
        run.status = "FAILED"
        run.error_code = "HERMES_UNAVAILABLE_OR_INVALID_OUTPUT"
        transition(db, study, "AI_COMPLETED", None, reason="Hermes failed; retry or independent review available")
        record(db, None, "hermes.failed", "hermes_run", run.id, study.id)
    else:
        run.status = "COMPLETED"
        transition(db, study, "NEED_MORE_DATA" if output.missing_data or output.workup_tests
                   else "READY_FOR_REVIEW", None)
        record(db, None, "hermes.completed", "hermes_assessment", assessment.id, study.id)
    run.completed_at = utcnow()
    await db.commit()
    return True


async def drain() -> None:
    engine = create_async_engine(settings.DATABASE_URL, poolclass=NullPool, hide_parameters=True)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with sessions() as db:
            await process_ai(db)
        async with sessions() as db:
            await process_hermes(db)
    finally:
        await engine.dispose()


@celery_app.task(name="medvision.drain")
def drain_task() -> None:
    asyncio.run(drain())
