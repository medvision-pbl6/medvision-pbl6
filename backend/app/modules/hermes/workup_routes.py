"""Doctor approval of structured Hermes workup proposals into hospital orders."""

from __future__ import annotations

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app.core.config import settings
from app.core.errors import DomainError
from app.db.base import utcnow
from app.modules.ai_results.models import AIResult
from app.modules.audit.service import record
from app.modules.auth.dependencies import Actor, Db, require
from app.modules.hermes.models import (
    HermesAssessment,
    HermesClinicalWorkup,
    HermesClinicalWorkupTest,
    HermesRun,
)
from app.modules.hermes.workup_handoff import resolve_catalog_services
from app.modules.hospital.care_routes import place_diagnostic_order
from app.modules.hospital.routes import accessible_encounter
from app.modules.hospital.schemas import OrderInput, OrderItemInput
from app.modules.studies.service import accessible_study
from app.repositories.common import serialize

router = APIRouter(prefix="/studies", tags=["Hermes workup handoff"])
Doctor = Annotated[Actor, Depends(require("orders.write"))]


class WorkupApprovalInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assessment_id: UUID
    service_codes: list[str] = Field(min_length=1, max_length=5)


async def _current_workup(db: Db, study_id: UUID, *, lock: bool = False) -> HermesClinicalWorkup | None:
    query = select(HermesClinicalWorkup).where(HermesClinicalWorkup.study_id == study_id).order_by(
        HermesClinicalWorkup.created_at.desc()).limit(1)
    return await db.scalar(query.with_for_update() if lock else query)


@router.get("/{study_id}/hermes-workup")
async def clinical_workup(study_id: UUID, db: Db, actor: Doctor) -> dict[str, Any]:
    if "DOCTOR" not in actor.roles:
        raise DomainError("DOCTOR_REQUIRED", "Doctor access required", 403)
    await accessible_study(db, study_id, actor)
    workup = await _current_workup(db, study_id)
    if workup is None:
        return {"workup": None, "reassessment_gate": "HERMES_CLINICAL_PROVIDER_NOT_APPROVED"}
    tests = list(await db.scalars(select(HermesClinicalWorkupTest).where(
        HermesClinicalWorkupTest.workup_id == workup.id).order_by(HermesClinicalWorkupTest.service_code)))
    return {"workup": {**serialize(workup), "tests": [serialize(test) for test in tests]},
            "reassessment_gate": "HERMES_CLINICAL_PROVIDER_NOT_APPROVED",
            "result_confirmation": "APPLICATION_VERIFIED_ONLY"}


@router.post("/{study_id}/hermes-workup/approve", status_code=201)
async def approve_clinical_workup(study_id: UUID, payload: WorkupApprovalInput,
                                  request: Request, db: Db, actor: Doctor) -> dict[str, Any]:
    if "DOCTOR" not in actor.roles:
        raise DomainError("DOCTOR_REQUIRED", "Doctor approval required", 403)
    study = await accessible_study(db, study_id, actor, lock=True)
    workup = await _current_workup(db, study_id, lock=True)
    if (workup is None or workup.status != "PROPOSED" or workup.assessment_id != payload.assessment_id
            or study.status != "NEED_MORE_DATA" or study.encounter_id is None
            or workup.encounter_id != study.encounter_id or settings.hermes_provider == "mock"
            or not settings.HERMES_CLINICAL_WORKUP_ORDERS_ENABLED):
        raise DomainError("HERMES_WORKUP_SOURCE_NOT_APPROVED", "Verified clinical workup proposal required", 409)
    assessment = await db.get(HermesAssessment, workup.assessment_id)
    run = await db.get(HermesRun, assessment.run_id) if assessment else None
    ai = await db.get(AIResult, workup.ai_result_id)
    latest_assessment_id = await db.scalar(select(HermesAssessment.id).where(
        HermesAssessment.study_id == study_id).order_by(HermesAssessment.created_at.desc()).limit(1))
    if (assessment is None or assessment.is_mock or assessment.study_id != study_id
            or latest_assessment_id != assessment.id
            or run is None or run.status != "COMPLETED" or run.adapter != "http"
            or run.study_id != study_id or run.ai_result_id != workup.ai_result_id
            or ai is None or ai.is_mock or ai.study_id != study_id
            or not isinstance(ai.provenance, dict) or ai.provenance.get("provider") != "real"):
        raise DomainError("HERMES_WORKUP_SOURCE_NOT_APPROVED", "Verified clinical workup proposal required", 409)
    tests = list(await db.scalars(select(HermesClinicalWorkupTest).where(
        HermesClinicalWorkupTest.workup_id == workup.id)))
    selected = payload.service_codes
    by_code = {item.service_code: item for item in tests}
    if (len(selected) != len(set(selected)) or not set(selected).issubset(by_code)
            or any(item.status != "CANDIDATE" for item in tests)):
        raise DomainError("HERMES_WORKUP_SELECTION_INVALID", "Select distinct proposed services", 422)
    services = await resolve_catalog_services(db, selected)
    encounter = await accessible_encounter(db, study.encounter_id, actor, lock=True)
    if encounter.patient_id != study.patient_id:
        raise DomainError("HERMES_WORKUP_SOURCE_NOT_APPROVED", "Study and encounter patient mismatch", 409)
    order, items = await place_diagnostic_order(
        db, encounter,
        OrderInput(reason="Bác sĩ phê duyệt đề xuất cận lâm sàng của Hermes",
                   items=[OrderItemInput(service_id=services[code].id) for code in selected]),
        actor, request,
    )
    workup.order_id = order.id
    workup.status = "ORDERED"
    workup.approved_by = actor.id
    workup.approved_at = utcnow()
    for code, item in zip(selected, items, strict=True):
        by_code[code].status = "ORDERED"
        by_code[code].order_item_id = item.id
    for test in tests:
        if test.service_code not in selected:
            test.status = "DECLINED"
    record(db, actor.id, "hermes_workup.approved", "hermes_clinical_workup",
           workup.id, study_id, request)
    await db.commit()
    return {"workup": serialize(workup), "order": serialize(order),
            "items": [serialize(item) for item in items],
            "reassessment_gate": "HERMES_CLINICAL_PROVIDER_NOT_APPROVED"}
