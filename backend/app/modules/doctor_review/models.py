from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class DoctorReview(Base):
    __tablename__ = "doctor_reviews"

    study_id: Mapped[UUID] = mapped_column(ForeignKey("studies.id", ondelete="RESTRICT"), index=True)
    doctor_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    status: Mapped[str] = mapped_column(String(30), default="DRAFT")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class DoctorReviewItem(Base):
    __tablename__ = "doctor_review_items"
    __table_args__ = (CheckConstraint("action IN ('ACCEPT','EDIT','REJECT','ADD')", name="review_action"), CheckConstraint("(action = 'ADD' AND original_finding_id IS NULL) OR (action <> 'ADD' AND original_finding_id IS NOT NULL)", name="review_original"),)

    review_id: Mapped[UUID] = mapped_column(ForeignKey("doctor_reviews.id", ondelete="RESTRICT"), index=True)
    original_finding_id: Mapped[UUID | None] = mapped_column(ForeignKey("ai_findings.id", ondelete="RESTRICT"), index=True, nullable=True)
    action: Mapped[str] = mapped_column(String(20))
    source: Mapped[str] = mapped_column(String(20), default="DOCTOR")
    correction: Mapped[str] = mapped_column(Text, default="")
    reason: Mapped[str] = mapped_column(Text, default="")
    doctor_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)


class DoctorAnnotation(Base):
    __tablename__ = "doctor_annotations"

    review_id: Mapped[UUID] = mapped_column(ForeignKey("doctor_reviews.id", ondelete="RESTRICT"), index=True)
    instance_id: Mapped[UUID] = mapped_column(ForeignKey("imaging_instances.id", ondelete="RESTRICT"), index=True)
    note: Mapped[str] = mapped_column(Text, default="")
    geometry: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
