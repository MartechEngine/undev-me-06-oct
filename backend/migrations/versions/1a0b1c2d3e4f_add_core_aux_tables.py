"""
Add Core Auxiliary tables: project_members, project_domains, project_competitors, organizations, credit_packs, payment_orders, email_verification_tokens, invitations, totp_secrets, backup_codes, activities

Revision ID: 1a0b1c2d3e4f
Revises: 19e0f1a2b3c4
Create Date: 2025-09-08 20:50:20.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "1a0b1c2d3e4f"
down_revision: Union[str, None] = "19e0f1a2b3c4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    # project_members association table
    if "project_members" not in inspector.get_table_names():
        op.create_table(
            "project_members",
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True, nullable=False),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, nullable=False),
        )

    # project_domains
    if "project_domains" not in inspector.get_table_names():
        op.create_table(
            "project_domains",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("domain", sa.String(length=255), nullable=False),
            sa.Column("is_primary", sa.Boolean(), server_default=sa.text("false"), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )
        op.create_unique_constraint("uq_project_domains_project_domain", "project_domains", ["project_id", "domain"]) 

    # project_competitors
    if "project_competitors" not in inspector.get_table_names():
        op.create_table(
            "project_competitors",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("domain", sa.String(length=255), nullable=False, index=True),
            sa.Column("company_name", sa.String(length=200)),
            sa.Column("source", sa.String(length=20), server_default=sa.text("'manual'")),
            sa.Column("status", sa.String(length=20), server_default=sa.text("'active'")),
            sa.Column("ai_score", sa.Float()),
            sa.Column("ai_rationale", sa.Text()),
            sa.Column("threat_level", sa.String(length=20)),
            sa.Column("analysis_status", sa.String(length=20)),
            sa.Column("market_share_estimate", sa.Float()),
            sa.Column("revenue_estimate", sa.String(length=50)),
            sa.Column("employee_count_range", sa.String(length=50)),
            sa.Column("funding_raised", sa.String(length=50)),
            sa.Column("founded_year", sa.Integer()),
            sa.Column("headquarters_location", sa.String(length=100)),
            sa.Column("website_traffic_estimate", sa.Integer()),
            sa.Column("domain_authority", sa.Integer()),
            sa.Column("social_media_followers", sa.JSON()),
            sa.Column("content_frequency", sa.String(length=20)),
            sa.Column("seo_strength_score", sa.Float()),
            sa.Column("ai_readiness_level", sa.String(length=20)),
            sa.Column("ai_tools_detected", sa.JSON()),
            sa.Column("automation_score", sa.Float()),
            sa.Column("digital_maturity_score", sa.Float()),
            sa.Column("strengths", sa.JSON()),
            sa.Column("weaknesses", sa.JSON()),
            sa.Column("key_products", sa.JSON()),
            sa.Column("pricing_strategy", sa.Text()),
            sa.Column("target_customers", sa.JSON()),
            sa.Column("map_position_x", sa.Float()),
            sa.Column("map_position_y", sa.Float()),
            sa.Column("map_cluster_id", sa.String(length=50)),
            sa.Column("last_analyzed", sa.DateTime(timezone=True)),
            sa.Column("analysis_confidence", sa.Float()),
            sa.Column("data_freshness_days", sa.Integer()),
            sa.Column("analysis_duration_seconds", sa.Integer()),
            sa.Column("error_message", sa.Text()),
            sa.Column("is_monitored", sa.Boolean(), server_default=sa.text("false")),
            sa.Column("monitoring_frequency", sa.String(length=20)),
            sa.Column("alert_threshold", sa.Float()),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )
        op.create_unique_constraint("uq_project_competitors_project_domain", "project_competitors", ["project_id", "domain"]) 

    # organizations
    if "organizations" not in inspector.get_table_names():
        op.create_table(
            "organizations",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("name", sa.String(length=255), unique=True, nullable=False, index=True),
            sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )

    # credit_packs
    if "credit_packs" not in inspector.get_table_names():
        op.create_table(
            "credit_packs",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("sku", sa.String(length=50), unique=True, nullable=False, index=True),
            sa.Column("name", sa.String(length=100), nullable=False),
            sa.Column("credits_awarded", sa.Integer(), nullable=False),
            sa.Column("currency", sa.String(length=3), nullable=False),
            sa.Column("price_subunits", sa.Integer(), nullable=False),
            sa.Column("bonus_percentage", sa.Numeric(5, 2), server_default=sa.text("0"), nullable=False),
            sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )

    # payment_orders
    if "payment_orders" not in inspector.get_table_names():
        op.create_table(
            "payment_orders",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False, index=True),
            sa.Column("gateway", sa.String(length=20), server_default=sa.text("'razorpay'"), nullable=False, index=True),
            sa.Column("gateway_order_id", sa.String(length=255), index=True),
            sa.Column("gateway_payment_id", sa.String(length=255)),
            sa.Column("gateway_payment_url", sa.String(length=500)),
            sa.Column("credit_pack_id", sa.Integer(), sa.ForeignKey("credit_packs.id"), nullable=False, index=True),
            sa.Column("currency", sa.String(length=3), server_default=sa.text("'USD'"), nullable=False),
            sa.Column("amount_subunits", sa.Integer(), nullable=False),
            sa.Column("credits_to_award", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(length=20), server_default=sa.text("'created'"), nullable=False),
            sa.Column("receipt", sa.String(length=255)),
            sa.Column("idempotency_key", sa.String(length=64), unique=True),
            sa.Column("webhook_processed_at", sa.DateTime(timezone=True)),
            sa.Column("fulfilled_at", sa.DateTime(timezone=True)),
            sa.Column("metadata", sa.JSON(), server_default=sa.text("'{}'"), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True), onupdate=sa.text("now()")),
        )

    # email_verification_tokens
    if "email_verification_tokens" not in inspector.get_table_names():
        op.create_table(
            "email_verification_tokens",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False, index=True),
            sa.Column("token", sa.String(), unique=True, nullable=False, index=True),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("used", sa.Boolean(), server_default=sa.text("false"), nullable=False),
            sa.Column("used_at", sa.DateTime(timezone=True)),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )

    # invitations
    if "invitations" not in inspector.get_table_names():
        op.create_table(
            "invitations",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("email", sa.String(), nullable=False, index=True),
            sa.Column("token", sa.String(), unique=True, nullable=False, index=True),
            sa.Column("status", sa.String(), server_default=sa.text("'pending'"), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("inviter_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id")),
        )

    # TOTP
    if "totp_secrets" not in inspector.get_table_names():
        op.create_table(
            "totp_secrets",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False, index=True),
            sa.Column("secret", sa.String(length=32), nullable=False),
            sa.Column("is_verified", sa.Boolean(), server_default=sa.text("false"), nullable=False),
            sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
            sa.Column("verified_at", sa.DateTime()),
        )
    if "backup_codes" not in inspector.get_table_names():
        op.create_table(
            "backup_codes",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False, index=True),
            sa.Column("code_hash", sa.String(length=64), nullable=False),
            sa.Column("is_used", sa.Boolean(), server_default=sa.text("false"), nullable=False),
            sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
            sa.Column("used_at", sa.DateTime()),
        )

    # activities
    if "activities" not in inspector.get_table_names():
        op.create_table(
            "activities",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("event_type", sa.String(), nullable=False, index=True),
            sa.Column("message", sa.String(), nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False, index=True),
            sa.Column("event_metadata", sa.JSON(), server_default=sa.text("'{}'")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )


def downgrade() -> None:
    op.drop_table("activities")
    op.drop_table("backup_codes")
    op.drop_table("totp_secrets")
    op.drop_table("invitations")
    op.drop_table("email_verification_tokens")
    op.drop_table("payment_orders")
    op.drop_table("credit_packs")
    op.drop_table("organizations")
    op.drop_table("project_competitors")
    op.drop_table("project_domains")
    op.drop_table("project_members")
