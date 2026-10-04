"""Add clinical system catalog and staff assignments.

Revision ID: 0007_hospital_catalog
Revises: 0006_hospital_workflow
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision = "0007_hospital_catalog"
down_revision = "0006_hospital_workflow"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def base_columns() -> list[sa.Column]:
    return [
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "clinical_system_catalog", *base_columns(),
        sa.Column("code", sa.String(40), nullable=False),
        sa.Column("name_vi", sa.String(150), nullable=False),
        sa.Column("name_en", sa.String(150), nullable=False, server_default=""),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("code"),
    )
    op.create_index("ix_clinical_system_catalog_code", "clinical_system_catalog", ["code"])
    op.create_table(
        "staff_assignments", *base_columns(),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("department_id", sa.Uuid(), sa.ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("room_id", sa.Uuid(), sa.ForeignKey("rooms.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("role_context", sa.String(40), nullable=False, server_default=""),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("user_id", "department_id", "room_id"),
    )
    for name in ("user_id", "department_id", "room_id"):
        op.create_index(f"ix_staff_assignments_{name}", "staff_assignments", [name])


def downgrade() -> None:
    op.drop_table("staff_assignments")
    op.drop_table("clinical_system_catalog")
