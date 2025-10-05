"""
Add RBAC tables: roles, permissions, role_permissions, user_roles, audit_logs, system_settings, admin_actions

Revision ID: 1b2c3d4e5f60
Revises: 1a0b1c2d3e4f
Create Date: 2025-09-08 20:53:20.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "1b2c3d4e5f60"
down_revision: Union[str, None] = "1a0b1c2d3e4f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    # roles
    if "roles" not in inspector.get_table_names():
        op.create_table(
            "roles",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("name", sa.String(length=100), unique=True, nullable=False, index=True),
            sa.Column("display_name", sa.String(length=200), nullable=False),
            sa.Column("description", sa.Text()),
            sa.Column("role_type", sa.String(length=50), nullable=False, index=True),
            sa.Column("parent_role_id", sa.Integer(), sa.ForeignKey("roles.id")),
            sa.Column("level", sa.Integer(), server_default=sa.text("0")),
            sa.Column("is_system_role", sa.Boolean(), server_default=sa.text("false")),
            sa.Column("is_active", sa.Boolean(), server_default=sa.text("true")),
            sa.Column("color", sa.String(length=7)),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )

    # permissions
    if "permissions" not in inspector.get_table_names():
        op.create_table(
            "permissions",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("name", sa.String(length=100), unique=True, nullable=False, index=True),
            sa.Column("display_name", sa.String(length=200), nullable=False),
            sa.Column("description", sa.Text()),
            sa.Column("resource_type", sa.String(length=50), nullable=False, index=True),
            sa.Column("action_type", sa.String(length=50), nullable=False, index=True),
            sa.Column("scope", sa.String(length=50), nullable=False, index=True),
            sa.Column("conditions", sa.JSON()),
            sa.Column("is_system_permission", sa.Boolean(), server_default=sa.text("false")),
            sa.Column("is_active", sa.Boolean(), server_default=sa.text("true")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )

    # role_permissions
    if "role_permissions" not in inspector.get_table_names():
        op.create_table(
            "role_permissions",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("role_id", sa.Integer(), sa.ForeignKey("roles.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("permission_id", sa.Integer(), sa.ForeignKey("permissions.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("conditions", sa.JSON()),
            sa.Column("is_granted", sa.Boolean(), server_default=sa.text("true")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.UniqueConstraint('role_id', 'permission_id', name='unique_role_permission'),
        )

    # user_roles
    if "user_roles" not in inspector.get_table_names():
        op.create_table(
            "user_roles",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("role_id", sa.Integer(), sa.ForeignKey("roles.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id")),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id")),
            sa.Column("is_active", sa.Boolean(), server_default=sa.text("true")),
            sa.Column("valid_from", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("valid_until", sa.DateTime(timezone=True)),
            sa.Column("assigned_by", sa.Integer(), sa.ForeignKey("users.id")),
            sa.Column("assignment_reason", sa.Text()),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )

    # audit_logs
    if "audit_logs" not in inspector.get_table_names():
        op.create_table(
            "audit_logs",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), index=True),
            sa.Column("action", sa.String(length=100), nullable=False, index=True),
            sa.Column("resource_type", sa.String(length=50), nullable=False, index=True),
            sa.Column("resource_id", sa.String(length=100), index=True),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), index=True),
            sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id"), index=True),
            sa.Column("description", sa.Text()),
            sa.Column("old_values", sa.JSON()),
            sa.Column("new_values", sa.JSON()),
            sa.Column("metadata_json", sa.JSON()),
            sa.Column("ip_address", sa.String(length=45)),
            sa.Column("user_agent", sa.Text()),
            sa.Column("request_id", sa.String(length=100)),
            sa.Column("success", sa.Boolean(), server_default=sa.text("true")),
            sa.Column("error_message", sa.Text()),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), index=True),
        )

    # system_settings
    if "system_settings" not in inspector.get_table_names():
        op.create_table(
            "system_settings",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("key", sa.String(length=100), unique=True, nullable=False, index=True),
            sa.Column("value", sa.JSON(), nullable=False),
            sa.Column("category", sa.String(length=50), nullable=False, index=True),
            sa.Column("description", sa.Text()),
            sa.Column("data_type", sa.String(length=20), nullable=False),
            sa.Column("validation_rules", sa.JSON()),
            sa.Column("is_sensitive", sa.Boolean(), server_default=sa.text("false")),
            sa.Column("requires_restart", sa.Boolean(), server_default=sa.text("false")),
            sa.Column("min_role_level", sa.Integer(), server_default=sa.text("0")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_by", sa.Integer(), sa.ForeignKey("users.id")),
        )

    # admin_actions
    if "admin_actions" not in inspector.get_table_names():
        op.create_table(
            "admin_actions",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("admin_user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False, index=True),
            sa.Column("action_type", sa.String(length=50), nullable=False, index=True),
            sa.Column("target_user_id", sa.Integer(), sa.ForeignKey("users.id"), index=True),
            sa.Column("target_resource_type", sa.String(length=50)),
            sa.Column("target_resource_id", sa.String(length=100)),
            sa.Column("action_data", sa.JSON()),
            sa.Column("reason", sa.Text(), nullable=False),
            sa.Column("requires_approval", sa.Boolean(), server_default=sa.text("false")),
            sa.Column("approved_by", sa.Integer(), sa.ForeignKey("users.id")),
            sa.Column("approved_at", sa.DateTime(timezone=True)),
            sa.Column("approval_notes", sa.Text()),
            sa.Column("executed_at", sa.DateTime(timezone=True)),
            sa.Column("execution_result", sa.JSON()),
            sa.Column("success", sa.Boolean()),
            sa.Column("error_message", sa.Text()),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )


def downgrade() -> None:
    op.drop_table("admin_actions")
    op.drop_table("system_settings")
    op.drop_table("audit_logs")
    op.drop_table("user_roles")
    op.drop_table("role_permissions")
    op.drop_table("permissions")
    op.drop_table("roles")
