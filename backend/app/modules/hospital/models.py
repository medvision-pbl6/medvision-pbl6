from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

ENCOUNTER_STATES = (
    "REGISTERED", "INTAKE", "ROUTED", "WAITING_CONSULTATION", "IN_CONSULTATION",
    "ORDERS_PENDING", "WAITING_DIAGNOSTIC", "DIAGNOSTIC_IN_PROGRESS", "RESULTS_PENDING",
    "RESULTS_READY", "WAITING_RECONSULTATION", "IN_RECONSULTATION", "DIAGNOSED",
    "TREATMENT_PLANNED", "WAITING_PAYMENT", "PAID", "PHARMACY_WAITING", "DISPENSED",
    "COMPLETED", "ADMISSION_REQUESTED", "BED_ASSIGNMENT", "ADMITTED",
)


class InsurancePolicy(Base):
    __tablename__ = "insurance_policies"

    patient_id: Mapped[UUID] = mapped_column(ForeignKey("patients.id", ondelete="RESTRICT"), index=True)
    provider: Mapped[str] = mapped_column(String(120), default="BHYT")
    policy_number: Mapped[str] = mapped_column(String(80), index=True)
    coverage_type: Mapped[str] = mapped_column(String(80), default="MANUAL")
    valid_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    valid_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    registered_facility: Mapped[str] = mapped_column(String(255), default="")
    notes: Mapped[str] = mapped_column(Text, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Department(Base):
    __tablename__ = "departments"

    code: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    name_vi: Mapped[str] = mapped_column(String(150))
    name_en: Mapped[str] = mapped_column(String(150), default="")
    kind: Mapped[str] = mapped_column(String(30), default="CLINICAL")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Floor(Base):
    __tablename__ = "floors"

    code: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Room(Base):
    __tablename__ = "rooms"
    __table_args__ = (UniqueConstraint("department_id", "code"),)

    department_id: Mapped[UUID] = mapped_column(ForeignKey("departments.id", ondelete="RESTRICT"), index=True)
    floor_id: Mapped[UUID] = mapped_column(ForeignKey("floors.id", ondelete="RESTRICT"), index=True)
    code: Mapped[str] = mapped_column(String(30), index=True)
    name: Mapped[str] = mapped_column(String(150))
    room_type: Mapped[str] = mapped_column(String(40), default="CONSULTATION")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Bed(Base):
    __tablename__ = "beds"
    __table_args__ = (UniqueConstraint("room_id", "code"),)

    room_id: Mapped[UUID] = mapped_column(ForeignKey("rooms.id", ondelete="RESTRICT"), index=True)
    code: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(20), default="AVAILABLE")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Encounter(Base):
    __tablename__ = "encounters"
    __table_args__ = (
        CheckConstraint("priority IN ('ROUTINE','URGENT','EMERGENCY')", name="encounter_priority"),
        CheckConstraint("status IN (" + ",".join(f"'{state}'" for state in ENCOUNTER_STATES) + ")", name="encounter_status"),
    )

    code: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    patient_id: Mapped[UUID] = mapped_column(ForeignKey("patients.id", ondelete="RESTRICT"), index=True)
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    registered_by_name: Mapped[str] = mapped_column(String(150), default="")
    primary_doctor_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=True)
    attending_doctor_name: Mapped[str] = mapped_column(String(150), default="")
    claimed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    department_id: Mapped[UUID | None] = mapped_column(ForeignKey("departments.id", ondelete="RESTRICT"), index=True, nullable=True)
    room_id: Mapped[UUID | None] = mapped_column(ForeignKey("rooms.id", ondelete="RESTRICT"), index=True, nullable=True)
    insurance_policy_id: Mapped[UUID | None] = mapped_column(ForeignKey("insurance_policies.id", ondelete="RESTRICT"), index=True, nullable=True)
    reason_for_visit: Mapped[str] = mapped_column(String(1000))
    initial_symptoms: Mapped[str] = mapped_column(Text, default="")
    symptom_duration: Mapped[str] = mapped_column(String(150), default="")
    initial_notes: Mapped[str] = mapped_column(Text, default="")
    physical_examination: Mapped[str] = mapped_column(Text, default="")
    vital_signs: Mapped[str] = mapped_column(Text, default="")
    organ_system: Mapped[str] = mapped_column(String(40), default="OTHER")
    priority: Mapped[str] = mapped_column(String(20), default="ROUTINE")
    status: Mapped[str] = mapped_column(String(40), default="REGISTERED", index=True)


class EncounterEvent(Base):
    __tablename__ = "encounter_events"

    encounter_id: Mapped[UUID] = mapped_column(ForeignKey("encounters.id", ondelete="RESTRICT"), index=True)
    actor_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=True)
    from_state: Mapped[str] = mapped_column(String(40))
    to_state: Mapped[str] = mapped_column(String(40))
    reason: Mapped[str] = mapped_column(String(500), default="")


class QueueTicket(Base):
    __tablename__ = "queue_tickets"
    __table_args__ = (
        UniqueConstraint("room_id", "ticket_number"),
        CheckConstraint("status IN ('WAITING','CALLED','IN_SERVICE','COMPLETED','SKIPPED','TRANSFERRED')", name="queue_ticket_status"),
    )

    encounter_id: Mapped[UUID] = mapped_column(ForeignKey("encounters.id", ondelete="RESTRICT"), index=True)
    room_id: Mapped[UUID] = mapped_column(ForeignKey("rooms.id", ondelete="RESTRICT"), index=True)
    diagnostic_order_item_id: Mapped[UUID | None] = mapped_column(ForeignKey("diagnostic_order_items.id", ondelete="RESTRICT"), nullable=True, index=True)
    ticket_number: Mapped[str] = mapped_column(String(30))
    sequence_number: Mapped[int] = mapped_column(Integer)
    queue_kind: Mapped[str] = mapped_column(String(30), default="CONSULTATION")
    priority: Mapped[str] = mapped_column(String(20), default="ROUTINE")
    status: Mapped[str] = mapped_column(String(20), default="WAITING", index=True)
    called_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    service_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    service_ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    transfer_reason: Mapped[str] = mapped_column(String(500), default="")


class ServiceCatalog(Base):
    __tablename__ = "service_catalog"

    code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    name_vi: Mapped[str] = mapped_column(String(200))
    name_en: Mapped[str] = mapped_column(String(200), default="")
    category: Mapped[str] = mapped_column(String(30))
    default_department_id: Mapped[UUID | None] = mapped_column(ForeignKey("departments.id", ondelete="RESTRICT"), index=True, nullable=True)
    default_room_id: Mapped[UUID | None] = mapped_column(ForeignKey("rooms.id", ondelete="RESTRICT"), index=True, nullable=True)
    reference_range: Mapped[str] = mapped_column(String(120), default="")
    unit: Mapped[str] = mapped_column(String(50), default="")
    price: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class DiagnosticOrder(Base):
    __tablename__ = "diagnostic_orders"

    encounter_id: Mapped[UUID] = mapped_column(ForeignKey("encounters.id", ondelete="RESTRICT"), index=True)
    ordered_by: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    ordered_by_name: Mapped[str] = mapped_column(String(150), default="")
    reason: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(30), default="ORDERED", index=True)


class DiagnosticOrderItem(Base):
    __tablename__ = "diagnostic_order_items"

    order_id: Mapped[UUID] = mapped_column(ForeignKey("diagnostic_orders.id", ondelete="RESTRICT"), index=True)
    service_id: Mapped[UUID] = mapped_column(ForeignKey("service_catalog.id", ondelete="RESTRICT"), index=True)
    destination_room_id: Mapped[UUID | None] = mapped_column(ForeignKey("rooms.id", ondelete="RESTRICT"), index=True, nullable=True)
    priority: Mapped[str] = mapped_column(String(20), default="ROUTINE")
    notes: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="ORDERED", index=True)
    received_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=True)
    received_by_name: Mapped[str] = mapped_column(String(150), default="")
    received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verified_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=True)
    verified_by_name: Mapped[str] = mapped_column(String(150), default="")
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class DiagnosticResult(Base):
    __tablename__ = "diagnostic_results"
    __table_args__ = (UniqueConstraint("order_item_id"),)

    order_item_id: Mapped[UUID] = mapped_column(ForeignKey("diagnostic_order_items.id", ondelete="RESTRICT"), index=True)
    value: Mapped[str] = mapped_column(String(500), default="")
    unit: Mapped[str] = mapped_column(String(50), default="")
    reference_range: Mapped[str] = mapped_column(String(120), default="")
    flag: Mapped[str] = mapped_column(String(30), default="")
    notes: Mapped[str] = mapped_column(Text, default="")
    entered_by: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    entered_by_name: Mapped[str] = mapped_column(String(150), default="")


class Diagnosis(Base):
    __tablename__ = "diagnoses"

    encounter_id: Mapped[UUID] = mapped_column(ForeignKey("encounters.id", ondelete="RESTRICT"), index=True)
    doctor_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    code: Mapped[str] = mapped_column(String(40), default="")
    name: Mapped[str] = mapped_column(String(500))
    notes: Mapped[str] = mapped_column(Text, default="")
    is_final: Mapped[bool] = mapped_column(Boolean, default=True)


class Prescription(Base):
    __tablename__ = "prescriptions"

    encounter_id: Mapped[UUID] = mapped_column(ForeignKey("encounters.id", ondelete="RESTRICT"), unique=True, index=True)
    doctor_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE")


class PrescriptionItem(Base):
    __tablename__ = "prescription_items"

    prescription_id: Mapped[UUID] = mapped_column(ForeignKey("prescriptions.id", ondelete="RESTRICT"), index=True)
    medication: Mapped[str] = mapped_column(String(255))
    strength: Mapped[str] = mapped_column(String(100), default="")
    form: Mapped[str] = mapped_column(String(100), default="")
    dose: Mapped[str] = mapped_column(String(100))
    route: Mapped[str] = mapped_column(String(100), default="")
    frequency: Mapped[str] = mapped_column(String(100))
    duration: Mapped[str] = mapped_column(String(100))
    quantity: Mapped[int] = mapped_column(Integer)
    instructions: Mapped[str] = mapped_column(Text, default="")
    notes: Mapped[str] = mapped_column(Text, default="")
    dispensed: Mapped[bool] = mapped_column(Boolean, default=False)


class CareInstruction(Base):
    __tablename__ = "care_instructions"

    encounter_id: Mapped[UUID] = mapped_column(ForeignKey("encounters.id", ondelete="RESTRICT"), unique=True, index=True)
    approved_by: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    activity_advice: Mapped[str] = mapped_column(Text, default="")
    diet_advice: Mapped[str] = mapped_column(Text, default="")
    follow_up: Mapped[str] = mapped_column(Text, default="")
    warning_signs: Mapped[str] = mapped_column(Text, default="")
    notes: Mapped[str] = mapped_column(Text, default="")


class Invoice(Base):
    __tablename__ = "invoices"

    encounter_id: Mapped[UUID] = mapped_column(ForeignKey("encounters.id", ondelete="RESTRICT"), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(20), default="PENDING", index=True)
    insurance_note: Mapped[str] = mapped_column(Text, default="")
    total: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=0)
    paid_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=0)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cashier_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=True)
    cashier_name: Mapped[str] = mapped_column(String(150), default="")
    payment_method: Mapped[str] = mapped_column(String(40), default="CASH")
    payment_reference: Mapped[str] = mapped_column(String(120), default="")
    payment_note: Mapped[str] = mapped_column(Text, default="")


class InvoiceItem(Base):
    __tablename__ = "invoice_items"

    invoice_id: Mapped[UUID] = mapped_column(ForeignKey("invoices.id", ondelete="RESTRICT"), index=True)
    description: Mapped[str] = mapped_column(String(500))
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=0)


class PharmacyDispense(Base):
    __tablename__ = "pharmacy_dispenses"

    prescription_id: Mapped[UUID] = mapped_column(ForeignKey("prescriptions.id", ondelete="RESTRICT"), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(20), default="WAITING", index=True)
    pharmacist_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=True)
    pharmacist_name: Mapped[str] = mapped_column(String(150), default="")
    ready_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    dispensed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Admission(Base):
    __tablename__ = "admissions"

    encounter_id: Mapped[UUID] = mapped_column(ForeignKey("encounters.id", ondelete="RESTRICT"), unique=True, index=True)
    department_id: Mapped[UUID] = mapped_column(ForeignKey("departments.id", ondelete="RESTRICT"), index=True)
    requested_by: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    requested_by_name: Mapped[str] = mapped_column(String(150), default="")
    bed_id: Mapped[UUID | None] = mapped_column(ForeignKey("beds.id", ondelete="RESTRICT"), index=True, nullable=True)
    admitted_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=True)
    admitted_by_name: Mapped[str] = mapped_column(String(150), default="")
    admitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    guardian_name: Mapped[str] = mapped_column(String(150), default="")
    guardian_phone: Mapped[str] = mapped_column(String(40), default="")
    care_level: Mapped[str] = mapped_column(String(40), default="STANDARD")
    expected_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    admission_notes: Mapped[str] = mapped_column(Text, default="")
    reason: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="REQUESTED", index=True)
    discharged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Notification(Base):
    __tablename__ = "notifications"

    patient_id: Mapped[UUID] = mapped_column(ForeignKey("patients.id", ondelete="RESTRICT"), index=True)
    encounter_id: Mapped[UUID | None] = mapped_column(ForeignKey("encounters.id", ondelete="RESTRICT"), index=True, nullable=True)
    type: Mapped[str] = mapped_column(String(40), index=True)
    title: Mapped[str] = mapped_column(String(200))
    message: Mapped[str] = mapped_column(String(1000))
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)


class ClinicalSystemCatalog(Base):
    __tablename__ = "clinical_system_catalog"

    code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    name_vi: Mapped[str] = mapped_column(String(150))
    name_en: Mapped[str] = mapped_column(String(150), default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class StaffAssignment(Base):
    __tablename__ = "staff_assignments"
    __table_args__ = (UniqueConstraint("user_id", "department_id", "room_id"),)

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    department_id: Mapped[UUID] = mapped_column(ForeignKey("departments.id", ondelete="RESTRICT"), index=True)
    room_id: Mapped[UUID | None] = mapped_column(ForeignKey("rooms.id", ondelete="RESTRICT"), index=True, nullable=True)
    role_context: Mapped[str] = mapped_column(String(40), default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

class ClinicalDecisionRun(Base):
    __tablename__ = "clinical_decision_runs"

    encounter_id: Mapped[UUID] = mapped_column(ForeignKey("encounters.id", ondelete="RESTRICT"), index=True)
    requested_by: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    provider: Mapped[str] = mapped_column(String(80))
    provider_version: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(30), default="COMPLETED")
    input_summary: Mapped[str] = mapped_column(Text)
    limitations: Mapped[str] = mapped_column(Text)


class DifferentialSuggestion(Base):
    __tablename__ = "differential_suggestions"

    run_id: Mapped[UUID] = mapped_column(ForeignKey("clinical_decision_runs.id", ondelete="RESTRICT"), index=True)
    condition: Mapped[str] = mapped_column(String(300))
    support_level: Mapped[str] = mapped_column(String(20))
    supporting_evidence: Mapped[str] = mapped_column(Text)
    missing_evidence: Mapped[str] = mapped_column(Text)
    suggested_tests: Mapped[str] = mapped_column(Text)