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


class HermesDemoWorkup(Base):
    """Synthetic-only two-turn demonstration; never a clinical HermesAssessment."""

    __tablename__ = "hermes_demo_workups"
    __table_args__ = (
        UniqueConstraint("study_id"),
        CheckConstraint("status IN ('PROPOSED','APPROVED','RESULTS_READY','REASSESSED')",
                        name="hermes_demo_workup_status"),
    )

    study_id: Mapped[UUID] = mapped_column(ForeignKey("studies.id", ondelete="RESTRICT"), index=True)
    ai_result_id: Mapped[UUID] = mapped_column(ForeignKey("ai_results.id", ondelete="RESTRICT"), index=True)
    source_sha256: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(20), default="PROPOSED")
    uncertainty: Mapped[str] = mapped_column(String(30))
    round1_message: Mapped[str] = mapped_column(Text)
    round2_message: Mapped[str] = mapped_column(Text, default="")
    round2_input_sha256: Mapped[str] = mapped_column(String(64), default="")
    approved_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reassessed_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=True)
    reassessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class HermesDemoRequest(Base):
    __tablename__ = "hermes_demo_requests"
    __table_args__ = (
        UniqueConstraint("workup_id", "code"),
        CheckConstraint("status IN ('CANDIDATE','APPROVED','DECLINED','RESULTED')",
                        name="hermes_demo_request_status"),
    )

    workup_id: Mapped[UUID] = mapped_column(ForeignKey("hermes_demo_workups.id", ondelete="RESTRICT"), index=True)
    code: Mapped[str] = mapped_column(String(40))
    label: Mapped[str] = mapped_column(String(100))
    reason: Mapped[str] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(20), default="CANDIDATE")
    result_category: Mapped[str] = mapped_column(String(20), default="")
    entered_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=True)
    entered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class HermesClinicalWorkup(Base):
    """Bound proposal from an approved clinical Hermes assessment."""

    __tablename__ = "hermes_clinical_workups"
    __table_args__ = (
        UniqueConstraint("assessment_id"),
        UniqueConstraint("order_id"),
        CheckConstraint("status IN ('PROPOSED','ORDERED','RESULTS_VERIFIED_APP')",
                        name="hermes_clinical_workup_status"),
        CheckConstraint("reassessment_state IN ('NOT_REQUESTED','BLOCKED_PROVIDER')",
                        name="hermes_clinical_workup_reassessment_state"),
    )

    assessment_id: Mapped[UUID] = mapped_column(ForeignKey("hermes_assessments.id", ondelete="RESTRICT"))
    study_id: Mapped[UUID] = mapped_column(ForeignKey("studies.id", ondelete="RESTRICT"), index=True)
    ai_result_id: Mapped[UUID] = mapped_column(ForeignKey("ai_results.id", ondelete="RESTRICT"), index=True)
    encounter_id: Mapped[UUID | None] = mapped_column(ForeignKey("encounters.id", ondelete="RESTRICT"), index=True, nullable=True)
    order_id: Mapped[UUID | None] = mapped_column(ForeignKey("diagnostic_orders.id", ondelete="RESTRICT"), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="PROPOSED")
    approved_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    results_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reassessment_state: Mapped[str] = mapped_column(String(30), default="NOT_REQUESTED")
    reassessment_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class HermesClinicalWorkupTest(Base):
    __tablename__ = "hermes_clinical_workup_tests"
    __table_args__ = (
        UniqueConstraint("workup_id", "service_code"),
        CheckConstraint("status IN ('CANDIDATE','ORDERED','DECLINED')",
                        name="hermes_clinical_workup_test_status"),
    )

    workup_id: Mapped[UUID] = mapped_column(ForeignKey("hermes_clinical_workups.id", ondelete="RESTRICT"), index=True)
    service_code: Mapped[str] = mapped_column(String(40))
    reason: Mapped[str] = mapped_column(String(2000))
    status: Mapped[str] = mapped_column(String(20), default="CANDIDATE")
    order_item_id: Mapped[UUID | None] = mapped_column(ForeignKey("diagnostic_order_items.id", ondelete="RESTRICT"), index=True, nullable=True)
