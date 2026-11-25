"""Bind future clinical Hermes workup proposals to hospital orders.

Revision ID: 0014_hermes_clinical_workup
Revises: 0013_hermes_demo_workup
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision = "0014_hermes_clinical_workup"
down_revision = "0013_hermes_demo_workup"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def common() -> list[sa.Column]:
    return [sa.Column("id", sa.Uuid(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False)]


def upgrade() -> None:
    op.create_table(
        "hermes_clinical_workups", *common(),
        sa.Column("assessment_id", sa.Uuid(), sa.ForeignKey("hermes_assessments.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("study_id", sa.Uuid(), sa.ForeignKey("studies.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("ai_result_id", sa.Uuid(), sa.ForeignKey("ai_results.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("encounter_id", sa.Uuid(), sa.ForeignKey("encounters.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("order_id", sa.Uuid(), sa.ForeignKey("diagnostic_orders.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("approved_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("results_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reassessment_state", sa.String(30), nullable=False),
        sa.Column("reassessment_requested_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('PROPOSED','ORDERED','RESULTS_VERIFIED_APP')",
                           name="hermes_clinical_workup_status"),
        sa.CheckConstraint("reassessment_state IN ('NOT_REQUESTED','BLOCKED_PROVIDER')",
                           name="hermes_clinical_workup_reassessment_state"),
        sa.UniqueConstraint("assessment_id"), sa.UniqueConstraint("order_id"), sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_hermes_clinical_workups_study_id", "hermes_clinical_workups", ["study_id"])
    op.create_table(
        "hermes_clinical_workup_tests", *common(),
        sa.Column("workup_id", sa.Uuid(), sa.ForeignKey("hermes_clinical_workups.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("service_code", sa.String(40), nullable=False),
        sa.Column("reason", sa.String(2000), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("order_item_id", sa.Uuid(), sa.ForeignKey("diagnostic_order_items.id", ondelete="RESTRICT"), nullable=True),
        sa.CheckConstraint("status IN ('CANDIDATE','ORDERED','DECLINED')",
                           name="hermes_clinical_workup_test_status"),
        sa.UniqueConstraint("workup_id", "service_code"), sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_hermes_clinical_workup_tests_workup_id", "hermes_clinical_workup_tests", ["workup_id"])


def downgrade() -> None:
    op.drop_index("ix_hermes_clinical_workup_tests_workup_id", table_name="hermes_clinical_workup_tests")
    op.drop_table("hermes_clinical_workup_tests")
    op.drop_index("ix_hermes_clinical_workups_study_id", table_name="hermes_clinical_workups")
    op.drop_table("hermes_clinical_workups")
