"""Wave 1 critical schema fixes: nullable identifiers, partial unique indexes, emergency study priority, and CDS immutability.

Revision ID: 0015_wave1_critical
Revises: 0014_hermes_clinical_workup
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0015_wave1_critical"
down_revision: str | None = "0014_hermes_clinical_workup"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 1. Allow NULL on optional patient identifiers and remove empty-string server defaults
    op.alter_column(
        "patients",
        "citizen_id",
        existing_type=sa.String(length=30),
        nullable=True,
        server_default=None,
    )
    op.alter_column(
        "patients",
        "insurance_number",
        existing_type=sa.String(length=80),
        nullable=True,
        server_default=None,
    )

    # 2. Clean blank/whitespace strings to NULL and normalize existing identifiers BEFORE creating unique indexes
    op.execute(
        "UPDATE patients SET citizen_id = NULLIF(btrim(citizen_id), '') WHERE citizen_id IS NOT NULL"
    )
    op.execute(
        "UPDATE patients SET insurance_number = UPPER(NULLIF(btrim(insurance_number), '')) WHERE insurance_number IS NOT NULL"
    )

    # Deduplicate any pre-existing duplicate active identifiers in dev/test environments (keep newest row)
    op.execute("""
        WITH ranked_cccd AS (
            SELECT id, ROW_NUMBER() OVER (PARTITION BY citizen_id ORDER BY created_at DESC, id DESC) AS rn
            FROM patients
            WHERE citizen_id IS NOT NULL AND is_active = true
        )
        UPDATE patients
        SET citizen_id = NULL
        WHERE id IN (SELECT id FROM ranked_cccd WHERE rn > 1)
    """)
    op.execute("""
        WITH ranked_bhyt AS (
            SELECT id, ROW_NUMBER() OVER (PARTITION BY UPPER(insurance_number) ORDER BY created_at DESC, id DESC) AS rn
            FROM patients
            WHERE insurance_number IS NOT NULL AND is_active = true
        )
        UPDATE patients
        SET insurance_number = NULL
        WHERE id IN (SELECT id FROM ranked_bhyt WHERE rn > 1)
    """)

    # 3. Partial Unique Indexes preventing TOCTOU duplicate active CCCD / BHYT (CRIT-05)
    op.execute("""
        CREATE UNIQUE INDEX uq_patients_active_citizen_id
        ON patients (citizen_id)
        WHERE citizen_id IS NOT NULL AND is_active = true
    """)
    op.execute("""
        CREATE UNIQUE INDEX uq_patients_active_insurance_number
        ON patients (UPPER(insurance_number))
        WHERE insurance_number IS NOT NULL AND is_active = true
    """)

    # 4. Expand studies.priority check constraint to allow EMERGENCY orders (CRIT-04)
    op.drop_constraint(op.f("ck_studies_study_priority"), "studies", type_="check")
    op.create_check_constraint(
        op.f("ck_studies_study_priority"),
        "studies",
        "priority IN ('ROUTINE','URGENT','EMERGENCY')",
    )

    # 5. Enforce immutability triggers on clinical decision-support records (MED-08)
    op.execute(
        "CREATE TRIGGER immutable_record BEFORE UPDATE OR DELETE ON clinical_decision_runs "
        "FOR EACH ROW EXECUTE FUNCTION medvision_deny_mutation()"
    )
    op.execute(
        "CREATE TRIGGER immutable_record BEFORE UPDATE OR DELETE ON differential_suggestions "
        "FOR EACH ROW EXECUTE FUNCTION medvision_deny_mutation()"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER immutable_record ON differential_suggestions")
    op.execute("DROP TRIGGER immutable_record ON clinical_decision_runs")

    op.execute("UPDATE studies SET priority = 'URGENT' WHERE priority = 'EMERGENCY'")
    op.drop_constraint(op.f("ck_studies_study_priority"), "studies", type_="check")
    op.create_check_constraint(
        op.f("ck_studies_study_priority"),
        "studies",
        "priority IN ('ROUTINE','URGENT')",
    )

    op.execute("DROP INDEX IF EXISTS uq_patients_active_insurance_number")
    op.execute("DROP INDEX IF EXISTS uq_patients_active_citizen_id")

    op.execute("UPDATE patients SET citizen_id = '' WHERE citizen_id IS NULL")
    op.execute("UPDATE patients SET insurance_number = '' WHERE insurance_number IS NULL")
    op.alter_column(
        "patients",
        "insurance_number",
        existing_type=sa.String(length=80),
        nullable=False,
        server_default="",
    )
    op.alter_column(
        "patients",
        "citizen_id",
        existing_type=sa.String(length=30),
        nullable=False,
        server_default="",
    )
