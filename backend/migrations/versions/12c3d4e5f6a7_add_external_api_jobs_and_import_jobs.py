"""
Add External API Jobs (single-flight) and Import Jobs tables

Revision ID: 12c3d4e5f6a7
Revises: 11a2b3c4d5e6
Create Date: 2025-09-08 20:15:30.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql as psql

# revision identifiers, used by Alembic.
revision: str = "12c3d4e5f6a7"
down_revision: Union[str, None] = "11a2b3c4d5e6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    # external_api_jobs (single-flight)
    if "external_api_jobs" not in inspector.get_table_names():
        op.create_table(
            "external_api_jobs",
            sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True, nullable=False),
            sa.Column("key", sa.Text(), nullable=False),
            sa.Column("provider", sa.Text(), nullable=False),
            sa.Column("endpoint", sa.Text(), nullable=False),
            sa.Column("params_hash", sa.Text(), nullable=False),
            sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'queued'")),
            sa.Column("last_error", sa.Text(), nullable=True),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
            sa.CheckConstraint(
                "status IN ('queued','running','succeeded','failed','canceled')",
                name="ck_external_api_jobs_status",
            ),
        )
        # Unique active single-flight index on key when queued/running
        op.create_index(
            "uq_external_api_jobs_key_active",
            "external_api_jobs",
            ["key"],
            unique=True,
            postgresql_where=sa.text("status IN ('queued','running')"),
        )
        # Lookup index
        op.create_index(
            "idx_external_api_jobs_lookup",
            "external_api_jobs",
            ["provider", "endpoint", "params_hash"],
            unique=False,
        )

    # import_jobs
    if "import_jobs" not in inspector.get_table_names():
        op.create_table(
            "import_jobs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True, nullable=False),
            sa.Column("job_id", sa.String(), nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False),
            sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("type", sa.String(), nullable=False),
            sa.Column("state", sa.String(), nullable=False, server_default=sa.text("'queued'")),
            sa.Column("processed_rows", sa.Integer(), nullable=False, server_default=sa.text("'0'")),
            sa.Column("total_rows", sa.Integer(), nullable=True),
            sa.Column("invalid_rows", sa.Integer(), nullable=False, server_default=sa.text("'0'")),
            sa.Column("error_report_url", sa.String(), nullable=True),
            sa.Column("queued_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        )
        # Indexes and uniqueness
        op.create_index("uq_import_jobs_job_id", "import_jobs", ["job_id"], unique=True)
        op.create_index("ix_import_jobs_project", "import_jobs", ["project_id"])
        op.create_index("ix_import_jobs_creator", "import_jobs", ["created_by_user_id"])
        op.create_index("ix_import_jobs_state", "import_jobs", ["state"])


def downgrade() -> None:
    op.drop_index("ix_import_jobs_state", table_name="import_jobs")
    op.drop_index("ix_import_jobs_creator", table_name="import_jobs")
    op.drop_index("ix_import_jobs_project", table_name="import_jobs")
    op.drop_index("uq_import_jobs_job_id", table_name="import_jobs")
    op.drop_table("import_jobs")

    op.drop_index("idx_external_api_jobs_lookup", table_name="external_api_jobs")
    op.drop_index("uq_external_api_jobs_key_active", table_name="external_api_jobs")
    op.drop_table("external_api_jobs")
