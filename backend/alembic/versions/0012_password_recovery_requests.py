"""Add patient portal password recovery requests.

Revision ID: 0012_password_recovery
Revises: 0011_public_content
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision = "0012_password_recovery"
down_revision = "0011_public_content"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "password_recovery_requests",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("patient_id", sa.Uuid(), sa.ForeignKey("patients.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="PENDING"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('PENDING','COMPLETED','EXPIRED')", name="password_recovery_request_status"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_password_recovery_requests_patient_id", "password_recovery_requests", ["patient_id"])
    op.create_index("ix_password_recovery_requests_user_id", "password_recovery_requests", ["user_id"])
    op.create_index("ix_password_recovery_requests_status", "password_recovery_requests", ["status"])


def downgrade() -> None:
    op.drop_table("password_recovery_requests")
