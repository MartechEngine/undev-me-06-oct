"""
Add Content Authoring tables: content_briefs, content_drafts

Revision ID: 14f6a7b8c9d0
Revises: 13d4e5f6a7b8
Create Date: 2025-09-08 20:30:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "14f6a7b8c9d0"
down_revision: Union[str, None] = "13d4e5f6a7b8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()

    # Ensure enum type for content status exists
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'content_status') THEN
                CREATE TYPE content_status AS ENUM ('idea','brief','draft','in_review','approved','scheduled','published','archived');
            END IF;
        END
        $$;
        """
    )

    # content_briefs
    op.create_table(
        "content_briefs",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False, index=True),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, index=True, server_default=sa.text("'idea'")),
        sa.Column("target_keyword", sa.String(), index=True),
        sa.Column("content_type", sa.String()),
        sa.Column("word_count_target", sa.Integer()),
        sa.Column("brief_content", sa.Text()),
        sa.Column("outline", sa.JSON()),
        sa.Column("scheduled_for", sa.DateTime(timezone=True), index=True),
        sa.Column("assignee_id", sa.Integer(), sa.ForeignKey("users.id")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    # cast to enum (drop default first to avoid cast error, then re-set default)
    op.execute("ALTER TABLE content_briefs ALTER COLUMN status DROP DEFAULT")
    op.execute("ALTER TABLE content_briefs ALTER COLUMN status TYPE content_status USING status::content_status")
    op.execute("ALTER TABLE content_briefs ALTER COLUMN status SET DEFAULT 'idea'::content_status")

    # content_drafts
    op.create_table(
        "content_drafts",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("brief_id", sa.Integer(), sa.ForeignKey("content_briefs.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("content", sa.Text()),
        sa.Column("seo_analysis", sa.JSON()),
        sa.Column("overall_score", sa.Float()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )


def downgrade() -> None:
    op.drop_table("content_drafts")
    op.drop_table("content_briefs")
    try:
        # drop enum last
        op.execute("DROP TYPE IF EXISTS content_status")
    except Exception:
        pass
