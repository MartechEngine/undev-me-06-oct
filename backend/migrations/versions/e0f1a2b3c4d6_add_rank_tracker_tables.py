"""
Add Rank Tracker tables: tracked_keywords, ranking_history, serp_features, local_rankings

Revision ID: e0f1a2b3c4d6
Revises: e9a1b2c3d4e5
Create Date: 2025-09-08 20:06:30.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql as psql

# revision identifiers, used by Alembic.
revision: str = "e0f1a2b3c4d6"
down_revision: Union[str, None] = "e9a1b2c3d4e5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    dialect = bind.engine.dialect

    # tracked_keywords
    if not dialect.has_table(bind, "tracked_keywords"):
        op.create_table(
            "tracked_keywords",
            sa.Column("id", sa.Integer(), primary_key=True, index=True, nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False),
            sa.Column("keyword", sa.String(length=500), nullable=False),
            sa.Column("target_url", sa.String(length=2000)),
            sa.Column("status", sa.String(length=20), server_default=sa.text("'active'")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("search_engine", sa.String(length=20), server_default=sa.text("'google'")),
            sa.Column("location", sa.String(length=100)),
            sa.Column("language", sa.String(length=10), server_default=sa.text("'en'")),
            sa.Column("device", sa.String(length=20), server_default=sa.text("'desktop'")),
            sa.Column("last_checked", sa.DateTime(timezone=True)),
            sa.Column("next_check", sa.DateTime(timezone=True)),
            sa.Column("check_frequency", sa.String(length=20), server_default=sa.text("'daily'")),
            sa.Column("cost_per_check", sa.Float(), server_default=sa.text("1.0")),
            sa.Column("total_checks", sa.Integer(), server_default=sa.text("0")),
            sa.Column("total_cost", sa.Float(), server_default=sa.text("0.0")),
        )
        op.create_index("idx_tracked_keywords_project_status", "tracked_keywords", ["project_id", "status"]) 
        op.create_index("idx_tracked_keywords_next_check", "tracked_keywords", ["next_check"]) 
        op.create_index("idx_tracked_keywords_keyword", "tracked_keywords", ["keyword"]) 

    # ranking_history
    if not dialect.has_table(bind, "ranking_history"):
        op.create_table(
            "ranking_history",
            sa.Column("id", sa.Integer(), primary_key=True, index=True, nullable=False),
            sa.Column("tracked_keyword_id", sa.Integer(), sa.ForeignKey("tracked_keywords.id"), nullable=False),
            sa.Column("check_date", sa.DateTime(timezone=True), nullable=False),
            sa.Column("position", sa.Integer()),
            sa.Column("previous_position", sa.Integer()),
            sa.Column("position_change", sa.Integer()),
            sa.Column("serp_features", psql.JSONB()),
            sa.Column("competitor_positions", psql.JSONB()),
            sa.Column("search_volume", sa.Integer()),
            sa.Column("cpc", sa.Float()),
            sa.Column("competition", sa.Float()),
            sa.Column("ranking_url", sa.String(length=2000)),
            sa.Column("title", sa.Text()),
            sa.Column("description", sa.Text()),
            sa.Column("click_through_rate", sa.Float()),
            sa.Column("search_visibility", sa.Float()),
            sa.Column("data_source", sa.String(length=50)),
            sa.Column("cost", sa.Float(), server_default=sa.text("1.0")),
            sa.Column("credits_used", sa.Integer(), server_default=sa.text("1")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )
        op.create_index("idx_ranking_history_keyword_date", "ranking_history", ["tracked_keyword_id", "check_date"]) 
        op.create_index("idx_ranking_history_date", "ranking_history", ["check_date"]) 
        op.create_index("idx_ranking_history_position", "ranking_history", ["position"]) 

    # serp_features
    if not dialect.has_table(bind, "serp_features"):
        op.create_table(
            "serp_features",
            sa.Column("id", sa.Integer(), primary_key=True, index=True, nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False),
            sa.Column("keyword", sa.String(length=500), nullable=False),
            sa.Column("feature_type", sa.String(length=50), nullable=False),
            sa.Column("check_date", sa.DateTime(timezone=True), nullable=False),
            sa.Column("is_present", sa.Boolean(), server_default=sa.text("false")),
            sa.Column("position", sa.Integer()),
            sa.Column("content", sa.Text()),
            sa.Column("source_url", sa.String(length=2000)),
            sa.Column("domain", sa.String(length=200)),
            sa.Column("our_presence", sa.Boolean(), server_default=sa.text("false")),
            sa.Column("competitor_presence", psql.JSONB()),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )
        op.create_index("idx_serp_features_project_keyword", "serp_features", ["project_id", "keyword"]) 
        op.create_index("idx_serp_features_type_date", "serp_features", ["feature_type", "check_date"]) 

    # local_rankings
    if not dialect.has_table(bind, "local_rankings"):
        op.create_table(
            "local_rankings",
            sa.Column("id", sa.Integer(), primary_key=True, index=True, nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False),
            sa.Column("tracked_keyword_id", sa.Integer(), sa.ForeignKey("tracked_keywords.id")),
            sa.Column("location", sa.String(length=200), nullable=False),
            sa.Column("radius", sa.Integer(), server_default=sa.text("25")),
            sa.Column("check_date", sa.DateTime(timezone=True), nullable=False),
            sa.Column("local_pack_position", sa.Integer()),
            sa.Column("organic_position", sa.Integer()),
            sa.Column("business_name", sa.String(length=200)),
            sa.Column("address", sa.String(length=500)),
            sa.Column("phone", sa.String(length=50)),
            sa.Column("rating", sa.Float()),
            sa.Column("review_count", sa.Integer()),
            sa.Column("competitor_local_pack", psql.JSONB()),
            sa.Column("market_share", sa.Float()),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )
        op.create_index("idx_local_rankings_project_location", "local_rankings", ["project_id", "location"]) 
        op.create_index("idx_local_rankings_date", "local_rankings", ["check_date"]) 


def downgrade() -> None:
    op.drop_index("idx_local_rankings_date", table_name="local_rankings")
    op.drop_index("idx_local_rankings_project_location", table_name="local_rankings")
    op.drop_table("local_rankings")

    op.drop_index("idx_serp_features_type_date", table_name="serp_features")
    op.drop_index("idx_serp_features_project_keyword", table_name="serp_features")
    op.drop_table("serp_features")

    op.drop_index("idx_ranking_history_position", table_name="ranking_history")
    op.drop_index("idx_ranking_history_date", table_name="ranking_history")
    op.drop_index("idx_ranking_history_keyword_date", table_name="ranking_history")
    op.drop_table("ranking_history")

    op.drop_index("idx_tracked_keywords_keyword", table_name="tracked_keywords")
    op.drop_index("idx_tracked_keywords_next_check", table_name="tracked_keywords")
    op.drop_index("idx_tracked_keywords_project_status", table_name="tracked_keywords")
    op.drop_table("tracked_keywords")
