from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ClinicalDocument(Base):
    __tablename__ = "clinical_documents"
    __table_args__ = (
        CheckConstraint(
            "study_id IS NOT NULL OR diagnostic_order_item_id IS NOT NULL",
            name="clinical_document_owner",
        ),
    )

    study_id: Mapped[UUID | None] = mapped_column(ForeignKey("studies.id", ondelete="RESTRICT"), index=True, nullable=True)
    diagnostic_order_item_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("diagnostic_order_items.id", ondelete="RESTRICT"), index=True, nullable=True,
    )
    title: Mapped[str] = mapped_column(String(255))
    storage_key: Mapped[str] = mapped_column(String(500), unique=True)
    checksum: Mapped[str] = mapped_column(String(64))
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    mime_type: Mapped[str] = mapped_column(String(100))
    uploaded_by: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)


class LaboratoryResult(Base):
    __tablename__ = "laboratory_results"

    study_id: Mapped[UUID] = mapped_column(ForeignKey("studies.id", ondelete="RESTRICT"), index=True)
    document_id: Mapped[UUID | None] = mapped_column(ForeignKey("clinical_documents.id", ondelete="RESTRICT"), index=True, nullable=True)
    test_name: Mapped[str] = mapped_column(String(200))
    value: Mapped[str] = mapped_column(String(100))
    unit: Mapped[str] = mapped_column(String(50), default="")
    reference_range: Mapped[str] = mapped_column(String(100), default="")
    notes: Mapped[str] = mapped_column(Text, default="")
