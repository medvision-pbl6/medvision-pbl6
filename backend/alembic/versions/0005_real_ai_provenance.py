"""Persist real model provenance and per-image threshold decisions.

Revision ID: 0005_real_ai_provenance
Revises: 0004_evidence_category
"""
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0005_real_ai_provenance"
down_revision = "0004_evidence_category"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("ai_results", sa.Column("provenance", postgresql.JSONB(), nullable=False, server_default="{}"))
    op.add_column("ai_results", sa.Column("warnings", postgresql.JSONB(), nullable=False, server_default="[]"))
    op.add_column("ai_findings", sa.Column("threshold", sa.Float(), nullable=True))
    op.add_column("ai_findings", sa.Column("positive", sa.Boolean(), nullable=True))
    op.add_column("ai_findings", sa.Column("instance_id", sa.Uuid(), nullable=True))
    op.create_foreign_key("fk_ai_findings_instance_id", "ai_findings", "imaging_instances", ["instance_id"], ["id"], ondelete="RESTRICT")
    op.create_check_constraint("finding_threshold", "ai_findings", "threshold IS NULL OR (threshold >= 0 AND threshold <= 1)")
    op.create_check_constraint("finding_decision", "ai_findings", "(threshold IS NULL AND positive IS NULL) OR (threshold IS NOT NULL AND positive IS NOT NULL AND positive = (probability >= threshold))")


def downgrade() -> None:
    op.drop_constraint("finding_decision", "ai_findings", type_="check")
    op.drop_constraint("finding_threshold", "ai_findings", type_="check")
    op.drop_constraint("fk_ai_findings_instance_id", "ai_findings", type_="foreignkey")
    for name in ("instance_id", "positive", "threshold"):
        op.drop_column("ai_findings", name)
    op.drop_column("ai_results", "warnings")
    op.drop_column("ai_results", "provenance")
