"""Wave 2 foreign-key indexes, hot-path partial/functional indexes, and recovery attempt counter.

Revision ID: 0016_wave2_indexes
Revises: 0015_wave1_critical
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0016_wave2_indexes"
down_revision: str | None = "0015_wave1_critical"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

FK_INDEXES: tuple[tuple[str, str, str], ...] = (
    ("ix_password_recovery_requests_completed_by", "password_recovery_requests", "completed_by"),
    ("ix_encounters_insurance_policy_id", "encounters", "insurance_policy_id"),
    ("ix_service_catalog_default_department_id", "service_catalog", "default_department_id"),
    ("ix_service_catalog_default_room_id", "service_catalog", "default_room_id"),
    ("ix_diagnostic_order_items_destination_room_id", "diagnostic_order_items", "destination_room_id"),
    ("ix_diagnostic_order_items_verified_by", "diagnostic_order_items", "verified_by"),
    ("ix_diagnostic_results_entered_by", "diagnostic_results", "entered_by"),
    ("ix_prescriptions_doctor_id", "prescriptions", "doctor_id"),
    ("ix_care_instructions_approved_by", "care_instructions", "approved_by"),
    ("ix_invoices_cashier_id", "invoices", "cashier_id"),
    ("ix_pharmacy_dispenses_pharmacist_id", "pharmacy_dispenses", "pharmacist_id"),
    ("ix_admissions_department_id", "admissions", "department_id"),
    ("ix_admissions_requested_by", "admissions", "requested_by"),
    ("ix_admissions_bed_id", "admissions", "bed_id"),
    ("ix_clinical_decision_runs_requested_by", "clinical_decision_runs", "requested_by"),
    ("ix_hospital_profiles_updated_by", "hospital_profiles", "updated_by"),
    ("ix_public_posts_created_by", "public_posts", "created_by"),
    ("ix_public_posts_updated_by", "public_posts", "updated_by"),
)


def upgrade() -> None:
    op.add_column(
        "password_recovery_requests",
        sa.Column("failed_attempts", sa.Integer(), nullable=False, server_default="0"),
    )

    for index_name, table_name, column_name in FK_INDEXES:
        op.create_index(index_name, table_name, [column_name], unique=False)

    # Hot-path worker & queue partial indexes + case-insensitive auth lookup indexes
    op.execute(
        "CREATE INDEX ix_ai_jobs_claimable ON ai_jobs (created_at) WHERE status IN ('QUEUED', 'PROCESSING')"
    )
    op.execute(
        "CREATE INDEX ix_hermes_runs_claimable ON hermes_runs (created_at) WHERE status IN ('QUEUED', 'PROCESSING')"
    )
    op.execute(
        "CREATE INDEX ix_queue_tickets_room_active ON queue_tickets (room_id, sequence_number) "
        "WHERE status IN ('WAITING', 'CALLED', 'IN_SERVICE')"
    )
    op.execute("CREATE INDEX ix_users_lower_email ON users (LOWER(email))")
    op.execute("CREATE INDEX ix_users_lower_username ON users (LOWER(username)) WHERE username IS NOT NULL")

    # Deduplicate any active null-room staff assignments before partial unique index
    op.execute("""
        WITH ranked_sa AS (
            SELECT id, ROW_NUMBER() OVER (PARTITION BY user_id, department_id ORDER BY created_at DESC, id DESC) AS rn
            FROM staff_assignments
            WHERE room_id IS NULL AND is_active = true
        )
        UPDATE staff_assignments
        SET is_active = false
        WHERE id IN (SELECT id FROM ranked_sa WHERE rn > 1)
    """)
    op.execute("""
        CREATE UNIQUE INDEX uq_staff_assignments_dept_null_room
        ON staff_assignments (user_id, department_id)
        WHERE room_id IS NULL AND is_active = true
    """)


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS uq_staff_assignments_dept_null_room")
    op.execute("DROP INDEX IF EXISTS ix_users_lower_username")
    op.execute("DROP INDEX IF EXISTS ix_users_lower_email")
    op.execute("DROP INDEX IF EXISTS ix_queue_tickets_room_active")
    op.execute("DROP INDEX IF EXISTS ix_hermes_runs_claimable")
    op.execute("DROP INDEX IF EXISTS ix_ai_jobs_claimable")

    for index_name, table_name, _ in reversed(FK_INDEXES):
        op.drop_index(index_name, table_name=table_name)

    op.drop_column("password_recovery_requests", "failed_attempts")
