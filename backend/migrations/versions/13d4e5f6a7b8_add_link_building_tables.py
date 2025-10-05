"""
Add Link Building tables: backlink_profiles, backlinks, link_intersects, link_prospects, outreach_campaigns, outreach_attempts, broken_links

Revision ID: 13d4e5f6a7b8
Revises: 12c3d4e5f6a7
Create Date: 2025-09-08 20:18:20.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql as psql

# revision identifiers, used by Alembic.
revision: str = "13d4e5f6a7b8"
down_revision: Union[str, None] = "12c3d4e5f6a7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    # backlink_profiles
    if "backlink_profiles" not in inspector.get_table_names():
        op.create_table(
            "backlink_profiles",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False),
            sa.Column("target_url", sa.String(length=2000), nullable=False),
            sa.Column("target_type", sa.String(length=20), server_default=sa.text("'domain'")),
            sa.Column("total_backlinks", sa.Integer(), server_default=sa.text("0")),
            sa.Column("referring_domains", sa.Integer(), server_default=sa.text("0")),
            sa.Column("dofollow_links", sa.Integer(), server_default=sa.text("0")),
            sa.Column("nofollow_links", sa.Integer(), server_default=sa.text("0")),
            sa.Column("domain_rating", sa.Float()),
            sa.Column("url_rating", sa.Float()),
            sa.Column("trust_flow", sa.Float()),
            sa.Column("citation_flow", sa.Float()),
            sa.Column("spam_score", sa.Float()),
            sa.Column("new_links_30d", sa.Integer(), server_default=sa.text("0")),
            sa.Column("lost_links_30d", sa.Integer(), server_default=sa.text("0")),
            sa.Column("link_velocity", sa.Float()),
            sa.Column("top_countries", psql.JSONB()),
            sa.Column("top_languages", psql.JSONB()),
            sa.Column("anchor_text_distribution", psql.JSONB()),
            sa.Column("branded_anchors", sa.Float()),
            sa.Column("exact_match_anchors", sa.Float()),
            sa.Column("data_source", sa.String(length=50), server_default=sa.text("'DataForSEO'")),
            sa.Column("last_updated", sa.DateTime(timezone=True), nullable=False),
            sa.Column("next_update", sa.DateTime(timezone=True)),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )
        op.create_index("idx_backlink_profiles_project_url", "backlink_profiles", ["project_id", "target_url"]) 
        op.create_index("idx_backlink_profiles_updated", "backlink_profiles", ["last_updated"]) 
        op.create_index("idx_backlink_profiles_dr", "backlink_profiles", ["domain_rating"]) 

    # backlinks
    if "backlinks" not in inspector.get_table_names():
        op.create_table(
            "backlinks",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("profile_id", sa.Integer(), sa.ForeignKey("backlink_profiles.id"), nullable=False),
            sa.Column("source_url", sa.String(length=2000), nullable=False),
            sa.Column("source_domain", sa.String(length=500), nullable=False),
            sa.Column("source_title", sa.Text()),
            sa.Column("source_page_rank", sa.Float()),
            sa.Column("target_url", sa.String(length=2000), nullable=False),
            sa.Column("anchor_text", sa.Text()),
            sa.Column("link_type", sa.String(length=20)),
            sa.Column("follow_type", sa.String(length=20)),
            sa.Column("placement", sa.String(length=50)),
            sa.Column("surrounding_text", sa.Text()),
            sa.Column("link_context", sa.String(length=100)),
            sa.Column("domain_rating", sa.Float()),
            sa.Column("page_rating", sa.Float()),
            sa.Column("traffic_estimate", sa.Integer()),
            sa.Column("first_seen", sa.DateTime(timezone=True)),
            sa.Column("last_seen", sa.DateTime(timezone=True)),
            sa.Column("status", sa.String(length=20), server_default=sa.text("'active'")),
            sa.Column("source_country", sa.String(length=10)),
            sa.Column("source_language", sa.String(length=10)),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True)),
        )
        op.create_index("idx_backlinks_source_domain", "backlinks", ["source_domain"]) 
        op.create_index("idx_backlinks_target_url", "backlinks", ["target_url"]) 
        op.create_index("idx_backlinks_status", "backlinks", ["status"]) 
        op.create_index("idx_backlinks_first_seen", "backlinks", ["first_seen"]) 

    # link_intersects
    if "link_intersects" not in inspector.get_table_names():
        op.create_table(
            "link_intersects",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False),
            sa.Column("target_domain", sa.String(length=500), nullable=False),
            sa.Column("competitor_domains", psql.JSONB(), nullable=False),
            sa.Column("common_domains", psql.JSONB()),
            sa.Column("unique_to_competitors", psql.JSONB()),
            sa.Column("unique_to_target", psql.JSONB()),
            sa.Column("total_intersect_domains", sa.Integer(), server_default=sa.text("0")),
            sa.Column("total_intersect_links", sa.Integer(), server_default=sa.text("0")),
            sa.Column("intersect_percentage", sa.Float()),
            sa.Column("opportunity_score", sa.Float()),
            sa.Column("high_value_prospects", psql.JSONB()),
            sa.Column("analysis_date", sa.DateTime(timezone=True), nullable=False),
            sa.Column("analysis_depth", sa.String(length=20), server_default=sa.text("'standard'")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )
        op.create_index("idx_link_intersects_project_target", "link_intersects", ["project_id", "target_domain"]) 
        op.create_index("idx_link_intersects_date", "link_intersects", ["analysis_date"]) 

    # outreach_campaigns
    if "outreach_campaigns" not in inspector.get_table_names():
        op.create_table(
            "outreach_campaigns",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False),
            sa.Column("name", sa.String(length=200), nullable=False),
            sa.Column("description", sa.Text()),
            sa.Column("campaign_type", sa.String(length=50)),
            sa.Column("status", sa.String(length=20), server_default=sa.text("'active'")),
            sa.Column("start_date", sa.DateTime(timezone=True)),
            sa.Column("end_date", sa.DateTime(timezone=True)),
            sa.Column("email_template", sa.Text()),
            sa.Column("follow_up_template", sa.Text()),
            sa.Column("target_content_url", sa.String(length=2000)),
            sa.Column("total_prospects", sa.Integer(), server_default=sa.text("0")),
            sa.Column("emails_sent", sa.Integer(), server_default=sa.text("0")),
            sa.Column("responses_received", sa.Integer(), server_default=sa.text("0")),
            sa.Column("links_acquired", sa.Integer(), server_default=sa.text("0")),
            sa.Column("response_rate", sa.Float(), server_default=sa.text("0.0")),
            sa.Column("success_rate", sa.Float(), server_default=sa.text("0.0")),
            sa.Column("target_links", sa.Integer()),
            sa.Column("target_domains", sa.Integer()),
            sa.Column("budget", sa.Float()),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )
        op.create_index("idx_outreach_campaigns_project_status", "outreach_campaigns", ["project_id", "status"]) 
        op.create_index("idx_outreach_campaigns_type", "outreach_campaigns", ["campaign_type"]) 

    # link_prospects
    if "link_prospects" not in inspector.get_table_names():
        op.create_table(
            "link_prospects",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False),
            sa.Column("domain", sa.String(length=500), nullable=False),
            sa.Column("target_url", sa.String(length=2000)),
            sa.Column("contact_email", sa.String(length=200)),
            sa.Column("contact_name", sa.String(length=200)),
            sa.Column("domain_rating", sa.Float()),
            sa.Column("traffic_estimate", sa.Integer()),
            sa.Column("relevance_score", sa.Float()),
            sa.Column("opportunity_score", sa.Float()),
            sa.Column("outreach_status", sa.String(length=30), server_default=sa.text("'identified'")),
            sa.Column("first_contact_date", sa.DateTime(timezone=True)),
            sa.Column("last_contact_date", sa.DateTime(timezone=True)),
            sa.Column("response_date", sa.DateTime(timezone=True)),
            sa.Column("campaign_id", sa.Integer(), sa.ForeignKey("outreach_campaigns.id")),
            sa.Column("outreach_method", sa.String(length=50)),
            sa.Column("content_type", sa.String(length=50)),
            sa.Column("link_type_target", sa.String(length=50)),
            sa.Column("pitch_angle", sa.Text()),
            sa.Column("notes", sa.Text()),
            sa.Column("tags", psql.JSONB()),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )
        op.create_index("idx_link_prospects_project_status", "link_prospects", ["project_id", "outreach_status"]) 
        op.create_index("idx_link_prospects_domain", "link_prospects", ["domain"]) 
        op.create_index("idx_link_prospects_opportunity", "link_prospects", ["opportunity_score"]) 

    # outreach_attempts
    if "outreach_attempts" not in inspector.get_table_names():
        op.create_table(
            "outreach_attempts",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("prospect_id", sa.Integer(), sa.ForeignKey("link_prospects.id"), nullable=False),
            sa.Column("attempt_type", sa.String(length=30), nullable=False),
            sa.Column("method", sa.String(length=30)),
            sa.Column("subject_line", sa.String(length=500)),
            sa.Column("message_content", sa.Text()),
            sa.Column("sent_date", sa.DateTime(timezone=True)),
            sa.Column("response_received", sa.Boolean(), server_default=sa.text("false")),
            sa.Column("response_date", sa.DateTime(timezone=True)),
            sa.Column("response_content", sa.Text()),
            sa.Column("response_sentiment", sa.String(length=20)),
            sa.Column("outcome", sa.String(length=30)),
            sa.Column("link_acquired", sa.Boolean(), server_default=sa.text("false")),
            sa.Column("link_url", sa.String(length=2000)),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )
        op.create_index("idx_outreach_attempts_prospect_date", "outreach_attempts", ["prospect_id", "sent_date"]) 
        op.create_index("idx_outreach_attempts_outcome", "outreach_attempts", ["outcome"]) 

    # broken_links
    if "broken_links" not in inspector.get_table_names():
        op.create_table(
            "broken_links",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False),
            sa.Column("source_url", sa.String(length=2000), nullable=False),
            sa.Column("source_domain", sa.String(length=500), nullable=False),
            sa.Column("source_title", sa.Text()),
            sa.Column("broken_url", sa.String(length=2000), nullable=False),
            sa.Column("anchor_text", sa.Text()),
            sa.Column("link_context", sa.Text()),
            sa.Column("replacement_url", sa.String(length=2000)),
            sa.Column("relevance_score", sa.Float()),
            sa.Column("discovered_date", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_checked", sa.DateTime(timezone=True)),
            sa.Column("status", sa.String(length=20), server_default=sa.text("'active'")),
            sa.Column("contact_attempted", sa.Boolean(), server_default=sa.text("false")),
            sa.Column("contact_date", sa.DateTime(timezone=True)),
            sa.Column("response_received", sa.Boolean(), server_default=sa.text("false")),
            sa.Column("link_acquired", sa.Boolean(), server_default=sa.text("false")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )
        op.create_index("idx_broken_links_project_status", "broken_links", ["project_id", "status"]) 
        op.create_index("idx_broken_links_source_domain", "broken_links", ["source_domain"]) 
        op.create_index("idx_broken_links_discovered", "broken_links", ["discovered_date"]) 


def downgrade() -> None:
    op.drop_index("idx_broken_links_discovered", table_name="broken_links")
    op.drop_index("idx_broken_links_source_domain", table_name="broken_links")
    op.drop_index("idx_broken_links_project_status", table_name="broken_links")
    op.drop_table("broken_links")

    op.drop_index("idx_outreach_attempts_outcome", table_name="outreach_attempts")
    op.drop_index("idx_outreach_attempts_prospect_date", table_name="outreach_attempts")
    op.drop_table("outreach_attempts")

    op.drop_index("idx_link_prospects_opportunity", table_name="link_prospects")
    op.drop_index("idx_link_prospects_domain", table_name="link_prospects")
    op.drop_index("idx_link_prospects_project_status", table_name="link_prospects")
    op.drop_table("link_prospects")

    op.drop_index("idx_outreach_campaigns_type", table_name="outreach_campaigns")
    op.drop_index("idx_outreach_campaigns_project_status", table_name="outreach_campaigns")
    op.drop_table("outreach_campaigns")

    op.drop_index("idx_link_intersects_date", table_name="link_intersects")
    op.drop_index("idx_link_intersects_project_target", table_name="link_intersects")
    op.drop_table("link_intersects")

    op.drop_index("idx_backlinks_first_seen", table_name="backlinks")
    op.drop_index("idx_backlinks_status", table_name="backlinks")
    op.drop_index("idx_backlinks_target_url", table_name="backlinks")
    op.drop_index("idx_backlinks_source_domain", table_name="backlinks")
    op.drop_table("backlinks")

    op.drop_index("idx_backlink_profiles_dr", table_name="backlink_profiles")
    op.drop_index("idx_backlink_profiles_updated", table_name="backlink_profiles")
    op.drop_index("idx_backlink_profiles_project_url", table_name="backlink_profiles")
    op.drop_table("backlink_profiles")
