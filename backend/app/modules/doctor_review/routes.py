from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select

from app.core.errors import DomainError
from app.db.base import utcnow
from app.modules.ai_results.models import AIFinding, AIResult
from app.modules.audit.service import record
from app.modules.auth.dependencies import Actor, Db, require
from app.modules.doctor_review.models import (
    DoctorAnnotation,
    DoctorReview,
    DoctorReviewItem,
)
from app.modules.imaging.models import ImagingInstance
from app.modules.studies.models import Study
from app.modules.studies.service import accessible_study
from app.modules.studies.state_machine import transition
from app.repositories.common import get_row, serialize

router = APIRouter(prefix="/studies", tags=["doctor-review"])
Doctor = Annotated[Actor, Depends(require("reviews.write"))]


def assigned(study: Study, actor: Actor) -> None:
    if study.assigned_doctor_id != actor.id:
        raise DomainError("NOT_ASSIGNED", "This study is assigned to another doctor", 403)


async def active_review(db: Db, study: Study, actor: Actor) -> DoctorReview:
    assigned(study, actor)
    if study.status != "DOCTOR_REVIEWING":
        raise DomainError("REVIEW_LOCKED", "Review is not open")
    row = await db.scalar(select(DoctorReview).where(DoctorReview.study_id == study.id,
                          DoctorReview.doctor_id == actor.id, DoctorReview.status == "DRAFT"))
    if row is None:
        raise DomainError("NOT_FOUND", "Active review not found", 404)
    return row


class ReviewInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["ACCEPT", "EDIT", "REJECT", "ADD"]
    original_finding_id: UUID | None = None
    correction: str = Field(default="", max_length=10000)
    reason: str = Field(default="", max_length=5000)

    @model_validator(mode="after")
    def valid_action(self) -> "ReviewInput":
        if (self.action == "ADD") != (self.original_finding_id is None):
            raise ValueError("Original finding required except for ADD")
        if self.action in {"ADD", "EDIT"} and not self.correction.strip():
            raise ValueError("Correction required")
        if self.action in {"EDIT", "REJECT"} and not self.reason.strip():
            raise ValueError("Reason required")
        return self


class AnnotationInput(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    instance_id: UUID
    note: str = Field(min_length=1, max_length=5000)
    frame: int = Field(default=0, ge=0)
    x: float = Field(ge=0)
    y: float = Field(ge=0)


@router.get("/{study_id}/review")
async def review(study_id: UUID, db: Db, actor: Doctor) -> dict[str, Any]:
    await accessible_study(db, study_id, actor)
    row = await db.scalar(select(DoctorReview).where(DoctorReview.study_id == study_id).order_by(DoctorReview.created_at.desc()))
    if row is None:
        return {"review": None, "items": [], "annotations": []}
    items = await db.scalars(select(DoctorReviewItem).where(DoctorReviewItem.review_id == row.id)
                            .order_by(DoctorReviewItem.created_at))
    annotations = await db.scalars(select(DoctorAnnotation).where(DoctorAnnotation.review_id == row.id)
                                  .order_by(DoctorAnnotation.created_at))
    return {"review": serialize(row), "items": [serialize(i) for i in items],
            "annotations": [serialize(a) for a in annotations]}


@router.post("/{study_id}/review/start")
async def start(study_id: UUID, request: Request, db: Db, actor: Doctor) -> dict[str, Any]:
    study = await accessible_study(db, study_id, actor, lock=True)
    if study.status == "DOCTOR_REVIEWING":
        return serialize(await active_review(db, study, actor))
    if study.assigned_doctor_id is not None and study.assigned_doctor_id != actor.id:
        raise DomainError("NOT_ASSIGNED", "This study is assigned to another doctor", 403)
    transition(db, study, "DOCTOR_REVIEWING", actor.id, request=request)
    study.assigned_doctor_id = actor.id
    row = DoctorReview(study_id=study_id, doctor_id=actor.id)
    db.add(row)
    await db.commit()
    return serialize(row)


@router.post("/{study_id}/review/items", status_code=201)
async def add_item(study_id: UUID, payload: ReviewInput, request: Request, db: Db, actor: Doctor) -> dict[str, Any]:
    study = await accessible_study(db, study_id, actor, lock=True)
    review_row = await active_review(db, study, actor)
    if payload.original_finding_id:
        finding = await get_row(db, AIFinding, payload.original_finding_id)
        result = await get_row(db, AIResult, finding.result_id)
        if result.study_id != study_id:
            raise DomainError("NOT_FOUND", "Finding not found for this study", 404)
    row = DoctorReviewItem(review_id=review_row.id, doctor_id=actor.id, source="DOCTOR", **payload.model_dump())
    db.add(row)
    await db.flush()
    record(db, actor.id, "review." + payload.action.lower(), "doctor_review_item", row.id, study_id, request)
    await db.commit()
    return serialize(row)


@router.post("/{study_id}/review/annotations", status_code=201)
async def annotate(study_id: UUID, payload: AnnotationInput, request: Request, db: Db, actor: Doctor) -> dict[str, Any]:
    study = await accessible_study(db, study_id, actor, lock=True)
    review_row = await active_review(db, study, actor)
    image = await get_row(db, ImagingInstance, payload.instance_id)
    if image.study_id != study_id:
        raise DomainError("NOT_FOUND", "Image not found for this study", 404)
    if payload.frame >= image.frames or payload.x >= image.columns or payload.y >= image.rows:
        raise DomainError("INVALID_ANNOTATION", "Annotation must be inside the image", 422)
    row = DoctorAnnotation(review_id=review_row.id, instance_id=image.id, note=payload.note,
                           geometry=payload.model_dump(exclude={"instance_id", "note"}))
    db.add(row)
    await db.flush()
    record(db, actor.id, "review.annotate", "doctor_annotation", row.id, study_id, request)
    await db.commit()
    return serialize(row)


@router.post("/{study_id}/review/complete")
async def complete(study_id: UUID, request: Request, db: Db, actor: Doctor) -> dict[str, str]:
    study = await accessible_study(db, study_id, actor, lock=True)
    row = await active_review(db, study, actor)
    findings = set(await db.scalars(select(AIFinding.id).join(AIResult, AIFinding.result_id == AIResult.id)
                                    .where(AIResult.study_id == study_id)))
    reviewed = set(await db.scalars(select(DoctorReviewItem.original_finding_id)
                                    .where(DoctorReviewItem.review_id == row.id)))
    if not findings.issubset(reviewed):
        raise DomainError("INCOMPLETE_REVIEW", "Review every AI finding before completion", 422)
    row.status = "COMPLETED"
    row.completed_at = utcnow()
    transition(db, study, "REVIEWED", actor.id, request=request)
    await db.commit()
    return {"status": study.status}
