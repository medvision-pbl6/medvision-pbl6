"""Add patient encounter hospital workflow.

Revision ID: 0006_hospital_workflow
Revises: 0005_real_ai_provenance
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision = "0006_hospital_workflow"
down_revision = "0005_real_ai_provenance"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def audit_columns() -> list[sa.Column]:
    return [
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    ]


def fk(name: str, target: str, *, nullable: bool = False) -> sa.Column:
    return sa.Column(name, sa.Uuid(), sa.ForeignKey(target, ondelete="RESTRICT"), nullable=nullable)


def create(name: str, *columns: sa.Column, constraints: tuple = ()) -> None:
    op.create_table(name, *audit_columns(), *columns, *constraints, sa.PrimaryKeyConstraint("id"))


def ix(table: str, *names: str) -> None:
    for name in names:
        op.create_index(f"ix_{table}_{name}", table, [name])


def upgrade() -> None:
    op.add_column("users", sa.Column("must_change_password", sa.Boolean(), nullable=False, server_default=sa.false()))
    for name, length in (("citizen_id", 30), ("insurance_number", 80),
                         ("emergency_contact_name", 150), ("emergency_contact_phone", 30)):
        op.add_column("patients", sa.Column(name, sa.String(length), nullable=False, server_default=""))
    ix("patients", "citizen_id", "insurance_number")

    create("departments", sa.Column("code", sa.String(30), nullable=False),
           sa.Column("name_vi", sa.String(150), nullable=False),
           sa.Column("name_en", sa.String(150), nullable=False, server_default=""),
           sa.Column("kind", sa.String(30), nullable=False, server_default="CLINICAL"),
           sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
           constraints=(sa.UniqueConstraint("code"),))
    ix("departments", "code")
    create("floors", sa.Column("code", sa.String(30), nullable=False),
           sa.Column("name", sa.String(100), nullable=False),
           sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
           sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
           constraints=(sa.UniqueConstraint("code"),))
    ix("floors", "code")
    create("insurance_policies", fk("patient_id", "patients.id"),
           sa.Column("provider", sa.String(120), nullable=False, server_default="BHYT"),
           sa.Column("policy_number", sa.String(80), nullable=False),
           sa.Column("coverage_type", sa.String(80), nullable=False, server_default="MANUAL"),
           sa.Column("valid_from", sa.Date()), sa.Column("valid_to", sa.Date()),
           sa.Column("registered_facility", sa.String(255), nullable=False, server_default=""),
           sa.Column("notes", sa.Text(), nullable=False, server_default=""),
           sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()))
    ix("insurance_policies", "patient_id", "policy_number")
    create("rooms", fk("department_id", "departments.id"), fk("floor_id", "floors.id"),
           sa.Column("code", sa.String(30), nullable=False), sa.Column("name", sa.String(150), nullable=False),
           sa.Column("room_type", sa.String(40), nullable=False, server_default="CONSULTATION"),
           sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
           constraints=(sa.UniqueConstraint("department_id", "code"),))
    ix("rooms", "department_id", "floor_id", "code")
    create("beds", fk("room_id", "rooms.id"), sa.Column("code", sa.String(30), nullable=False),
           sa.Column("status", sa.String(20), nullable=False, server_default="AVAILABLE"),
           sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
           constraints=(sa.UniqueConstraint("room_id", "code"),))
    ix("beds", "room_id")

    encounter_states = "'REGISTERED','INTAKE','ROUTED','WAITING_CONSULTATION','IN_CONSULTATION','ORDERS_PENDING','WAITING_DIAGNOSTIC','DIAGNOSTIC_IN_PROGRESS','RESULTS_PENDING','RESULTS_READY','WAITING_RECONSULTATION','IN_RECONSULTATION','DIAGNOSED','TREATMENT_PLANNED','WAITING_PAYMENT','PAID','PHARMACY_WAITING','DISPENSED','COMPLETED','ADMISSION_REQUESTED','BED_ASSIGNMENT','ADMITTED'"
    create("encounters", sa.Column("code", sa.String(30), nullable=False), fk("patient_id", "patients.id"),
           fk("created_by", "users.id"), fk("primary_doctor_id", "users.id", nullable=True),
           fk("department_id", "departments.id", nullable=True), fk("room_id", "rooms.id", nullable=True),
           fk("insurance_policy_id", "insurance_policies.id", nullable=True),
           sa.Column("reason_for_visit", sa.String(1000), nullable=False),
           sa.Column("initial_symptoms", sa.Text(), nullable=False, server_default=""),
           sa.Column("symptom_duration", sa.String(150), nullable=False, server_default=""),
           sa.Column("initial_notes", sa.Text(), nullable=False, server_default=""),
           sa.Column("physical_examination", sa.Text(), nullable=False, server_default=""),
           sa.Column("vital_signs", sa.Text(), nullable=False, server_default=""),
           sa.Column("organ_system", sa.String(40), nullable=False, server_default="OTHER"),
           sa.Column("priority", sa.String(20), nullable=False, server_default="ROUTINE"),
           sa.Column("status", sa.String(40), nullable=False, server_default="REGISTERED"),
           constraints=(sa.UniqueConstraint("code"),
                        sa.CheckConstraint("priority IN ('ROUTINE','URGENT','EMERGENCY')", name="encounter_priority"),
                        sa.CheckConstraint(f"status IN ({encounter_states})", name="encounter_status")))
    ix("encounters", "code", "patient_id", "created_by", "primary_doctor_id", "department_id", "room_id", "status")
    create("encounter_events", fk("encounter_id", "encounters.id"), fk("actor_id", "users.id", nullable=True),
           sa.Column("from_state", sa.String(40), nullable=False), sa.Column("to_state", sa.String(40), nullable=False),
           sa.Column("reason", sa.String(500), nullable=False, server_default=""))
    ix("encounter_events", "encounter_id", "actor_id")
    op.execute("CREATE TRIGGER immutable_encounter_events BEFORE UPDATE OR DELETE ON encounter_events FOR EACH ROW EXECUTE FUNCTION medvision_deny_mutation()")

    create("service_catalog", sa.Column("code", sa.String(40), nullable=False),
           sa.Column("name_vi", sa.String(200), nullable=False), sa.Column("name_en", sa.String(200), nullable=False, server_default=""),
           sa.Column("category", sa.String(30), nullable=False), fk("default_department_id", "departments.id", nullable=True),
           fk("default_room_id", "rooms.id", nullable=True), sa.Column("reference_range", sa.String(120), nullable=False, server_default=""),
           sa.Column("unit", sa.String(50), nullable=False, server_default=""),
           sa.Column("price", sa.Numeric(14, 2), nullable=False, server_default="0"),
           sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
           constraints=(sa.UniqueConstraint("code"),))
    ix("service_catalog", "code")
    create("diagnostic_orders", fk("encounter_id", "encounters.id"), fk("ordered_by", "users.id"),
           sa.Column("reason", sa.Text(), nullable=False, server_default=""),
           sa.Column("status", sa.String(30), nullable=False, server_default="ORDERED"))
    ix("diagnostic_orders", "encounter_id", "ordered_by", "status")
    create("diagnostic_order_items", fk("order_id", "diagnostic_orders.id"), fk("service_id", "service_catalog.id"),
           fk("destination_room_id", "rooms.id", nullable=True),
           sa.Column("priority", sa.String(20), nullable=False, server_default="ROUTINE"),
           sa.Column("notes", sa.Text(), nullable=False, server_default=""),
           sa.Column("status", sa.String(20), nullable=False, server_default="ORDERED"),
           fk("verified_by", "users.id", nullable=True), sa.Column("verified_at", sa.DateTime(timezone=True)))
    ix("diagnostic_order_items", "order_id", "service_id", "status")
    create("queue_tickets", fk("encounter_id", "encounters.id"), fk("room_id", "rooms.id"),
           fk("diagnostic_order_item_id", "diagnostic_order_items.id", nullable=True),
           sa.Column("ticket_number", sa.String(30), nullable=False), sa.Column("sequence_number", sa.Integer(), nullable=False),
           sa.Column("queue_kind", sa.String(30), nullable=False, server_default="CONSULTATION"),
           sa.Column("priority", sa.String(20), nullable=False, server_default="ROUTINE"),
           sa.Column("status", sa.String(20), nullable=False, server_default="WAITING"),
           sa.Column("called_at", sa.DateTime(timezone=True)), sa.Column("service_started_at", sa.DateTime(timezone=True)),
           sa.Column("service_ended_at", sa.DateTime(timezone=True)),
           constraints=(sa.UniqueConstraint("room_id", "ticket_number"),
                        sa.CheckConstraint("status IN ('WAITING','CALLED','IN_SERVICE','COMPLETED','SKIPPED','TRANSFERRED')", name="queue_ticket_status")))
    ix("queue_tickets", "encounter_id", "room_id", "diagnostic_order_item_id", "status")
    create("diagnostic_results", fk("order_item_id", "diagnostic_order_items.id"),
           sa.Column("value", sa.String(500), nullable=False, server_default=""),
           sa.Column("unit", sa.String(50), nullable=False, server_default=""),
           sa.Column("reference_range", sa.String(120), nullable=False, server_default=""),
           sa.Column("flag", sa.String(30), nullable=False, server_default=""),
           sa.Column("notes", sa.Text(), nullable=False, server_default=""), fk("entered_by", "users.id"),
           constraints=(sa.UniqueConstraint("order_item_id"),))
    ix("diagnostic_results", "order_item_id")
    create("diagnoses", fk("encounter_id", "encounters.id"), fk("doctor_id", "users.id"),
           sa.Column("code", sa.String(40), nullable=False, server_default=""), sa.Column("name", sa.String(500), nullable=False),
           sa.Column("notes", sa.Text(), nullable=False, server_default=""),
           sa.Column("is_final", sa.Boolean(), nullable=False, server_default=sa.true()))
    ix("diagnoses", "encounter_id", "doctor_id")
    create("prescriptions", fk("encounter_id", "encounters.id"), fk("doctor_id", "users.id"),
           sa.Column("status", sa.String(20), nullable=False, server_default="ACTIVE"), constraints=(sa.UniqueConstraint("encounter_id"),))
    ix("prescriptions", "encounter_id")
    create("prescription_items", fk("prescription_id", "prescriptions.id"), sa.Column("medication", sa.String(255), nullable=False),
           sa.Column("strength", sa.String(100), nullable=False, server_default=""), sa.Column("form", sa.String(100), nullable=False, server_default=""),
           sa.Column("dose", sa.String(100), nullable=False), sa.Column("route", sa.String(100), nullable=False, server_default=""),
           sa.Column("frequency", sa.String(100), nullable=False), sa.Column("duration", sa.String(100), nullable=False),
           sa.Column("quantity", sa.Integer(), nullable=False), sa.Column("instructions", sa.Text(), nullable=False, server_default=""),
           sa.Column("notes", sa.Text(), nullable=False, server_default=""), sa.Column("dispensed", sa.Boolean(), nullable=False, server_default=sa.false()))
    ix("prescription_items", "prescription_id")
    create("care_instructions", fk("encounter_id", "encounters.id"), fk("approved_by", "users.id"),
           sa.Column("activity_advice", sa.Text(), nullable=False, server_default=""), sa.Column("diet_advice", sa.Text(), nullable=False, server_default=""),
           sa.Column("follow_up", sa.Text(), nullable=False, server_default=""), sa.Column("warning_signs", sa.Text(), nullable=False, server_default=""),
           sa.Column("notes", sa.Text(), nullable=False, server_default=""), constraints=(sa.UniqueConstraint("encounter_id"),))
    ix("care_instructions", "encounter_id")
    create("invoices", fk("encounter_id", "encounters.id"), sa.Column("status", sa.String(20), nullable=False, server_default="PENDING"),
           sa.Column("insurance_note", sa.Text(), nullable=False, server_default=""), sa.Column("total", sa.Numeric(14, 2), nullable=False, server_default="0"),
           sa.Column("paid_amount", sa.Numeric(14, 2), nullable=False, server_default="0"), sa.Column("paid_at", sa.DateTime(timezone=True)),
           fk("cashier_id", "users.id", nullable=True), constraints=(sa.UniqueConstraint("encounter_id"),))
    ix("invoices", "encounter_id", "status")
    create("invoice_items", fk("invoice_id", "invoices.id"), sa.Column("description", sa.String(500), nullable=False),
           sa.Column("quantity", sa.Integer(), nullable=False, server_default="1"), sa.Column("unit_price", sa.Numeric(14, 2), nullable=False, server_default="0"))
    ix("invoice_items", "invoice_id")
    create("pharmacy_dispenses", fk("prescription_id", "prescriptions.id"),
           sa.Column("status", sa.String(20), nullable=False, server_default="WAITING"), fk("pharmacist_id", "users.id", nullable=True),
           sa.Column("ready_at", sa.DateTime(timezone=True)), sa.Column("dispensed_at", sa.DateTime(timezone=True)),
           constraints=(sa.UniqueConstraint("prescription_id"),))
    ix("pharmacy_dispenses", "prescription_id", "status")
    create("admissions", fk("encounter_id", "encounters.id"), fk("department_id", "departments.id"), fk("requested_by", "users.id"),
           fk("bed_id", "beds.id", nullable=True), sa.Column("reason", sa.Text(), nullable=False),
           sa.Column("status", sa.String(30), nullable=False, server_default="REQUESTED"), constraints=(sa.UniqueConstraint("encounter_id"),))
    ix("admissions", "encounter_id", "status")
    create("notifications", fk("patient_id", "patients.id"), fk("encounter_id", "encounters.id", nullable=True),
           sa.Column("type", sa.String(40), nullable=False), sa.Column("title", sa.String(200), nullable=False),
           sa.Column("message", sa.String(1000), nullable=False), sa.Column("is_read", sa.Boolean(), nullable=False, server_default=sa.false()))
    ix("notifications", "patient_id", "encounter_id", "type")

    op.add_column("studies", sa.Column("encounter_id", sa.Uuid()))
    op.add_column("studies", sa.Column("diagnostic_order_item_id", sa.Uuid()))
    op.create_foreign_key("fk_studies_encounter_id_encounters", "studies", "encounters", ["encounter_id"], ["id"], ondelete="RESTRICT")
    op.create_foreign_key("fk_studies_diagnostic_order_item_id_diagnostic_order_items", "studies", "diagnostic_order_items", ["diagnostic_order_item_id"], ["id"], ondelete="RESTRICT")
    ix("studies", "encounter_id", "diagnostic_order_item_id")


def downgrade() -> None:
    for name in ("diagnostic_order_item_id", "encounter_id"):
        op.drop_index(f"ix_studies_{name}", table_name="studies")
        op.drop_constraint(f"fk_studies_{name}_{'diagnostic_order_items' if name.startswith('diagnostic') else 'encounters'}", "studies", type_="foreignkey")
        op.drop_column("studies", name)
    op.execute("DROP TRIGGER IF EXISTS immutable_encounter_events ON encounter_events")
    for table in ("notifications", "admissions", "pharmacy_dispenses", "invoice_items", "invoices", "care_instructions",
                  "prescription_items", "prescriptions", "diagnoses", "diagnostic_results", "queue_tickets",
                  "diagnostic_order_items", "diagnostic_orders", "service_catalog", "encounter_events", "encounters",
                  "beds", "rooms", "insurance_policies", "floors", "departments"):
        op.drop_table(table)
    for name in ("insurance_number", "citizen_id"):
        op.drop_index(f"ix_patients_{name}", table_name="patients")
    for name in ("emergency_contact_phone", "emergency_contact_name", "insurance_number", "citizen_id"):
        op.drop_column("patients", name)
    op.drop_column("users", "must_change_password")
