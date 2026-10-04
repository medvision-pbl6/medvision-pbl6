"""Workflow V2 identity and diagnostic attachments.

Revision ID: 0008_workflow_v2
Revises: 0007_hospital_catalog
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision = "0008_workflow_v2"
down_revision = "0007_hospital_catalog"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("username", sa.String(80), nullable=True))
    op.create_index("ix_users_username", "users", ["username"], unique=True)
    op.alter_column("clinical_documents", "study_id", existing_type=sa.Uuid(), nullable=True)
    op.add_column("clinical_documents", sa.Column("diagnostic_order_item_id", sa.Uuid(), sa.ForeignKey("diagnostic_order_items.id", ondelete="RESTRICT"), nullable=True))
    op.create_index("ix_clinical_documents_diagnostic_order_item_id", "clinical_documents", ["diagnostic_order_item_id"])
    op.create_check_constraint("clinical_document_owner", "clinical_documents", "study_id IS NOT NULL OR diagnostic_order_item_id IS NOT NULL")


def downgrade() -> None:
    op.drop_constraint("clinical_document_owner", "clinical_documents", type_="check")
    op.drop_index("ix_clinical_documents_diagnostic_order_item_id", table_name="clinical_documents")
    op.drop_column("clinical_documents", "diagnostic_order_item_id")
    op.alter_column("clinical_documents", "study_id", existing_type=sa.Uuid(), nullable=False)
    op.drop_index("ix_users_username", table_name="users")
    op.drop_column("users", "username")