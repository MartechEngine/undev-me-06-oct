"""
Add Security & Compliance tables: security_events, login_attempts, account_lockouts, password_history, audit_trails, security_alerts, compliance_logs

Revision ID: 19e0f1a2b3c4
Revises: 18d9e0f1a2b3
Create Date: 2025-09-08 20:47:30.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql as psql

# revision identifiers, used by Alembic.
revision: str = "19e0f1a2b3c4"
down_revision: Union[str, None] = "18d9e0f1a2b3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # security_events
    op.create_table(
        "security_events",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("event_id", sa.String(), unique=True, nullable=False),
        sa.Column("event_type", sa.String(), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id")),
        sa.Column("session_id", sa.String()),
        sa.Column("ip_address", psql.INET),
        sa.Column("user_agent", sa.Text()),
        sa.Column("request_path", sa.String()),
        sa.Column("request_method", sa.String()),
        sa.Column("country_code", sa.String(length=2)),
        sa.Column("city", sa.String()),
        sa.Column("device_type", sa.String()),
        sa.Column("browser", sa.String()),
        sa.Column("os", sa.String()),
        sa.Column("risk_level", sa.String()),
        sa.Column("is_suspicious", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("threat_indicators", psql.ARRAY(sa.String()), server_default=sa.text("'{}'")),
        sa.Column("event_data", sa.JSON(), server_default=sa.text("'{}'")),
        sa.Column("error_message", sa.Text()),
        sa.Column("success", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("blocked", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("requires_action", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("idx_security_events_user_time", "security_events", ["user_id", "created_at"]) 
    op.create_index("idx_security_events_type_time", "security_events", ["event_type", "created_at"]) 
    op.create_index("idx_security_events_ip_time", "security_events", ["ip_address", "created_at"]) 
    op.create_index("idx_security_events_risk", "security_events", ["risk_level", "is_suspicious"]) 
    op.create_index("idx_security_events_blocked", "security_events", ["blocked", "requires_action"]) 

    # login_attempts
    op.create_table(
        "login_attempts",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id")),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column("ip_address", psql.INET, nullable=False),
        sa.Column("user_agent", sa.Text()),
        sa.Column("country_code", sa.String(length=2)),
        sa.Column("city", sa.String()),
        sa.Column("success", sa.Boolean(), nullable=False),
        sa.Column("failure_reason", sa.String()),
        sa.Column("is_brute_force", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("is_credential_stuffing", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("is_bot_detected", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("response_time_ms", sa.Integer()),
        sa.Column("rate_limited", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("captcha_required", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("captcha_solved", sa.Boolean()),
        sa.Column("session_id", sa.String()),
        sa.Column("session_duration_minutes", sa.Integer()),
        sa.Column("attempted_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("idx_login_attempts_email_time", "login_attempts", ["email", "attempted_at"]) 
    op.create_index("idx_login_attempts_ip_time", "login_attempts", ["ip_address", "attempted_at"]) 

    # account_lockouts
    op.create_table(
        "account_lockouts",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("lockout_id", sa.String(), unique=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("triggered_by_ip", psql.INET),
        sa.Column("reason", sa.String(), nullable=False),
        sa.Column("failed_attempts_count", sa.Integer(), server_default=sa.text("0")),
        sa.Column("lockout_duration_minutes", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("is_permanent", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("locked_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.Column("unlocked_at", sa.DateTime(timezone=True)),
        sa.Column("unlocked_by_id", sa.Integer(), sa.ForeignKey("users.id")),
        sa.Column("unlock_reason", sa.String()),
    )

    # password_history
    op.create_table(
        "password_history",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("password_hash", sa.String(), nullable=False),
        sa.Column("salt", sa.String()),
        sa.Column("hash_algorithm", sa.String(), server_default=sa.text("'bcrypt'")),
        sa.Column("changed_by_ip", psql.INET),
        sa.Column("change_reason", sa.String()),
        sa.Column("is_temporary", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("was_compromised", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("strength_score", sa.Integer()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
    )
    op.create_index("idx_password_history_user_time", "password_history", ["user_id", "created_at"]) 
    op.create_index("idx_password_history_hash", "password_history", ["password_hash"]) 

    # audit_trails
    op.create_table(
        "audit_trails",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("audit_id", sa.String(), unique=True, nullable=False),
        sa.Column("event_type", sa.String(), nullable=False),
        sa.Column("category", sa.String(), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id")),
        sa.Column("session_id", sa.String()),
        sa.Column("api_key_id", sa.String()),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id")),
        sa.Column("resource_type", sa.String()),
        sa.Column("resource_id", sa.String()),
        sa.Column("ip_address", psql.INET),
        sa.Column("user_agent", sa.Text()),
        sa.Column("request_path", sa.String()),
        sa.Column("request_method", sa.String()),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("before_state", sa.JSON()),
        sa.Column("after_state", sa.JSON()),
        sa.Column("event_data", sa.JSON(), server_default=sa.text("'{}'")),
        sa.Column("data_sensitivity", sa.String(), server_default=sa.text("'internal'")),
        sa.Column("business_impact", sa.String(), server_default=sa.text("'low'")),
        sa.Column("compliance_relevant", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("success", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("error_message", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("idx_audit_trails_user_time", "audit_trails", ["user_id", "created_at"]) 
    op.create_index("idx_audit_trails_project_time", "audit_trails", ["project_id", "created_at"]) 

    # security_alerts
    op.create_table(
        "security_alerts",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("alert_id", sa.String(), unique=True, nullable=False),
        sa.Column("alert_type", sa.String(), nullable=False),
        sa.Column("severity", sa.String(), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id")),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id")),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("source_ip", psql.INET),
        sa.Column("event_count", sa.Integer(), server_default=sa.text("1")),
        sa.Column("time_window_minutes", sa.Integer()),
        sa.Column("detection_rule", sa.String()),
        sa.Column("confidence_score", sa.Float()),
        sa.Column("false_positive_likelihood", sa.Float()),
        sa.Column("status", sa.String(), server_default=sa.text("'open'")),
        sa.Column("assigned_to_id", sa.Integer(), sa.ForeignKey("users.id")),
        sa.Column("resolution_notes", sa.Text()),
        sa.Column("auto_actions_taken", psql.ARRAY(sa.String()), server_default=sa.text("'{}'")),
        sa.Column("manual_actions_required", psql.ARRAY(sa.String()), server_default=sa.text("'{}'")),
        sa.Column("first_detected_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("last_updated_at", sa.DateTime(timezone=True)),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
    )

    # compliance_logs
    op.create_table(
        "compliance_logs",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("log_id", sa.String(), unique=True, nullable=False),
        sa.Column("regulation", sa.String(), nullable=False),
        sa.Column("requirement", sa.String(), nullable=False),
        sa.Column("event_type", sa.String(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("data_subject_id", sa.Integer(), sa.ForeignKey("users.id")),
        sa.Column("data_subject_email", sa.String()),
        sa.Column("processing_purpose", sa.String()),
        sa.Column("legal_basis", sa.String()),
        sa.Column("data_categories", psql.ARRAY(sa.String()), server_default=sa.text("'{}'")),
        sa.Column("retention_period_days", sa.Integer()),
        sa.Column("scheduled_deletion_date", sa.DateTime(timezone=True)),
        sa.Column("consent_given", sa.Boolean()),
        sa.Column("consent_withdrawn", sa.Boolean()),
        sa.Column("consent_method", sa.String()),
        sa.Column("transfer_country", sa.String()),
        sa.Column("transfer_safeguards", sa.String()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )


def downgrade() -> None:
    op.drop_table("compliance_logs")
    op.drop_table("security_alerts")
    op.drop_index("idx_audit_trails_project_time", table_name="audit_trails")
    op.drop_index("idx_audit_trails_user_time", table_name="audit_trails")
    op.drop_table("audit_trails")
    op.drop_index("idx_password_history_hash", table_name="password_history")
    op.drop_index("idx_password_history_user_time", table_name="password_history")
    op.drop_table("password_history")
    op.drop_table("account_lockouts")
    op.drop_index("idx_login_attempts_ip_time", table_name="login_attempts")
    op.drop_index("idx_login_attempts_email_time", table_name="login_attempts")
    op.drop_table("login_attempts")
    op.drop_index("idx_security_events_blocked", table_name="security_events")
    op.drop_index("idx_security_events_risk", table_name="security_events")
    op.drop_index("idx_security_events_ip_time", table_name="security_events")
    op.drop_index("idx_security_events_type_time", table_name="security_events")
    op.drop_index("idx_security_events_user_time", table_name="security_events")
    op.drop_table("security_events")
