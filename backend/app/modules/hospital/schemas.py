from datetime import date
from decimal import Decimal
from typing import Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.validation import (
    MAX_MONETARY_AMOUNT,
    validate_vn_birth_date,
    validate_vn_citizen_id,
    validate_vn_insurance_number,
    validate_vn_phone,
)

Priority = Literal["ROUTINE", "URGENT", "EMERGENCY"]


class EncounterInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    patient_id: UUID
    reason_for_visit: str = Field(min_length=1, max_length=1000)
    initial_symptoms: str = Field(default="", max_length=5000)
    symptom_duration: str = Field(default="", max_length=150)
    initial_notes: str = Field(default="", max_length=10000)
    priority: Priority = "ROUTINE"
    insurance_policy_id: UUID | None = None


class IntakeInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    department_id: UUID
    room_id: UUID
    priority: Priority = "ROUTINE"


class ConsultationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    initial_symptoms: str = Field(default="", max_length=5000)
    symptom_duration: str = Field(default="", max_length=150)
    physical_examination: str = Field(default="", max_length=10000)
    vital_signs: str = Field(default="", max_length=2000)
    initial_notes: str = Field(default="", max_length=10000)
    organ_system: Literal["RESPIRATORY", "CARDIOVASCULAR", "GASTROINTESTINAL", "RENAL", "NEUROLOGICAL", "MUSCULOSKELETAL", "OTHER"] = "OTHER"


class OrderItemInput(BaseModel):
    service_id: UUID
    destination_room_id: UUID | None = None
    priority: Priority = "ROUTINE"
    notes: str = Field(default="", max_length=5000)


class OrderInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field(default="", max_length=5000)
    items: list[OrderItemInput] = Field(min_length=1, max_length=50)


class ResultInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    value: str = Field(min_length=1, max_length=500)
    unit: str = Field(default="", max_length=50)
    reference_range: str = Field(default="", max_length=120)
    flag: str = Field(default="", max_length=30)
    notes: str = Field(default="", max_length=10000)
    signer_name: str = Field(default="", max_length=150)

    @field_validator("value")
    @classmethod
    def require_non_blank_value(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Diagnostic result value must not be blank")
        return cleaned


class DiagnosisInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(default="", max_length=40)
    name: str = Field(min_length=1, max_length=500)
    notes: str = Field(default="", max_length=10000)


class PrescriptionItemInput(BaseModel):
    medication: str = Field(min_length=1, max_length=255)
    strength: str = Field(default="", max_length=100)
    form: str = Field(default="", max_length=100)
    dose: str = Field(min_length=1, max_length=100)
    route: str = Field(default="", max_length=100)
    frequency: str = Field(min_length=1, max_length=100)
    duration: str = Field(min_length=1, max_length=100)
    quantity: int = Field(ge=1, le=10000)
    instructions: str = Field(default="", max_length=5000)
    notes: str = Field(default="", max_length=5000)


class TreatmentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    prescriptions: list[PrescriptionItemInput] = Field(default_factory=list, max_length=100)
    activity_advice: str = Field(default="", max_length=5000)
    diet_advice: str = Field(default="", max_length=5000)
    follow_up: str = Field(default="", max_length=5000)
    warning_signs: str = Field(default="", max_length=5000)
    notes: str = Field(default="", max_length=10000)


class PaymentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    amount: Decimal = Field(ge=0, le=MAX_MONETARY_AMOUNT)
    payment_method: Literal["CASH", "CARD", "TRANSFER"] = "CASH"
    reference: str = Field(default="", max_length=120)
    note: str = Field(default="", max_length=2000)


class AdmissionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    department_id: UUID
    reason: str = Field(min_length=1, max_length=10000)


class BedAssignmentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    bed_id: UUID
    guardian_name: str = Field(default="", max_length=150)
    guardian_phone: str = Field(default="", max_length=40)
    care_level: Literal["STANDARD", "CLOSE_MONITORING", "INTENSIVE"] = "STANDARD"
    expected_days: int | None = Field(default=None, ge=1, le=365)
    admission_notes: str = Field(default="", max_length=5000)
    signer_name: str = Field(default="", max_length=150)


class DepartmentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=1, max_length=30)
    name_vi: str = Field(min_length=1, max_length=150)
    name_en: str = Field(default="", max_length=150)
    kind: str = Field(default="CLINICAL", max_length=30)


class FloorInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=1, max_length=30)
    name: str = Field(min_length=1, max_length=100)
    sort_order: int = 0


class RoomInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    department_id: UUID
    floor_id: UUID
    code: str = Field(min_length=1, max_length=30)
    name: str = Field(min_length=1, max_length=150)
    room_type: str = Field(default="CONSULTATION", max_length=40)


class ServiceInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=1, max_length=40)
    name_vi: str = Field(min_length=1, max_length=200)
    name_en: str = Field(default="", max_length=200)
    category: Literal["LAB", "IMAGING", "FUNCTIONAL_TEST", "OTHER"]
    default_department_id: UUID | None = None
    default_room_id: UUID | None = None
    reference_range: str = Field(default="", max_length=120)
    unit: str = Field(default="", max_length=50)
    price: Decimal = Field(default=Decimal(0), ge=0, le=MAX_MONETARY_AMOUNT)


class InsuranceInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider: str = Field(default="BHYT", max_length=120)
    policy_number: str = Field(min_length=1, max_length=80)
    coverage_type: str = Field(default="MANUAL", max_length=80)
    valid_from: date | None = None
    valid_to: date | None = None
    registered_facility: str = Field(default="", max_length=255)
    notes: str = Field(default="", max_length=5000)

    @field_validator("policy_number")
    @classmethod
    def valid_policy(cls, value: str) -> str:
        return validate_vn_insurance_number(value, allow_empty=False)

    @model_validator(mode="after")
    def check_date_range(self) -> Self:
        if self.valid_from and self.valid_to and self.valid_to < self.valid_from:
            raise ValueError("valid_to cannot be earlier than valid_from")
        return self


class PatientRegistrationInput(BaseModel):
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
    portal_email: str | None = Field(default=None, min_length=3, max_length=254)
    insurance_valid_from: date | None = None
    insurance_valid_to: date | None = None
    insurance_notes: str = Field(default="", max_length=5000)

    @field_validator("date_of_birth")
    @classmethod
    def valid_birth_date(cls, value: date) -> date:
        return validate_vn_birth_date(value)

    @field_validator("phone", "emergency_contact_phone")
    @classmethod
    def valid_phone_fields(cls, value: str) -> str:
        return validate_vn_phone(value)

    @field_validator("citizen_id")
    @classmethod
    def valid_cccd_field(cls, value: str) -> str:
        return validate_vn_citizen_id(value, allow_empty=True)

    @field_validator("insurance_number")
    @classmethod
    def valid_bhyt_field(cls, value: str) -> str:
        return validate_vn_insurance_number(value, allow_empty=True)

    @model_validator(mode="after")
    def check_insurance_dates(self) -> Self:
        if self.insurance_valid_from and self.insurance_valid_to and self.insurance_valid_to < self.insurance_valid_from:
            raise ValueError("insurance_valid_to cannot be earlier than insurance_valid_from")
        return self


class ReceptionCheckInInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    patient_id: UUID | None = None
    new_patient: PatientRegistrationInput | None = None
    insurance_number: str = Field(default="", max_length=80)
    insurance_valid_from: date | None = None
    insurance_valid_to: date | None = None
    insurance_notes: str = Field(default="", max_length=5000)
    reason_for_visit: str = Field(min_length=1, max_length=1000)
    initial_symptoms: str = Field(default="", max_length=5000)
    symptom_duration: str = Field(default="", max_length=150)
    initial_notes: str = Field(default="", max_length=10000)
    priority: Priority = "ROUTINE"
    department_id: UUID
    room_id: UUID

    @field_validator("insurance_number")
    @classmethod
    def valid_bhyt_field(cls, value: str) -> str:
        return validate_vn_insurance_number(value, allow_empty=True)

    @model_validator(mode="after")
    def check_patient_choice_and_dates(self) -> Self:
        if (self.patient_id is None) == (self.new_patient is None):
            raise ValueError("Specify exactly one of patient_id or new_patient")
        if self.insurance_valid_from and self.insurance_valid_to and self.insurance_valid_to < self.insurance_valid_from:
            raise ValueError("insurance_valid_to cannot be earlier than insurance_valid_from")
        return self


class PasswordRecoveryCompletionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    citizen_id: str = Field(min_length=6, max_length=30)
    date_of_birth: date

    @field_validator("citizen_id")
    @classmethod
    def valid_cccd(cls, value: str) -> str:
        return validate_vn_citizen_id(value, allow_empty=False)

    @field_validator("date_of_birth")
    @classmethod
    def valid_birth_date(cls, value: date) -> date:
        return validate_vn_birth_date(value)


class QueueTransferInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    destination_room_id: UUID
    reason: str = Field(min_length=1, max_length=500)


class BedInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    room_id: UUID
    code: str = Field(min_length=1, max_length=30)

class ClinicalSystemInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=1, max_length=40)
    name_vi: str = Field(min_length=1, max_length=150)
    name_en: str = Field(default="", max_length=150)


class StaffAssignmentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    user_id: UUID
    department_id: UUID
    room_id: UUID | None = None
    role_context: str = Field(default="", max_length=40)
