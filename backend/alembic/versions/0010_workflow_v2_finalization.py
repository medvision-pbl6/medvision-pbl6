"""Add operational payment, transfer, and discharge details.

Revision ID: 0010_workflow_v2
Revises: 0009_clinical_ds
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision = "0010_workflow_v2"
down_revision = "0009_clinical_ds"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("queue_tickets", sa.Column("transfer_reason", sa.String(500), nullable=False, server_default=""))
    op.add_column("invoices", sa.Column("payment_method", sa.String(40), nullable=False, server_default="CASH"))
    op.add_column("invoices", sa.Column("payment_reference", sa.String(120), nullable=False, server_default=""))
    op.add_column("invoices", sa.Column("payment_note", sa.Text(), nullable=False, server_default=""))
    op.add_column("admissions", sa.Column("discharged_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("admissions", "discharged_at")
    op.drop_column("invoices", "payment_note")
    op.drop_column("invoices", "payment_reference")
    op.drop_column("invoices", "payment_method")
    op.drop_column("queue_tickets", "transfer_reason")
