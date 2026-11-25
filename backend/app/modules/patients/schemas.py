from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.validation import (
    validate_vn_birth_date,
    validate_vn_citizen_id,
    validate_vn_insurance_number,
    validate_vn_phone,
)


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
        return validate_vn_birth_date(value)

    @field_validator("phone", "emergency_contact_phone")
    @classmethod
    def valid_phone(cls, value: str) -> str:
        return validate_vn_phone(value)

    @field_validator("citizen_id")
    @classmethod
    def valid_cccd(cls, value: str) -> str:
        return validate_vn_citizen_id(value, allow_empty=True)

    @field_validator("insurance_number")
    @classmethod
    def valid_bhyt(cls, value: str) -> str:
        return validate_vn_insurance_number(value, allow_empty=True)


class PatientUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    full_name: str | None = Field(default=None, min_length=1, max_length=150)
    phone: str | None = Field(default=None, max_length=40)
    address: str | None = Field(default=None, max_length=500)
    citizen_id: str | None = Field(default=None, max_length=30)
    insurance_number: str | None = Field(default=None, max_length=80)
    emergency_contact_name: str | None = Field(default=None, max_length=150)
    emergency_contact_phone: str | None = Field(default=None, max_length=30)
    is_active: bool | None = None

    @field_validator("phone", "emergency_contact_phone")
    @classmethod
    def valid_optional_phone(cls, value: str | None) -> str | None:
        return None if value is None else validate_vn_phone(value)

    @field_validator("citizen_id")
    @classmethod
    def valid_optional_cccd(cls, value: str | None) -> str | None:
        return None if value is None else validate_vn_citizen_id(value, allow_empty=True)

    @field_validator("insurance_number")
    @classmethod
    def valid_optional_bhyt(cls, value: str | None) -> str | None:
        return None if value is None else validate_vn_insurance_number(value, allow_empty=True)


class PatientLookupInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    q: str = Field(default="", max_length=100)
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class HistoryInput(BaseModel):
    description: str = Field(min_length=1, max_length=5000)


class MedicationInput(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    dose: str = Field(min_length=1, max_length=100)
