from datetime import date
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Patient(Base):
    __tablename__ = "patients"
    __table_args__ = (UniqueConstraint("user_id"), CheckConstraint("sex IN ('FEMALE','MALE','OTHER','UNKNOWN')", name="patient_sex"),)

    code: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(150))
    date_of_birth: Mapped[date] = mapped_column(Date)
    sex: Mapped[str] = mapped_column(String(20))
    phone: Mapped[str] = mapped_column(String(40), default="")
    address: Mapped[str] = mapped_column(String(500), default="")
    citizen_id: Mapped[str | None] = mapped_column(String(30), default=None, nullable=True, index=True)
    insurance_number: Mapped[str | None] = mapped_column(String(80), default=None, nullable=True, index=True)
    emergency_contact_name: Mapped[str] = mapped_column(String(150), default="")
    emergency_contact_phone: Mapped[str] = mapped_column(String(30), default="")
    user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class MedicalHistory(Base):
    __tablename__ = "medical_histories"

    patient_id: Mapped[UUID] = mapped_column(ForeignKey("patients.id", ondelete="RESTRICT"), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Medication(Base):
    __tablename__ = "medications"

    patient_id: Mapped[UUID] = mapped_column(ForeignKey("patients.id", ondelete="RESTRICT"), index=True)
    name: Mapped[str] = mapped_column(String(255))
    dose: Mapped[str] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
