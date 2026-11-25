"""Round 2 foreign-key indexes for Hermes demo/clinical workups and AI findings.

Revision ID: 0017_round2_fk_indexes
Revises: 0016_wave2_indexes
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0017_round2_fk_indexes"
down_revision: str | None = "0016_wave2_indexes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

FK_INDEXES: tuple[tuple[str, str, str], ...] = (
    ("ix_ai_findings_instance_id", "ai_findings", "instance_id"),
    ("ix_hermes_demo_workups_ai_result_id", "hermes_demo_workups", "ai_result_id"),
    ("ix_hermes_demo_workups_approved_by", "hermes_demo_workups", "approved_by"),
    ("ix_hermes_demo_workups_reassessed_by", "hermes_demo_workups", "reassessed_by"),
    ("ix_hermes_demo_requests_entered_by", "hermes_demo_requests", "entered_by"),
    ("ix_hermes_clinical_workups_ai_result_id", "hermes_clinical_workups", "ai_result_id"),
    ("ix_hermes_clinical_workups_encounter_id", "hermes_clinical_workups", "encounter_id"),
    ("ix_hermes_clinical_workups_approved_by", "hermes_clinical_workups", "approved_by"),
    ("ix_hermes_clinical_workup_tests_order_item_id", "hermes_clinical_workup_tests", "order_item_id"),
)


def upgrade() -> None:
    for index_name, table_name, column_name in FK_INDEXES:
        op.create_index(index_name, table_name, [column_name], unique=False, if_not_exists=True)


def downgrade() -> None:
    for index_name, table_name, _ in reversed(FK_INDEXES):
        op.drop_index(index_name, table_name=table_name, if_exists=True)
