from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class HermesRun(Base):
    __tablename__ = "hermes_runs"

    study_id: Mapped[UUID] = mapped_column(ForeignKey("studies.id", ondelete="RESTRICT"), index=True)
    ai_result_id: Mapped[UUID | None] = mapped_column(ForeignKey("ai_results.id", ondelete="RESTRICT"), index=True, nullable=True)
    adapter: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(30), default="PROCESSING")
    error_code: Mapped[str] = mapped_column(String(100), default="")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class HermesAssessment(Base):
    __tablename__ = "hermes_assessments"
    __table_args__ = (UniqueConstraint("run_id"),)

    run_id: Mapped[UUID] = mapped_column(ForeignKey("hermes_runs.id", ondelete="RESTRICT"), index=True)
    study_id: Mapped[UUID] = mapped_column(ForeignKey("studies.id", ondelete="RESTRICT"), index=True)
    assessment: Mapped[str] = mapped_column(Text, default="")
    draft_report: Mapped[str] = mapped_column(Text, default="")
    service_version: Mapped[str] = mapped_column(String(100))
    is_mock: Mapped[bool] = mapped_column(Boolean, default=False)


class HermesEvidence(Base):
    __tablename__ = "hermes_evidence"
    __table_args__ = (CheckConstraint("category IN ('SUPPORTING','CONTRADICTING','UNSPECIFIED')", name="hermes_evidence_category"),)

    category: Mapped[str] = mapped_column(String(30), default="UNSPECIFIED", server_default="UNSPECIFIED")

    assessment_id: Mapped[UUID] = mapped_column(ForeignKey("hermes_assessments.id", ondelete="RESTRICT"), index=True)
    description: Mapped[str] = mapped_column(Text, default="")


class HermesCitation(Base):
    __tablename__ = "hermes_citations"

    evidence_id: Mapped[UUID] = mapped_column(ForeignKey("hermes_evidence.id", ondelete="RESTRICT"), index=True)
    title: Mapped[str] = mapped_column(String(500))
    url: Mapped[str] = mapped_column(String(1000))


class MissingDataRequest(Base):
    __tablename__ = "missing_data_requests"

    assessment_id: Mapped[UUID] = mapped_column(ForeignKey("hermes_assessments.id", ondelete="RESTRICT"), index=True)
    field_name: Mapped[str] = mapped_column(String(100))
    reason: Mapped[str] = mapped_column(Text, default="")
    is_resolved: Mapped[bool] = mapped_column(Boolean, default=False)
