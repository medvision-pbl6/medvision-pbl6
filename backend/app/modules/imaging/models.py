from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ImagingStudy(Base):
    __tablename__ = "imaging_studies"
    __table_args__ = (UniqueConstraint("study_id"),)

    study_id: Mapped[UUID] = mapped_column(ForeignKey("studies.id", ondelete="RESTRICT"), index=True)
    study_instance_uid: Mapped[str] = mapped_column(String(64), unique=True)


class ImagingSeries(Base):
    __tablename__ = "imaging_series"

    imaging_study_id: Mapped[UUID] = mapped_column(ForeignKey("imaging_studies.id", ondelete="RESTRICT"), index=True)
    series_instance_uid: Mapped[str] = mapped_column(String(64), unique=True)
    modality: Mapped[str] = mapped_column(String(20))
    description: Mapped[str] = mapped_column(String(500), default="")


class ImagingInstance(Base):
    __tablename__ = "imaging_instances"
    __table_args__ = (CheckConstraint("size_bytes > 0 AND rows > 0 AND columns > 0 AND frames > 0", name="image_dimensions"),)

    series_id: Mapped[UUID] = mapped_column(ForeignKey("imaging_series.id", ondelete="RESTRICT"), index=True)
    study_id: Mapped[UUID] = mapped_column(ForeignKey("studies.id", ondelete="RESTRICT"), index=True)
    sop_instance_uid: Mapped[str] = mapped_column(String(64), unique=True)
    sop_class_uid: Mapped[str] = mapped_column(String(64))
    transfer_syntax_uid: Mapped[str] = mapped_column(String(64))
    storage_key: Mapped[str] = mapped_column(String(500), unique=True)
    checksum: Mapped[str] = mapped_column(String(64))
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    mime_type: Mapped[str] = mapped_column(String(100), default="application/dicom")
    rows: Mapped[int] = mapped_column(Integer, default=0)
    columns: Mapped[int] = mapped_column(Integer, default=0)
    frames: Mapped[int] = mapped_column(Integer, default=1)
    bits_allocated: Mapped[int] = mapped_column(Integer, default=16)
    pixel_representation: Mapped[int] = mapped_column(Integer, default=0)
    photometric: Mapped[str] = mapped_column(String(40), default="MONOCHROME2")
    window_center: Mapped[float] = mapped_column(Float, default=128)
    window_width: Mapped[float] = mapped_column(Float, default=256)
    uploaded_by: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)


class ImagingArtifact(Base):
    __tablename__ = "imaging_artifacts"

    instance_id: Mapped[UUID] = mapped_column(ForeignKey("imaging_instances.id", ondelete="RESTRICT"), index=True)
    kind: Mapped[str] = mapped_column(String(30))
    storage_key: Mapped[str] = mapped_column(String(500), unique=True)
    checksum: Mapped[str] = mapped_column(String(64))
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
