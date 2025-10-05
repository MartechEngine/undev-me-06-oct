"""
Add SEO data tables: psi_results, serp_results, gsc_results

Revision ID: e9a1b2c3d4e5
Revises: d4e5f6a7b8c9
Create Date: 2025-09-08 20:05:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql as psql

# revision identifiers, used by Alembic.
revision: str = "e9a1b2c3d4e5"
down_revision: Union[str, None] = "d4e5f6a7b8c9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # psi_results
    if not op.get_bind().engine.dialect.has_table(op.get_bind(), "psi_results"):
        op.create_table(
            "psi_results",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True, nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("url", sa.Text(), nullable=False),
            sa.Column("device", sa.Text(), nullable=False),
            sa.Column("performance_score", sa.Float()),
            sa.Column("accessibility_score", sa.Float()),
            sa.Column("best_practices_score", sa.Float()),
            sa.Column("seo_score", sa.Float()),
            sa.Column("core_web_vitals", psql.JSONB()),
            sa.Column("opportunities", psql.JSONB()),
            sa.Column("diagnostics", psql.JSONB()),
            sa.Column("tested_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        )
        op.create_index("idx_psi_results_project_tested", "psi_results", ["project_id", "tested_at"]) 
        op.create_index("idx_psi_results_url", "psi_results", ["url"]) 

    # serp_results
    if not op.get_bind().engine.dialect.has_table(op.get_bind(), "serp_results"):
        op.create_table(
            "serp_results",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True, nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("keyword", sa.Text(), nullable=False),
            sa.Column("search_engine", sa.Text(), server_default=sa.text("'google'")),
            sa.Column("location", sa.Text()),
            sa.Column("device", sa.Text(), server_default=sa.text("'desktop'")),
            sa.Column("organic_results", psql.JSONB()),
            sa.Column("serp_features", psql.JSONB()),
            sa.Column("checked_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        )
        op.create_index("idx_serp_results_project_checked", "serp_results", ["project_id", "checked_at"]) 
        op.create_index("idx_serp_results_keyword", "serp_results", ["keyword"]) 

    # gsc_results
    if not op.get_bind().engine.dialect.has_table(op.get_bind(), "gsc_results"):
        op.create_table(
            "gsc_results",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True, nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("site_url", sa.Text(), nullable=False),
            sa.Column("dimensions", psql.JSONB()),
            sa.Column("filters", psql.JSONB()),
            sa.Column("results", psql.JSONB()),
            sa.Column("start_date", sa.DateTime(timezone=True)),
            sa.Column("end_date", sa.DateTime(timezone=True)),
            sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        )
        op.create_index("idx_gsc_results_project_fetched", "gsc_results", ["project_id", "fetched_at"]) 
        op.create_index("idx_gsc_results_site", "gsc_results", ["site_url"]) 


def downgrade() -> None:
    op.drop_index("idx_gsc_results_site", table_name="gsc_results")
    op.drop_index("idx_gsc_results_project_fetched", table_name="gsc_results")
    op.drop_table("gsc_results")

    op.drop_index("idx_serp_results_keyword", table_name="serp_results")
    op.drop_index("idx_serp_results_project_checked", table_name="serp_results")
    op.drop_table("serp_results")

    op.drop_index("idx_psi_results_url", table_name="psi_results")
    op.drop_index("idx_psi_results_project_tested", table_name="psi_results")
    op.drop_table("psi_results")
