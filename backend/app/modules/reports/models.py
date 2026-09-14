from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Report(Base):
    __tablename__ = "reports"
    __table_args__ = (UniqueConstraint("study_id"),)

    study_id: Mapped[UUID] = mapped_column(ForeignKey("studies.id", ondelete="RESTRICT"), index=True)
    latest_version: Mapped[int] = mapped_column(Integer, default=0)


class ReportVersion(Base):
    __tablename__ = "report_versions"
    __table_args__ = (UniqueConstraint("report_id", "number"), CheckConstraint("number > 0 AND revision > 0", name="report_version_positive"), CheckConstraint("(signed_at IS NULL AND signed_by IS NULL) OR (signed_at IS NOT NULL AND signed_by IS NOT NULL)", name="report_signer"), CheckConstraint("released_at IS NULL OR signed_at IS NOT NULL", name="report_release_signed"),)

    report_id: Mapped[UUID] = mapped_column(ForeignKey("reports.id", ondelete="RESTRICT"), index=True)
    number: Mapped[int] = mapped_column(Integer, default=1)
    revision: Mapped[int] = mapped_column(Integer, default=1)
    content: Mapped[str] = mapped_column(Text, default="")
    author_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    signed_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=True)
    signed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    released_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    amendment_reason: Mapped[str] = mapped_column(Text, default="")
