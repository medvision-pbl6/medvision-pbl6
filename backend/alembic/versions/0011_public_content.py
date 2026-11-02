"""Add public hospital profile and published content.

Revision ID: 0011_public_content
Revises: 0010_workflow_v2
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision = "0011_public_content"
down_revision = "0010_workflow_v2"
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
        "hospital_profiles", *base_columns(),
        sa.Column("key", sa.String(40), nullable=False),
        sa.Column("name_vi", sa.String(200), nullable=False),
        sa.Column("name_en", sa.String(200), nullable=False, server_default=""),
        sa.Column("summary_vi", sa.Text(), nullable=False, server_default=""),
        sa.Column("summary_en", sa.Text(), nullable=False, server_default=""),
        sa.Column("address", sa.String(500), nullable=False, server_default=""),
        sa.Column("phone", sa.String(50), nullable=False, server_default=""),
        sa.Column("email", sa.String(254), nullable=False, server_default=""),
        sa.Column("opening_hours_vi", sa.String(500), nullable=False, server_default=""),
        sa.Column("opening_hours_en", sa.String(500), nullable=False, server_default=""),
        sa.Column("updated_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("key"),
    )
    op.create_table(
        "public_posts", *base_columns(),
        sa.Column("slug", sa.String(120), nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("title_vi", sa.String(250), nullable=False),
        sa.Column("title_en", sa.String(250), nullable=False, server_default=""),
        sa.Column("summary_vi", sa.String(1000), nullable=False, server_default=""),
        sa.Column("summary_en", sa.String(1000), nullable=False, server_default=""),
        sa.Column("body_vi", sa.Text(), nullable=False),
        sa.Column("body_en", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(20), nullable=False, server_default="DRAFT"),
        sa.Column("priority", sa.String(20), nullable=False, server_default="NORMAL"),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("updated_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.CheckConstraint("kind IN ('NEWS','ANNOUNCEMENT')", name="ck_public_posts_public_post_kind"),
        sa.CheckConstraint("status IN ('DRAFT','PUBLISHED','ARCHIVED')", name="ck_public_posts_public_post_status"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("slug"),
    )
    op.create_index("ix_public_posts_slug", "public_posts", ["slug"])
    op.create_index("ix_public_posts_kind", "public_posts", ["kind"])
    op.create_index("ix_public_posts_status", "public_posts", ["status"])


def downgrade() -> None:
    op.drop_table("public_posts")
    op.drop_table("hospital_profiles")
