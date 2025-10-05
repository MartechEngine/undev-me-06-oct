"""
Add Scan Orchestrator tables and Scan Issues

Revision ID: 0a1b2c3d4e7
Revises: e0f1a2b3c4d6
Create Date: 2025-09-08 20:11:30.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0a1b2c3d4e7"
down_revision: Union[str, None] = "e0f1a2b3c4d6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    dialect = bind.engine.dialect

    # scan_orchestrations
    if not dialect.has_table(bind, "scan_orchestrations"):
        op.create_table(
            "scan_orchestrations",
            sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False, index=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False, index=True),
            sa.Column("scan_id", sa.String(length=36), nullable=False),
            sa.Column("scan_type", sa.String(length=50), nullable=False),
            sa.Column("target_url", sa.String(length=2000), nullable=False),
            sa.Column("current_stage", sa.String(length=30), server_default=sa.text("'queued'")),
            sa.Column("previous_stage", sa.String(length=30)),
            sa.Column("stage_history", sa.JSON()),
            sa.Column("total_subtasks", sa.Integer(), server_default=sa.text("0")),
            sa.Column("completed_subtasks", sa.Integer(), server_default=sa.text("0")),
            sa.Column("failed_subtasks", sa.Integer(), server_default=sa.text("0")),
            sa.Column("progress_percentage", sa.Float(), server_default=sa.text("0.0")),
            sa.Column("estimated_credits", sa.Integer()),
            sa.Column("reserved_credits", sa.Integer()),
            sa.Column("consumed_credits", sa.Integer(), server_default=sa.text("0")),
            sa.Column("reservation_key", sa.String(length=255)),
            sa.Column("scan_config", sa.JSON()),
            sa.Column("priority", sa.Integer(), server_default=sa.text("5")),
            sa.Column("queued_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("started_at", sa.DateTime(timezone=True)),
            sa.Column("completed_at", sa.DateTime(timezone=True)),
            sa.Column("estimated_duration_minutes", sa.Integer()),
            sa.Column("actual_duration_minutes", sa.Integer()),
            sa.Column("scan_results", sa.JSON()),
            sa.Column("artifact_manifest", sa.JSON()),
            sa.Column("error_details", sa.JSON()),
            sa.Column("worker_id", sa.String(length=100)),
            sa.Column("retry_count", sa.Integer(), server_default=sa.text("0")),
            sa.Column("max_retries", sa.Integer(), server_default=sa.text("3")),
        )
        op.create_index("ix_scan_orchestrations_project_stage", "scan_orchestrations", ["project_id", "current_stage"]) 
        op.create_index("ix_scan_orchestrations_scan_id", "scan_orchestrations", ["scan_id"], unique=True) 

    # scan_subtasks
    if not dialect.has_table(bind, "scan_subtasks"):
        op.create_table(
            "scan_subtasks",
            sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("orchestration_id", sa.dialects.postgresql.UUID(as_uuid=True), sa.ForeignKey("scan_orchestrations.id"), nullable=False, index=True),
            sa.Column("subtask_type", sa.String(length=50), nullable=False),
            sa.Column("subtask_name", sa.String(length=255), nullable=False),
            sa.Column("subtask_key", sa.String(length=100), nullable=False),
            sa.Column("status", sa.String(length=20), server_default=sa.text("'pending'")),
            sa.Column("progress_percentage", sa.Float(), server_default=sa.text("0.0")),
            sa.Column("depends_on", sa.JSON()),
            sa.Column("execution_order", sa.Integer(), server_default=sa.text("0")),
            sa.Column("can_run_parallel", sa.Boolean(), server_default=sa.text("true")),
            sa.Column("subtask_config", sa.JSON()),
            sa.Column("timeout_minutes", sa.Integer(), server_default=sa.text("30")),
            sa.Column("started_at", sa.DateTime(timezone=True)),
            sa.Column("completed_at", sa.DateTime(timezone=True)),
            sa.Column("retry_count", sa.Integer(), server_default=sa.text("0")),
            sa.Column("max_retries", sa.Integer(), server_default=sa.text("2")),
            sa.Column("subtask_results", sa.JSON()),
            sa.Column("artifacts_generated", sa.JSON()),
            sa.Column("error_details", sa.JSON()),
            sa.Column("credits_consumed", sa.Integer(), server_default=sa.text("0")),
            sa.Column("api_calls_made", sa.Integer(), server_default=sa.text("0")),
            sa.Column("data_processed_mb", sa.Float()),
            sa.Column("worker_id", sa.String(length=100)),
            sa.Column("worker_node", sa.String(length=100)),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )
        op.create_index("ix_scan_subtasks_orch_status", "scan_subtasks", ["orchestration_id", "status"]) 
        op.create_index("ix_scan_subtasks_key", "scan_subtasks", ["subtask_key"]) 

    # scan_stage_logs
    if not dialect.has_table(bind, "scan_stage_logs"):
        op.create_table(
            "scan_stage_logs",
            sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("orchestration_id", sa.dialects.postgresql.UUID(as_uuid=True), sa.ForeignKey("scan_orchestrations.id"), nullable=False, index=True),
            sa.Column("from_stage", sa.String(length=30)),
            sa.Column("to_stage", sa.String(length=30), nullable=False),
            sa.Column("transition_reason", sa.String(length=255)),
            sa.Column("event_type", sa.String(length=50), nullable=False),
            sa.Column("event_data", sa.JSON()),
            sa.Column("message", sa.Text()),
            sa.Column("subtask_id", sa.dialects.postgresql.UUID(as_uuid=True)),
            sa.Column("worker_id", sa.String(length=100)),
            sa.Column("timestamp", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("duration_ms", sa.Integer()),
        )
        op.create_index("ix_scan_stage_logs_orch_time", "scan_stage_logs", ["orchestration_id", "timestamp"]) 

    # scan_artifacts
    if not dialect.has_table(bind, "scan_artifacts"):
        op.create_table(
            "scan_artifacts",
            sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("orchestration_id", sa.dialects.postgresql.UUID(as_uuid=True), sa.ForeignKey("scan_orchestrations.id"), nullable=False, index=True),
            sa.Column("subtask_id", sa.dialects.postgresql.UUID(as_uuid=True), sa.ForeignKey("scan_subtasks.id"), index=True),
            sa.Column("artifact_type", sa.String(length=50), nullable=False),
            sa.Column("artifact_name", sa.String(length=255), nullable=False),
            sa.Column("artifact_key", sa.String(length=100), nullable=False),
            sa.Column("file_path", sa.String(length=1000)),
            sa.Column("file_size_bytes", sa.Integer()),
            sa.Column("mime_type", sa.String(length=100)),
            sa.Column("file_hash", sa.String(length=64)),
            sa.Column("storage_provider", sa.String(length=50)),
            sa.Column("storage_uri", sa.String(length=1000)),
            sa.Column("is_public", sa.Boolean(), server_default=sa.text("false")),
            sa.Column("expires_at", sa.DateTime(timezone=True)),
            sa.Column("artifact_metadata", sa.JSON()),
            sa.Column("tags", sa.JSON()),
            sa.Column("download_count", sa.Integer(), server_default=sa.text("0")),
            sa.Column("last_accessed_at", sa.DateTime(timezone=True)),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )
        op.create_index("ix_scan_artifacts_orch", "scan_artifacts", ["orchestration_id"]) 
        op.create_index("ix_scan_artifacts_subtask", "scan_artifacts", ["subtask_id"]) 

    # scan_dependencies
    if not dialect.has_table(bind, "scan_dependencies"):
        op.create_table(
            "scan_dependencies",
            sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("dependent_scan_id", sa.dialects.postgresql.UUID(as_uuid=True), sa.ForeignKey("scan_orchestrations.id"), nullable=False, index=True),
            sa.Column("prerequisite_scan_id", sa.dialects.postgresql.UUID(as_uuid=True), sa.ForeignKey("scan_orchestrations.id"), nullable=False, index=True),
            sa.Column("dependency_type", sa.String(length=50), nullable=False),
            sa.Column("condition_config", sa.JSON()),
            sa.Column("is_satisfied", sa.Boolean(), server_default=sa.text("false")),
            sa.Column("satisfied_at", sa.DateTime(timezone=True)),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )
        op.create_index("ix_scan_dependencies_pair", "scan_dependencies", ["dependent_scan_id", "prerequisite_scan_id"]) 

    # scan_issues + enum
    if not dialect.has_table(bind, "scan_issues"):
        # Ensure enum type exists without raising on re-run
        op.execute(
            """
            DO $$
            BEGIN
                IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'issue_severity') THEN
                    CREATE TYPE issue_severity AS ENUM ('critical','high','medium','low');
                END IF;
            END
            $$;
            """
        )
        op.create_table(
            "scan_issues",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("scan_id", sa.CHAR(length=36)),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id")),
            sa.Column("issue_name", sa.String(), index=True),
            sa.Column("pillar", sa.String(), index=True),
            sa.Column("severity", sa.String(length=20), index=True),
            sa.Column("description", sa.String()),
            sa.Column("why_it_matters", sa.String()),
            sa.Column("how_to_fix", sa.String()),
            sa.Column("affected_pages_count", sa.Integer()),
            sa.Column("key_metrics", sa.JSON()),
            sa.Column("example_pages", sa.JSON()),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )
        op.create_index("ix_scan_issues_project_severity", "scan_issues", ["project_id", "severity"]) 
        op.create_index("ix_scan_issues_scan_id", "scan_issues", ["scan_id"]) 
        # Convert severity to enum type now that table exists
        op.execute("ALTER TABLE scan_issues ALTER COLUMN severity TYPE issue_severity USING severity::issue_severity")


def downgrade() -> None:
    op.drop_index("ix_scan_issues_project_severity", table_name="scan_issues")
    op.drop_table("scan_issues")
    try:
        sa.Enum(name="issue_severity").drop(op.get_bind(), checkfirst=True)
    except Exception:
        pass

    op.drop_index("ix_scan_dependencies_pair", table_name="scan_dependencies")
    op.drop_table("scan_dependencies")

    op.drop_index("ix_scan_artifacts_subtask", table_name="scan_artifacts")
    op.drop_index("ix_scan_artifacts_orch", table_name="scan_artifacts")
    op.drop_table("scan_artifacts")

    op.drop_index("ix_scan_stage_logs_orch_time", table_name="scan_stage_logs")
    op.drop_table("scan_stage_logs")

    op.drop_index("ix_scan_subtasks_key", table_name="scan_subtasks")
    op.drop_index("ix_scan_subtasks_orch_status", table_name="scan_subtasks")
    op.drop_table("scan_subtasks")

    op.drop_index("ix_scan_orchestrations_scan_id", table_name="scan_orchestrations")
    op.drop_index("ix_scan_orchestrations_project_stage", table_name="scan_orchestrations")
    op.drop_table("scan_orchestrations")
