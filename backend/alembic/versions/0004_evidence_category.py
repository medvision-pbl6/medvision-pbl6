"""Preserve the evidence category supplied by Hermes.

Revision ID: 0004_evidence_category
Revises: 0003_immutable_guards
"""
import sqlalchemy as sa

from alembic import op

revision = "0004_evidence_category"
down_revision = "0003_immutable_guards"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("hermes_evidence", sa.Column("category", sa.String(30),
                                             nullable=False, server_default="UNSPECIFIED"))
    op.create_check_constraint("hermes_evidence_category", "hermes_evidence",
                               "category IN ('SUPPORTING','CONTRADICTING','UNSPECIFIED')")


def downgrade() -> None:
    op.drop_constraint("hermes_evidence_category", "hermes_evidence", type_="check")
    op.drop_column("hermes_evidence", "category")
