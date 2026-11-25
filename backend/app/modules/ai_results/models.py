from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ModelVersion(Base):
    __tablename__ = "model_versions"
    __table_args__ = (UniqueConstraint("name", "version", "preprocessing_version"),)

    name: Mapped[str] = mapped_column(String(100))
    version: Mapped[str] = mapped_column(String(100))
    preprocessing_version: Mapped[str] = mapped_column(String(100))
    is_mock: Mapped[bool] = mapped_column(Boolean, default=False)


class ThresholdVersion(Base):
    __tablename__ = "threshold_versions"

    version: Mapped[str] = mapped_column(String(100), unique=True)
    description: Mapped[str] = mapped_column(Text, default="")


class AIJob(Base):
    __tablename__ = "ai_jobs"
    __table_args__ = (CheckConstraint("status IN ('QUEUED','PROCESSING','COMPLETED','FAILED')", name="ai_job_status"),)

    study_id: Mapped[UUID] = mapped_column(ForeignKey("studies.id", ondelete="RESTRICT"), index=True)
    requested_by: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    status: Mapped[str] = mapped_column(String(30), default="QUEUED")
    idempotency_key: Mapped[str] = mapped_column(String(100), unique=True)
    error_code: Mapped[str] = mapped_column(String(100), default="")


class AIRun(Base):
    __tablename__ = "ai_runs"
    __table_args__ = (UniqueConstraint("job_id", "attempt"),)

    job_id: Mapped[UUID] = mapped_column(ForeignKey("ai_jobs.id", ondelete="RESTRICT"), index=True)
    attempt: Mapped[int] = mapped_column(Integer, default=1)
    adapter: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(30), default="PROCESSING")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AIResult(Base):
    provenance: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, server_default="{}")
    warnings: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]")
    __tablename__ = "ai_results"
    __table_args__ = (UniqueConstraint("run_id"),)

    study_id: Mapped[UUID] = mapped_column(ForeignKey("studies.id", ondelete="RESTRICT"), index=True)
    run_id: Mapped[UUID] = mapped_column(ForeignKey("ai_runs.id", ondelete="RESTRICT"), index=True)
    model_version_id: Mapped[UUID] = mapped_column(ForeignKey("model_versions.id", ondelete="RESTRICT"), index=True)
    threshold_version_id: Mapped[UUID] = mapped_column(ForeignKey("threshold_versions.id", ondelete="RESTRICT"), index=True)
    preprocessing_version: Mapped[str] = mapped_column(String(100))
    summary: Mapped[str] = mapped_column(Text, default="")
    is_mock: Mapped[bool] = mapped_column(Boolean, default=False)


class AIFinding(Base):
    instance_id: Mapped[UUID | None] = mapped_column(ForeignKey("imaging_instances.id", ondelete="RESTRICT"), index=True, nullable=True)
    threshold: Mapped[float | None] = mapped_column(Float, nullable=True)
    positive: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    __tablename__ = "ai_findings"
    __table_args__ = (CheckConstraint("probability >= 0 AND probability <= 1", name="finding_probability"), CheckConstraint("threshold IS NULL OR (threshold >= 0 AND threshold <= 1)", name="finding_threshold"), CheckConstraint("(threshold IS NULL AND positive IS NULL) OR (threshold IS NOT NULL AND positive IS NOT NULL AND positive = (probability >= threshold))", name="finding_decision"),)

    result_id: Mapped[UUID] = mapped_column(ForeignKey("ai_results.id", ondelete="RESTRICT"), index=True)
    label: Mapped[str] = mapped_column(String(200))
    probability: Mapped[float] = mapped_column(Float)
    description: Mapped[str] = mapped_column(Text, default="")


class AILocalization(Base):
    __tablename__ = "ai_localizations"

    finding_id: Mapped[UUID] = mapped_column(ForeignKey("ai_findings.id", ondelete="RESTRICT"), index=True)
    instance_id: Mapped[UUID | None] = mapped_column(ForeignKey("imaging_instances.id", ondelete="RESTRICT"), index=True, nullable=True)
    kind: Mapped[str] = mapped_column(String(30))
    geometry: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    artifact_key: Mapped[str] = mapped_column(String(500), default="")
