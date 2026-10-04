from datetime import UTC, date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class PatientInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    full_name: str = Field(min_length=1, max_length=150)
    date_of_birth: date
    sex: Literal["FEMALE", "MALE", "OTHER", "UNKNOWN"] = "UNKNOWN"
    phone: str = Field(default="", max_length=40)
    address: str = Field(default="", max_length=500)
    citizen_id: str = Field(default="", max_length=30)
    insurance_number: str = Field(default="", max_length=80)
    emergency_contact_name: str = Field(default="", max_length=150)
    emergency_contact_phone: str = Field(default="", max_length=30)
    user_id: UUID | None = None

    @field_validator("date_of_birth")
    @classmethod
    def past_birth_date(cls, value: date) -> date:
        if value > datetime.now(UTC).date():
            raise ValueError("Date of birth is in the future")
        return value


class PatientUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    full_name: str = Field(min_length=1, max_length=150)
    phone: str = Field(default="", max_length=40)
    address: str = Field(default="", max_length=500)
    citizen_id: str = Field(default="", max_length=30)
    insurance_number: str = Field(default="", max_length=80)
    emergency_contact_name: str = Field(default="", max_length=150)
    emergency_contact_phone: str = Field(default="", max_length=30)
    is_active: bool = True


class HistoryInput(BaseModel):
    description: str = Field(min_length=1, max_length=5000)


class MedicationInput(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    dose: str = Field(min_length=1, max_length=100)
