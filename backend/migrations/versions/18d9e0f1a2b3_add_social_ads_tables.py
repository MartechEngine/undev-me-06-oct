"""
Add Social & Ads tables: social_campaigns, social_posts, creative_presets, social_assets, social_post_assets, content_generation_jobs, social_calendar_events, social_analytics

Revision ID: 18d9e0f1a2b3
Revises: 17c8d9e0f1a2
Create Date: 2025-09-08 20:44:30.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "18d9e0f1a2b3"
down_revision: Union[str, None] = "17c8d9e0f1a2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create enum types if not exist
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'social_platform') THEN
                CREATE TYPE social_platform AS ENUM ('facebook','instagram','twitter','linkedin','tiktok','youtube','pinterest');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'content_type') THEN
                CREATE TYPE content_type AS ENUM ('text_post','image_post','video_post','carousel','story','reel','thread','poll');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'social_post_status') THEN
                CREATE TYPE social_post_status AS ENUM ('planned','draft','approved','scheduled','published','failed','archived');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'creative_preset_category') THEN
                CREATE TYPE creative_preset_category AS ENUM ('social_media','advertising','branding','promotional','educational','seasonal');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'social_asset_type') THEN
                CREATE TYPE social_asset_type AS ENUM ('image','video','gif','document','audio');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'social_export_format') THEN
                CREATE TYPE social_export_format AS ENUM ('original','square_1x1','landscape_16x9','portrait_9x16','story_9x16','cover_16x9');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'generation_status') THEN
                CREATE TYPE generation_status AS ENUM ('pending','generating','completed','failed','cancelled');
            END IF;
        END
        $$;
        """
    )

    # social_campaigns
    op.create_table(
        "social_campaigns",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False, index=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("theme", sa.Text()),
        sa.Column("brand_voice", sa.Text()),
        sa.Column("start_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("target_platforms", sa.JSON(), nullable=False),
        sa.Column("posting_frequency", sa.String(length=50)),
        sa.Column("content_types", sa.JSON()),
        sa.Column("campaign_goals", sa.JSON()),
        sa.Column("target_audience", sa.JSON()),
        sa.Column("budget_allocation", sa.JSON()),
        sa.Column("hashtag_strategy", sa.JSON()),
        sa.Column("posting_times", sa.JSON()),
        sa.Column("total_posts_planned", sa.Integer(), server_default=sa.text("0")),
        sa.Column("total_posts_published", sa.Integer(), server_default=sa.text("0")),
        sa.Column("engagement_target", sa.Float()),
        sa.Column("reach_target", sa.Integer()),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("auto_publish", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("approval_required", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("idx_social_campaigns_project_active", "social_campaigns", ["project_id", "is_active"]) 

    # social_posts (create text columns then cast to enum types)
    op.create_table(
        "social_posts",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("campaign_id", sa.Integer(), sa.ForeignKey("social_campaigns.id", ondelete="SET NULL"), index=True),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False, index=True),
        sa.Column("platform", sa.String(length=20), nullable=False),
        sa.Column("content_type", sa.String(length=20), nullable=False),
        sa.Column("scheduled_date", sa.DateTime(timezone=True), index=True),
        sa.Column("published_date", sa.DateTime(timezone=True)),
        sa.Column("timezone", sa.String(length=50), server_default=sa.text("'UTC'")),
        sa.Column("post_copy", sa.Text()),
        sa.Column("hashtags", sa.JSON()),
        sa.Column("mentions", sa.JSON()),
        sa.Column("media_assets", sa.JSON()),
        sa.Column("link_url", sa.String(length=500)),
        sa.Column("ai_generated_idea", sa.JSON()),
        sa.Column("creative_preset_id", sa.Integer(), nullable=True),
        sa.Column("tone_of_voice", sa.String(length=100)),
        sa.Column("target_audience_segment", sa.String(length=200)),
        sa.Column("status", sa.String(length=20), nullable=False, server_default=sa.text("'planned'"), index=True),
        sa.Column("approval_notes", sa.Text()),
        sa.Column("performance_metrics", sa.JSON()),
        sa.Column("export_count", sa.Integer(), server_default=sa.text("0")),
        sa.Column("last_exported_at", sa.DateTime(timezone=True)),
        sa.Column("export_formats_used", sa.JSON()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    # Cast social_posts enums
    op.execute("ALTER TABLE social_posts ALTER COLUMN platform TYPE social_platform USING platform::social_platform")
    op.execute("ALTER TABLE social_posts ALTER COLUMN content_type TYPE content_type USING content_type::content_type")
    op.execute("ALTER TABLE social_posts ALTER COLUMN status DROP DEFAULT")
    op.execute("ALTER TABLE social_posts ALTER COLUMN status TYPE social_post_status USING status::social_post_status")
    op.execute("ALTER TABLE social_posts ALTER COLUMN status SET DEFAULT 'planned'::social_post_status")

    # creative_presets (create text columns then cast specific ones)
    op.create_table(
        "creative_presets",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False, index=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("category", sa.String(length=50), nullable=False),
        sa.Column("target_platform", sa.String(length=20)),
        sa.Column("content_type", sa.String(length=20)),
        sa.Column("dimensions", sa.JSON()),
        sa.Column("safe_zones", sa.JSON()),
        sa.Column("brand_colors", sa.JSON()),
        sa.Column("brand_fonts", sa.JSON()),
        sa.Column("logo_placement", sa.JSON()),
        sa.Column("brand_voice_guidelines", sa.Text()),
        sa.Column("template_config", sa.JSON()),
        sa.Column("default_prompt", sa.Text()),
        sa.Column("style_parameters", sa.JSON()),
        sa.Column("usage_count", sa.Integer(), server_default=sa.text("0")),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("is_default", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.execute("ALTER TABLE creative_presets ALTER COLUMN category TYPE creative_preset_category USING category::creative_preset_category")
    op.execute("ALTER TABLE creative_presets ALTER COLUMN target_platform TYPE social_platform USING target_platform::social_platform")
    op.execute("ALTER TABLE creative_presets ALTER COLUMN content_type TYPE content_type USING content_type::content_type")

    # social_assets
    op.create_table(
        "social_assets",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False, index=True),
        sa.Column("creative_preset_id", sa.Integer(), sa.ForeignKey("creative_presets.id", ondelete="SET NULL")),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("asset_type", sa.String(length=20), nullable=False),
        sa.Column("file_path", sa.String(length=500), nullable=False),
        sa.Column("file_size", sa.Integer()),
        sa.Column("dimensions", sa.JSON()),
        sa.Column("duration", sa.Float()),
        sa.Column("format", sa.String(length=50)),
        sa.Column("generation_prompt", sa.Text()),
        sa.Column("generation_seed", sa.String(length=100)),
        sa.Column("model_version", sa.String(length=50)),
        sa.Column("generation_parameters", sa.JSON()),
        sa.Column("version", sa.Integer(), server_default=sa.text("1")),
        sa.Column("parent_asset_id", sa.Integer(), sa.ForeignKey("social_assets.id", ondelete="SET NULL")),
        sa.Column("is_original", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("tags", sa.JSON()),
        sa.Column("folder_path", sa.String(length=500)),
        sa.Column("usage_count", sa.Integer(), server_default=sa.text("0")),
        sa.Column("brand_compliant", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("compliance_notes", sa.Text()),
        sa.Column("available_formats", sa.JSON()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.execute("ALTER TABLE social_assets ALTER COLUMN asset_type TYPE social_asset_type USING asset_type::social_asset_type")

    # social_post_assets
    op.create_table(
        "social_post_assets",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("post_id", sa.Integer(), sa.ForeignKey("social_posts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("asset_id", sa.Integer(), sa.ForeignKey("social_assets.id", ondelete="CASCADE"), nullable=False),
        sa.Column("order_index", sa.Integer(), server_default=sa.text("0")),
        sa.Column("is_primary", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("export_format", sa.String(length=20)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.execute("ALTER TABLE social_post_assets ALTER COLUMN export_format TYPE social_export_format USING export_format::social_export_format")
    op.create_index("idx_social_post_assets_post", "social_post_assets", ["post_id"]) 
    op.create_index("idx_social_post_assets_asset", "social_post_assets", ["asset_id"]) 

    # content_generation_jobs
    op.create_table(
        "content_generation_jobs",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False, index=True),
        sa.Column("post_id", sa.Integer(), sa.ForeignKey("social_posts.id", ondelete="SET NULL")),
        sa.Column("creative_preset_id", sa.Integer(), sa.ForeignKey("creative_presets.id", ondelete="SET NULL")),
        sa.Column("job_type", sa.String(length=50), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("parameters", sa.JSON()),
        sa.Column("status", sa.String(length=20), server_default=sa.text("'pending'")),
        sa.Column("progress_percentage", sa.Integer(), server_default=sa.text("0")),
        sa.Column("error_message", sa.Text()),
        sa.Column("generated_content", sa.JSON()),
        sa.Column("generated_assets", sa.JSON()),
        sa.Column("estimated_credits", sa.Integer()),
        sa.Column("actual_credits_used", sa.Integer()),
        sa.Column("generation_time_seconds", sa.Float()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
    )
    op.execute("ALTER TABLE content_generation_jobs ALTER COLUMN status DROP DEFAULT")
    op.execute("ALTER TABLE content_generation_jobs ALTER COLUMN status TYPE generation_status USING status::generation_status")
    op.execute("ALTER TABLE content_generation_jobs ALTER COLUMN status SET DEFAULT 'pending'::generation_status")

    # social_calendar_events
    op.create_table(
        "social_calendar_events",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False, index=True),
        sa.Column("campaign_id", sa.Integer(), sa.ForeignKey("social_campaigns.id", ondelete="SET NULL")),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("event_type", sa.String(length=50)),
        sa.Column("start_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_date", sa.DateTime(timezone=True)),
        sa.Column("all_day", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("timezone", sa.String(length=50), server_default=sa.text("'UTC'")),
        sa.Column("priority", sa.String(length=20), server_default=sa.text("'medium'")),
        sa.Column("status", sa.String(length=20), server_default=sa.text("'planned'")),
        sa.Column("related_posts", sa.JSON()),
        sa.Column("assigned_to", sa.String(length=100)),
        sa.Column("reminder_minutes", sa.Integer()),
        sa.Column("notification_sent", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    # social_analytics
    op.create_table(
        "social_analytics",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False, index=True),
        sa.Column("post_id", sa.Integer(), sa.ForeignKey("social_posts.id", ondelete="SET NULL")),
        sa.Column("campaign_id", sa.Integer(), sa.ForeignKey("social_campaigns.id", ondelete="SET NULL")),
        sa.Column("date", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("platform", sa.String(length=20), nullable=False),
        sa.Column("impressions", sa.Integer(), server_default=sa.text("0")),
        sa.Column("reach", sa.Integer(), server_default=sa.text("0")),
        sa.Column("likes", sa.Integer(), server_default=sa.text("0")),
        sa.Column("comments", sa.Integer(), server_default=sa.text("0")),
        sa.Column("shares", sa.Integer(), server_default=sa.text("0")),
        sa.Column("saves", sa.Integer(), server_default=sa.text("0")),
        sa.Column("clicks", sa.Integer(), server_default=sa.text("0")),
        sa.Column("engagement_rate", sa.Float(), server_default=sa.text("0.0")),
        sa.Column("click_through_rate", sa.Float(), server_default=sa.text("0.0")),
        sa.Column("platform_metrics", sa.JSON()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.execute("ALTER TABLE social_analytics ALTER COLUMN platform TYPE social_platform USING platform::social_platform")


def downgrade() -> None:
    op.drop_table("social_analytics")
    op.drop_table("social_calendar_events")
    op.drop_index("idx_social_post_assets_asset", table_name="social_post_assets")
    op.drop_index("idx_social_post_assets_post", table_name="social_post_assets")
    op.drop_table("social_post_assets")
    op.drop_table("social_assets")
    op.drop_table("creative_presets")
    op.drop_table("social_posts")
    op.drop_index("idx_social_campaigns_project_active", table_name="social_campaigns")
    op.drop_table("social_campaigns")
    # drop types last
    op.execute("DROP TYPE IF EXISTS generation_status")
    op.execute("DROP TYPE IF EXISTS social_export_format")
    op.execute("DROP TYPE IF EXISTS social_asset_type")
    op.execute("DROP TYPE IF EXISTS creative_preset_category")
    op.execute("DROP TYPE IF EXISTS social_post_status")
    op.execute("DROP TYPE IF EXISTS content_type")
    op.execute("DROP TYPE IF EXISTS social_platform")
