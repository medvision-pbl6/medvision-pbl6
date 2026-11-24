"""Persist the synthetic-only Hermes workup loop separately from clinical records.

Revision ID: 0013_hermes_demo_workup
Revises: 0012_password_recovery
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision = "0013_hermes_demo_workup"
down_revision = "0012_password_recovery"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def common() -> list[sa.Column]:
    return [sa.Column("id", sa.Uuid(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False)]


def upgrade() -> None:
    op.create_table(
        "hermes_demo_workups", *common(),
        sa.Column("study_id", sa.Uuid(), sa.ForeignKey("studies.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("ai_result_id", sa.Uuid(), sa.ForeignKey("ai_results.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("source_sha256", sa.String(64), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("uncertainty", sa.String(30), nullable=False),
        sa.Column("round1_message", sa.Text(), nullable=False),
        sa.Column("round2_message", sa.Text(), nullable=False),
        sa.Column("round2_input_sha256", sa.String(64), nullable=False),
        sa.Column("approved_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reassessed_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("reassessed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('PROPOSED','APPROVED','RESULTS_READY','REASSESSED')",
                           name="hermes_demo_workup_status"),
        sa.UniqueConstraint("study_id"), sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_hermes_demo_workups_study_id", "hermes_demo_workups", ["study_id"])
    op.create_table(
        "hermes_demo_requests", *common(),
        sa.Column("workup_id", sa.Uuid(), sa.ForeignKey("hermes_demo_workups.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("code", sa.String(40), nullable=False),
        sa.Column("label", sa.String(100), nullable=False),
        sa.Column("reason", sa.String(300), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("result_category", sa.String(20), nullable=False),
        sa.Column("entered_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("entered_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('CANDIDATE','APPROVED','DECLINED','RESULTED')",
                           name="hermes_demo_request_status"),
        sa.UniqueConstraint("workup_id", "code"), sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_hermes_demo_requests_workup_id", "hermes_demo_requests", ["workup_id"])


def downgrade() -> None:
    op.drop_index("ix_hermes_demo_requests_workup_id", table_name="hermes_demo_requests")
    op.drop_table("hermes_demo_requests")
    op.drop_index("ix_hermes_demo_workups_study_id", table_name="hermes_demo_workups")
    op.drop_table("hermes_demo_workups")
