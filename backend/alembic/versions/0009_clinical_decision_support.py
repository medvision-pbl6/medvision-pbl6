"""Add immutable clinical decision-support records.

Revision ID: 0009_clinical_ds
Revises: 0008_workflow_v2
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision = "0009_clinical_ds"
down_revision = "0008_workflow_v2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def common() -> list[sa.Column]:
    return [sa.Column("id", sa.Uuid(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False)]


def upgrade() -> None:
    op.create_table(
        "clinical_decision_runs", *common(),
        sa.Column("encounter_id", sa.Uuid(), sa.ForeignKey("encounters.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("requested_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("provider", sa.String(80), nullable=False),
        sa.Column("provider_version", sa.String(80), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("input_summary", sa.Text(), nullable=False),
        sa.Column("limitations", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_clinical_decision_runs_encounter_id", "clinical_decision_runs", ["encounter_id"])
    op.create_table(
        "differential_suggestions", *common(),
        sa.Column("run_id", sa.Uuid(), sa.ForeignKey("clinical_decision_runs.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("condition", sa.String(300), nullable=False),
        sa.Column("support_level", sa.String(20), nullable=False),
        sa.Column("supporting_evidence", sa.Text(), nullable=False),
        sa.Column("missing_evidence", sa.Text(), nullable=False),
        sa.Column("suggested_tests", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_differential_suggestions_run_id", "differential_suggestions", ["run_id"])


def downgrade() -> None:
    op.drop_table("differential_suggestions")
    op.drop_table("clinical_decision_runs")
