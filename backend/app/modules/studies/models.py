from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Study(Base):
    __tablename__ = "studies"
    __table_args__ = (CheckConstraint("priority IN ('ROUTINE','URGENT','EMERGENCY')", name="study_priority"), CheckConstraint("status IN ('DRAFT','UPLOADING','INGESTED','AI_QUEUED','AI_PROCESSING','AI_COMPLETED','HERMES_PROCESSING','NEED_MORE_DATA','READY_FOR_REVIEW','DOCTOR_REVIEWING','REVIEWED','SIGNED','RELEASED','ARCHIVED')", name="study_status"),)

    code: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    patient_id: Mapped[UUID] = mapped_column(ForeignKey("patients.id", ondelete="RESTRICT"), index=True)
    encounter_id: Mapped[UUID | None] = mapped_column(ForeignKey("encounters.id", ondelete="RESTRICT"), index=True, nullable=True)
    diagnostic_order_item_id: Mapped[UUID | None] = mapped_column(ForeignKey("diagnostic_order_items.id", ondelete="RESTRICT"), index=True, nullable=True)
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    assigned_doctor_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=True)
    performed_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=True)
    performed_by_name: Mapped[str] = mapped_column(String(150), default="")
    performed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    description: Mapped[str] = mapped_column(String(500))
    modality: Mapped[str] = mapped_column(String(20), default="DX")
    priority: Mapped[str] = mapped_column(String(20), default="ROUTINE")
    status: Mapped[str] = mapped_column(String(30), default="DRAFT", index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)


class StudyEvent(Base):
    __tablename__ = "study_events"

    study_id: Mapped[UUID] = mapped_column(ForeignKey("studies.id", ondelete="RESTRICT"), index=True)
    actor_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=True)
    from_state: Mapped[str] = mapped_column(String(30))
    to_state: Mapped[str] = mapped_column(String(30))
    reason: Mapped[str] = mapped_column(String(500), default="")
