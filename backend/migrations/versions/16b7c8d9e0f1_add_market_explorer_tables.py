"""
Add Market Explorer suite tables

Revision ID: 16b7c8d9e0f1
Revises: 15a6b7c8d9e0
Create Date: 2025-09-08 20:33:10.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql as psql

# revision identifiers, used by Alembic.
revision: str = "16b7c8d9e0f1"
down_revision: Union[str, None] = "15a6b7c8d9e0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # market_explorers
    op.create_table(
        "market_explorers",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("explorer_id", sa.String(), nullable=False, unique=True),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False, index=True),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("market_name", sa.String(), nullable=False),
        sa.Column("market_segment", sa.String(), nullable=False),
        sa.Column("target_geography", psql.ARRAY(sa.String()), nullable=False),
        sa.Column("market_size_estimate", sa.String()),
        sa.Column("analysis_depth", sa.String(), server_default=sa.text("'comprehensive'")),
        sa.Column("include_competitors", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("include_trends", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("include_opportunities", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("include_threats", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("include_swot", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("status", sa.String(), nullable=False, server_default=sa.text("'queued'")),
        sa.Column("progress_percentage", sa.Integer(), server_default=sa.text("0")),
        sa.Column("current_stage", sa.String()),
        sa.Column("total_competitors_found", sa.Integer(), server_default=sa.text("0")),
        sa.Column("total_trends_identified", sa.Integer(), server_default=sa.text("0")),
        sa.Column("total_opportunities", sa.Integer(), server_default=sa.text("0")),
        sa.Column("market_maturity_score", sa.Float()),
        sa.Column("competition_intensity_score", sa.Float()),
        sa.Column("growth_potential_score", sa.Float()),
        sa.Column("executive_summary", sa.Text()),
        sa.Column("key_insights", sa.JSON()),
        sa.Column("recommendations", sa.JSON()),
        sa.Column("risk_factors", sa.JSON()),
        sa.Column("analysis_duration_minutes", sa.Integer()),
        sa.Column("data_sources_count", sa.Integer(), server_default=sa.text("0")),
        sa.Column("confidence_score", sa.Float()),
        sa.Column("last_updated_data", sa.DateTime(timezone=True)),
        sa.Column("error_message", sa.Text()),
        sa.Column("retry_count", sa.Integer(), server_default=sa.text("0")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
    )
    op.create_index("idx_market_explorer_project_status", "market_explorers", ["project_id", "status"]) 
    op.create_index("idx_market_explorer_created_at", "market_explorers", [sa.text("created_at DESC")]) 

    # market_competitors
    op.create_table(
        "market_competitors",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("competitor_id", sa.String(), nullable=False, unique=True),
        sa.Column("market_explorer_id", sa.Integer(), sa.ForeignKey("market_explorers.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("company_name", sa.String(), nullable=False),
        sa.Column("website_url", sa.String()),
        sa.Column("headquarters_location", sa.String()),
        sa.Column("founded_year", sa.Integer()),
        sa.Column("competitor_tier", sa.String(), nullable=False),
        sa.Column("market_share_percentage", sa.Float()),
        sa.Column("revenue_estimate", sa.String()),
        sa.Column("funding_raised", sa.String()),
        sa.Column("strengths", sa.JSON()),
        sa.Column("weaknesses", sa.JSON()),
        sa.Column("key_products", sa.JSON()),
        sa.Column("pricing_strategy", sa.String()),
        sa.Column("target_customers", sa.JSON()),
        sa.Column("website_traffic_estimate", sa.Integer()),
        sa.Column("social_media_followers", sa.JSON()),
        sa.Column("content_strategy_summary", sa.Text()),
        sa.Column("seo_strength_score", sa.Float()),
        sa.Column("competitive_threat_level", sa.String()),
        sa.Column("differentiation_factors", sa.JSON()),
        sa.Column("potential_partnerships", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("acquisition_target", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("last_analyzed", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("analysis_confidence", sa.Float()),
        sa.Column("data_freshness_days", sa.Integer()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("idx_market_competitor_tier", "market_competitors", ["competitor_tier"]) 

    # market_trends
    op.create_table(
        "market_trends",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("trend_id", sa.String(), nullable=False, unique=True),
        sa.Column("market_explorer_id", sa.Integer(), sa.ForeignKey("market_explorers.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("trend_name", sa.String(), nullable=False),
        sa.Column("trend_type", sa.String(), nullable=False),
        sa.Column("trend_description", sa.Text()),
        sa.Column("impact_level", sa.String()),
        sa.Column("affected_segments", sa.JSON()),
        sa.Column("timeline_months", sa.Integer()),
        sa.Column("adoption_rate_percentage", sa.Float()),
        sa.Column("growth_rate_percentage", sa.Float()),
        sa.Column("market_penetration", sa.Float()),
        sa.Column("supporting_evidence", sa.JSON()),
        sa.Column("data_sources", sa.JSON()),
        sa.Column("expert_opinions", sa.JSON()),
        sa.Column("opportunities_created", sa.JSON()),
        sa.Column("threats_posed", sa.JSON()),
        sa.Column("recommended_actions", sa.JSON()),
        sa.Column("confidence_score", sa.Float()),
        sa.Column("trend_strength", sa.String()),
        sa.Column("predictability", sa.String()),
        sa.Column("identified_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("idx_market_trend_type", "market_trends", ["trend_type"]) 

    # market_opportunities
    op.create_table(
        "market_opportunities",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("opportunity_id", sa.String(), nullable=False, unique=True),
        sa.Column("market_explorer_id", sa.Integer(), sa.ForeignKey("market_explorers.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("opportunity_name", sa.String(), nullable=False),
        sa.Column("opportunity_description", sa.Text()),
        sa.Column("opportunity_category", sa.String()),
        sa.Column("market_size_estimate", sa.String()),
        sa.Column("revenue_potential", sa.String()),
        sa.Column("time_to_market_months", sa.Integer()),
        sa.Column("investment_required", sa.String()),
        sa.Column("feasibility_score", sa.Float()),
        sa.Column("complexity_level", sa.String()),
        sa.Column("required_capabilities", sa.JSON()),
        sa.Column("competitive_advantage", sa.Text()),
        sa.Column("risk_level", sa.String()),
        sa.Column("key_risks", sa.JSON()),
        sa.Column("mitigation_strategies", sa.JSON()),
        sa.Column("priority_score", sa.Float()),
        sa.Column("strategic_alignment", sa.Float()),
        sa.Column("resource_availability", sa.Float()),
        sa.Column("recommended_next_steps", sa.JSON()),
        sa.Column("success_metrics", sa.JSON()),
        sa.Column("timeline_milestones", sa.JSON()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("idx_market_opportunity_priority", "market_opportunities", ["priority_score"]) 

    # market_swot
    op.create_table(
        "market_swot",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("swot_id", sa.String(), nullable=False, unique=True),
        sa.Column("market_explorer_id", sa.Integer(), sa.ForeignKey("market_explorers.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("strengths", sa.JSON()),
        sa.Column("weaknesses", sa.JSON()),
        sa.Column("opportunities", sa.JSON()),
        sa.Column("threats", sa.JSON()),
        sa.Column("so_strategies", sa.JSON()),
        sa.Column("wo_strategies", sa.JSON()),
        sa.Column("st_strategies", sa.JSON()),
        sa.Column("wt_strategies", sa.JSON()),
        sa.Column("analysis_framework", sa.String(), server_default=sa.text("'traditional'")),
        sa.Column("confidence_level", sa.Float()),
        sa.Column("analysis_depth", sa.String()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    # market_visuals
    op.create_table(
        "market_visuals",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("visual_id", sa.String(), nullable=False, unique=True),
        sa.Column("market_explorer_id", sa.Integer(), sa.ForeignKey("market_explorers.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("visual_type", sa.String(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("file_path", sa.String()),
        sa.Column("file_format", sa.String()),
        sa.Column("file_size_bytes", sa.Integer()),
        sa.Column("chart_config", sa.JSON()),
        sa.Column("data_points", sa.JSON()),
        sa.Column("styling_options", sa.JSON()),
        sa.Column("generation_method", sa.String()),
        sa.Column("generation_time_seconds", sa.Float()),
        sa.Column("ai_model_used", sa.String()),
        sa.Column("is_public", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("download_count", sa.Integer(), server_default=sa.text("0")),
        sa.Column("last_accessed", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("idx_market_visual_type", "market_visuals", ["visual_type"]) 

    # market_data_sources
    op.create_table(
        "market_data_sources",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("source_id", sa.String(), nullable=False, unique=True),
        sa.Column("source_name", sa.String(), nullable=False),
        sa.Column("source_type", sa.String(), nullable=False),
        sa.Column("source_url", sa.String()),
        sa.Column("provider_name", sa.String()),
        sa.Column("reliability_score", sa.Float()),
        sa.Column("freshness_hours", sa.Integer()),
        sa.Column("coverage_scope", sa.String()),
        sa.Column("total_queries", sa.Integer(), server_default=sa.text("0")),
        sa.Column("successful_queries", sa.Integer(), server_default=sa.text("0")),
        sa.Column("last_used", sa.DateTime(timezone=True)),
        sa.Column("api_endpoint", sa.String()),
        sa.Column("rate_limit_per_hour", sa.Integer()),
        sa.Column("requires_authentication", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("cost_per_query", sa.Float()),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("last_health_check", sa.DateTime(timezone=True)),
        sa.Column("health_status", sa.String(), server_default=sa.text("'unknown'")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("idx_market_data_source_active", "market_data_sources", ["is_active"]) 


def downgrade() -> None:
    op.drop_table("market_data_sources")
    op.drop_table("market_visuals")
    op.drop_table("market_swot")
    op.drop_table("market_opportunities")
    op.drop_table("market_trends")
    op.drop_table("market_competitors")
    op.drop_table("market_explorers")
