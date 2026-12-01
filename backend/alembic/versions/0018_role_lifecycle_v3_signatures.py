"""Add role lifecycle v3 signature/attribution names and inpatient admission details.

Revision ID: 0018_role_lifecycle_v3_sigs
Revises: 0017_round2_fk_indexes
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0018_role_lifecycle_v3_sigs"
down_revision: str | None = "0017_round2_fk_indexes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("encounters", sa.Column("registered_by_name", sa.String(150), nullable=False, server_default=""))
    op.add_column("encounters", sa.Column("attending_doctor_name", sa.String(150), nullable=False, server_default=""))
    op.add_column("encounters", sa.Column("claimed_at", sa.DateTime(timezone=True), nullable=True))

    op.add_column("diagnostic_orders", sa.Column("ordered_by_name", sa.String(150), nullable=False, server_default=""))

    op.add_column(
        "diagnostic_order_items",
        sa.Column("received_by", sa.UUID(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=True),
    )
    op.create_index("ix_diagnostic_order_items_received_by", "diagnostic_order_items", ["received_by"], unique=False, if_not_exists=True)
    op.add_column("diagnostic_order_items", sa.Column("received_by_name", sa.String(150), nullable=False, server_default=""))
    op.add_column("diagnostic_order_items", sa.Column("received_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("diagnostic_order_items", sa.Column("verified_by_name", sa.String(150), nullable=False, server_default=""))

    op.add_column("diagnostic_results", sa.Column("entered_by_name", sa.String(150), nullable=False, server_default=""))

    op.add_column(
        "studies",
        sa.Column("performed_by", sa.UUID(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=True),
    )
    op.create_index("ix_studies_performed_by", "studies", ["performed_by"], unique=False, if_not_exists=True)
    op.add_column("studies", sa.Column("performed_by_name", sa.String(150), nullable=False, server_default=""))
    op.add_column("studies", sa.Column("performed_at", sa.DateTime(timezone=True), nullable=True))

    op.add_column("invoices", sa.Column("cashier_name", sa.String(150), nullable=False, server_default=""))
    op.add_column("pharmacy_dispenses", sa.Column("pharmacist_name", sa.String(150), nullable=False, server_default=""))

    op.add_column("admissions", sa.Column("requested_by_name", sa.String(150), nullable=False, server_default=""))
    op.add_column(
        "admissions",
        sa.Column("admitted_by", sa.UUID(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=True),
    )
    op.create_index("ix_admissions_admitted_by", "admissions", ["admitted_by"], unique=False, if_not_exists=True)
    op.add_column("admissions", sa.Column("admitted_by_name", sa.String(150), nullable=False, server_default=""))
    op.add_column("admissions", sa.Column("admitted_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("admissions", sa.Column("guardian_name", sa.String(150), nullable=False, server_default=""))
    op.add_column("admissions", sa.Column("guardian_phone", sa.String(40), nullable=False, server_default=""))
    op.add_column("admissions", sa.Column("care_level", sa.String(40), nullable=False, server_default="STANDARD"))
    op.add_column("admissions", sa.Column("expected_days", sa.Integer(), nullable=True))
    op.add_column("admissions", sa.Column("admission_notes", sa.Text(), nullable=False, server_default=""))


def downgrade() -> None:
    op.drop_column("admissions", "admission_notes")
    op.drop_column("admissions", "expected_days")
    op.drop_column("admissions", "care_level")
    op.drop_column("admissions", "guardian_phone")
    op.drop_column("admissions", "guardian_name")
    op.drop_column("admissions", "admitted_at")
    op.drop_column("admissions", "admitted_by_name")
    op.drop_index("ix_admissions_admitted_by", table_name="admissions", if_exists=True)
    op.drop_column("admissions", "admitted_by")
    op.drop_column("admissions", "requested_by_name")

    op.drop_column("pharmacy_dispenses", "pharmacist_name")
    op.drop_column("invoices", "cashier_name")

    op.drop_column("studies", "performed_at")
    op.drop_column("studies", "performed_by_name")
    op.drop_index("ix_studies_performed_by", table_name="studies", if_exists=True)
    op.drop_column("studies", "performed_by")

    op.drop_column("diagnostic_results", "entered_by_name")

    op.drop_column("diagnostic_order_items", "verified_by_name")
    op.drop_column("diagnostic_order_items", "received_at")
    op.drop_column("diagnostic_order_items", "received_by_name")
    op.drop_index("ix_diagnostic_order_items_received_by", table_name="diagnostic_order_items", if_exists=True)
    op.drop_column("diagnostic_order_items", "received_by")

    op.drop_column("diagnostic_orders", "ordered_by_name")

    op.drop_column("encounters", "claimed_at")
    op.drop_column("encounters", "attending_doctor_name")
    op.drop_column("encounters", "registered_by_name")
