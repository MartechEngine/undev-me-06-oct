"""
Add Reporting suite tables: report_templates, reports, report_schedules, report_sections, evidence_artifacts, report_artifact_associations, report_generation_jobs

Revision ID: 17c8d9e0f1a2
Revises: 16b7c8d9e0f1
Create Date: 2025-09-08 20:39:10.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "17c8d9e0f1a2"
down_revision: Union[str, None] = "16b7c8d9e0f1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    # report_templates
    if "report_templates" not in inspector.get_table_names():
        op.create_table(
            "report_templates",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=True, index=True),
            sa.Column("name", sa.String(length=200), nullable=False),
            sa.Column("description", sa.Text()),
            sa.Column("category", sa.String(length=50), nullable=False),
            sa.Column("template_config", sa.JSON(), nullable=False),
            sa.Column("default_parameters", sa.JSON()),
            sa.Column("required_data_sources", sa.JSON()),
            sa.Column("cover_image_config", sa.JSON()),
            sa.Column("brand_settings", sa.JSON()),
            sa.Column("layout_settings", sa.JSON()),
            sa.Column("is_global", sa.Boolean(), server_default=sa.text("false")),
            sa.Column("is_active", sa.Boolean(), server_default=sa.text("true")),
            sa.Column("usage_count", sa.Integer(), server_default=sa.text("0")),
            sa.Column("version", sa.String(length=20), server_default=sa.text("'1.0'")),
            sa.Column("parent_template_id", sa.Integer(), sa.ForeignKey("report_templates.id")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )
        op.create_index("idx_report_templates_project", "report_templates", ["project_id"]) 

    # reports
    if "reports" not in inspector.get_table_names():
        op.create_table(
            "reports",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False, index=True),
            sa.Column("template_id", sa.Integer(), sa.ForeignKey("report_templates.id"), nullable=False),
            sa.Column("name", sa.String(length=200), nullable=False),
            sa.Column("description", sa.Text()),
            sa.Column("date_range_start", sa.DateTime(timezone=True)),
            sa.Column("date_range_end", sa.DateTime(timezone=True)),
            sa.Column("parameters", sa.JSON()),
            sa.Column("status", sa.String(length=20), server_default=sa.text("'draft'")),
            sa.Column("progress_percentage", sa.Integer(), server_default=sa.text("0")),
            sa.Column("error_message", sa.Text()),
            sa.Column("output_formats", sa.JSON()),
            sa.Column("file_paths", sa.JSON()),
            sa.Column("download_urls", sa.JSON()),
            sa.Column("evidence_artifacts", sa.JSON()),
            sa.Column("blog_evidence_appendix", sa.JSON()),
            sa.Column("generation_time_seconds", sa.Float()),
            sa.Column("file_size_bytes", sa.Integer()),
            sa.Column("page_count", sa.Integer()),
            sa.Column("is_stakeholder_version", sa.Boolean(), server_default=sa.text("false")),
            sa.Column("access_permissions", sa.JSON()),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("completed_at", sa.DateTime(timezone=True)),
        )
        op.create_index("idx_reports_project_status", "reports", ["project_id", "status"]) 

    # report_schedules
    if "report_schedules" not in inspector.get_table_names():
        op.create_table(
            "report_schedules",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False, index=True),
            sa.Column("template_id", sa.Integer(), sa.ForeignKey("report_templates.id"), nullable=False),
            sa.Column("name", sa.String(length=200), nullable=False),
            sa.Column("description", sa.Text()),
            sa.Column("frequency", sa.String(length=20), nullable=False),
            sa.Column("day_of_week", sa.Integer()),
            sa.Column("day_of_month", sa.Integer()),
            sa.Column("hour", sa.Integer(), server_default=sa.text("9")),
            sa.Column("minute", sa.Integer(), server_default=sa.text("0")),
            sa.Column("timezone", sa.String(length=50), server_default=sa.text("'UTC'")),
            sa.Column("auto_date_range", sa.Boolean(), server_default=sa.text("true")),
            sa.Column("parameters", sa.JSON()),
            sa.Column("output_formats", sa.JSON()),
            sa.Column("is_active", sa.Boolean(), server_default=sa.text("true")),
            sa.Column("last_run_at", sa.DateTime(timezone=True)),
            sa.Column("next_run_at", sa.DateTime(timezone=True)),
            sa.Column("run_count", sa.Integer(), server_default=sa.text("0")),
            sa.Column("failure_count", sa.Integer(), server_default=sa.text("0")),
            sa.Column("generate_stakeholder_version", sa.Boolean(), server_default=sa.text("false")),
            sa.Column("auto_cleanup_days", sa.Integer(), server_default=sa.text("90")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )

    # report_sections
    if "report_sections" not in inspector.get_table_names():
        op.create_table(
            "report_sections",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("report_id", sa.Integer(), sa.ForeignKey("reports.id", ondelete="CASCADE"), nullable=False),
            sa.Column("section_key", sa.String(length=100), nullable=False),
            sa.Column("title", sa.String(length=200), nullable=False),
            sa.Column("description", sa.Text()),
            sa.Column("section_type", sa.String(length=50), nullable=False),
            sa.Column("order_index", sa.Integer(), server_default=sa.text("0")),
            sa.Column("content_data", sa.JSON()),
            sa.Column("chart_config", sa.JSON()),
            sa.Column("table_data", sa.JSON()),
            sa.Column("styling", sa.JSON()),
            sa.Column("include_in_toc", sa.Boolean(), server_default=sa.text("true")),
            sa.Column("is_generated", sa.Boolean(), server_default=sa.text("false")),
            sa.Column("generation_error", sa.Text()),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )
        op.create_index("idx_report_sections_report", "report_sections", ["report_id"]) 

    # evidence_artifacts
    if "evidence_artifacts" not in inspector.get_table_names():
        op.create_table(
            "evidence_artifacts",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False, index=True),
            sa.Column("name", sa.String(length=200), nullable=False),
            sa.Column("description", sa.Text()),
            sa.Column("artifact_type", sa.String(length=50), nullable=False),
            sa.Column("source_type", sa.String(length=50)),
            sa.Column("source_id", sa.String(length=100)),
            sa.Column("source_url", sa.String(length=500)),
            sa.Column("file_path", sa.String(length=500)),
            sa.Column("file_size", sa.Integer()),
            sa.Column("mime_type", sa.String(length=100)),
            sa.Column("metadata_json", sa.JSON()),
            sa.Column("ttl_expires_at", sa.DateTime(timezone=True)),
            sa.Column("is_expired", sa.Boolean(), server_default=sa.text("false")),
            sa.Column("usage_count", sa.Integer(), server_default=sa.text("0")),
            sa.Column("last_accessed_at", sa.DateTime(timezone=True)),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )

    # report_artifact_associations
    if "report_artifact_associations" not in inspector.get_table_names():
        op.create_table(
            "report_artifact_associations",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("report_id", sa.Integer(), sa.ForeignKey("reports.id", ondelete="CASCADE"), nullable=False),
            sa.Column("artifact_id", sa.Integer(), sa.ForeignKey("evidence_artifacts.id", ondelete="CASCADE"), nullable=False),
            sa.Column("section_key", sa.String(length=100)),
            sa.Column("usage_context", sa.String(length=200)),
            sa.Column("order_index", sa.Integer(), server_default=sa.text("0")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )
        op.create_index("idx_report_artifact_assoc_report", "report_artifact_associations", ["report_id"]) 
        op.create_index("idx_report_artifact_assoc_artifact", "report_artifact_associations", ["artifact_id"]) 

    # report_generation_jobs
    if "report_generation_jobs" not in inspector.get_table_names():
        op.create_table(
            "report_generation_jobs",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False, index=True),
            sa.Column("report_id", sa.Integer(), sa.ForeignKey("reports.id"), nullable=False),
            sa.Column("schedule_id", sa.Integer(), sa.ForeignKey("report_schedules.id"), nullable=True),
            sa.Column("job_type", sa.String(length=50), server_default=sa.text("'manual'")),
            sa.Column("parameters", sa.JSON()),
            sa.Column("output_formats", sa.JSON()),
            sa.Column("status", sa.String(length=20), server_default=sa.text("'generating'")),
            sa.Column("progress_percentage", sa.Integer(), server_default=sa.text("0")),
            sa.Column("current_section", sa.String(length=100)),
            sa.Column("error_message", sa.Text()),
            sa.Column("start_time", sa.DateTime(timezone=True)),
            sa.Column("end_time", sa.DateTime(timezone=True)),
            sa.Column("generation_time_seconds", sa.Float()),
            sa.Column("generated_files", sa.JSON()),
            sa.Column("download_urls", sa.JSON()),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )


def downgrade() -> None:
    op.drop_table("report_generation_jobs")
    op.drop_index("idx_report_artifact_assoc_artifact", table_name="report_artifact_associations")
    op.drop_index("idx_report_artifact_assoc_report", table_name="report_artifact_associations")
    op.drop_table("report_artifact_associations")
    op.drop_table("evidence_artifacts")
    op.drop_index("idx_report_sections_report", table_name="report_sections")
    op.drop_table("report_sections")
    op.drop_table("report_schedules")
    op.drop_index("idx_reports_project_status", table_name="reports")
    op.drop_table("reports")
    op.drop_index("idx_report_templates_project", table_name="report_templates")
    op.drop_table("report_templates")