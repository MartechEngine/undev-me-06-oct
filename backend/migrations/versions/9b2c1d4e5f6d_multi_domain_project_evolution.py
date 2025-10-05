"""
Multi-domain project evolution: project_domains + project_events refresh

Revision ID: 9b2c1d4e5f6d
Revises: 7e5f6a9b0c1d
Create Date: 2025-09-24 03:59:00.000000

NOTE: Migration authored but execution deferred until TODO backlog clearance per project policy.
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "9b2c1d4e5f6d"
down_revision: Union[str, None] = "7e5f6a9b0c1d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


project_domain_type_old = sa.Enum(name="project_domain_type")
project_domain_type_new = sa.Enum("primary", "competitor", name="project_domain_type")


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    # 1. Ensure enum type exists (recreate if necessary)
    if not inspector.has_type("project_domain_type"):
        project_domain_type_new.create(bind, checkfirst=True)

    # 2. project_domains table adjustments
    if "project_domains" in inspector.get_table_names():
        # Add columns with temporary nullability / defaults for backfill
        op.add_column(
            "project_domains",
            sa.Column("type", project_domain_type_new, nullable=True),
        )
        op.add_column(
            "project_domains",
            sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
        )
        op.add_column(
            "project_domains",
            sa.Column("validation_state", sa.String(length=20), nullable=False, server_default="pending"),
        )
        op.add_column(
            "project_domains",
            sa.Column("integrations", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
        )
        op.add_column(
            "project_domains",
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )

        # Backfill new columns
        op.execute(
            """
            UPDATE project_domains
            SET type = CASE
                    WHEN is_primary THEN 'primary'::project_domain_type
                    ELSE 'competitor'::project_domain_type
                END,
                position = 0,
                validation_state = COALESCE(validation_state, 'pending'),
                integrations = COALESCE(integrations, '{}'::json),
                updated_at = COALESCE(updated_at, created_at)
            """
        )

        # Harden not-null constraint for type now that data is populated
        op.alter_column("project_domains", "type", existing_type=project_domain_type_new, nullable=False)

        # Ensure server defaults are consistent (clear temporary defaults if needed)
        op.alter_column("project_domains", "position", server_default=None)
        op.alter_column("project_domains", "validation_state", server_default=None)
        op.alter_column("project_domains", "integrations", server_default=None)
        op.alter_column("project_domains", "updated_at", server_default=sa.text("now()"))

    # 3. projects table -> primary_domain_id FK
    if "projects" in inspector.get_table_names():
        if "primary_domain_id" not in inspector.get_columns("projects"):
            op.add_column(
                "projects",
                sa.Column("primary_domain_id", sa.Integer(), nullable=True),
            )
            op.create_foreign_key(
                "fk_projects_primary_domain_id",
                "projects",
                "project_domains",
                ["primary_domain_id"],
                ["id"],
                ondelete="SET NULL",
            )
            op.create_index("ix_project_primary_domain_id", "projects", ["primary_domain_id"], unique=False)

        # Backfill primary_domain_id from project_domains.is_primary flag
        op.execute(
            """
            UPDATE projects p
            SET primary_domain_id = pd.id
            FROM project_domains pd
            WHERE pd.project_id = p.id AND pd.is_primary = TRUE
            """
        )

    # 4. domain_validation_results -> domain_id FK
    if "domain_validation_results" in inspector.get_table_names():
        if "domain_id" not in inspector.get_columns("domain_validation_results"):
            op.add_column(
                "domain_validation_results",
                sa.Column("domain_id", sa.Integer(), nullable=True),
            )
            op.create_index(
                "ix_domain_validation_domain",
                "domain_validation_results",
                ["domain_id"],
            )
            op.create_foreign_key(
                "fk_domain_validation_results_domain_id",
                "domain_validation_results",
                "project_domains",
                ["domain_id"],
                ["id"],
                ondelete="SET NULL",
            )
            op.execute(
                """
                UPDATE domain_validation_results dvr
                SET domain_id = pd.id
                FROM project_domains pd
                WHERE dvr.project_id = pd.project_id AND pd.is_primary = TRUE
                """
            )

    # 5. project_events table creation
    if "project_events" not in inspector.get_table_names():
        op.create_table(
            "project_events",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column(
                "project_id",
                sa.Integer(),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("event_type", sa.String(length=50), nullable=False),
            sa.Column("payload", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        )
        op.create_index("ix_project_events_project_type", "project_events", ["project_id", "event_type"], unique=False)
        op.create_index("ix_project_events_created", "project_events", ["created_at"], unique=False)


def downgrade() -> None:
    # Drop project_events table
    op.drop_index("ix_project_events_created", table_name="project_events")
    op.drop_index("ix_project_events_project_type", table_name="project_events")
    op.drop_table("project_events")

    # domain_validation_results
    op.drop_constraint("fk_domain_validation_results_domain_id", "domain_validation_results", type_="foreignkey")
    op.drop_index("ix_domain_validation_domain", table_name="domain_validation_results")
    op.drop_column("domain_validation_results", "domain_id")

    # projects
    op.drop_constraint("fk_projects_primary_domain_id", "projects", type_="foreignkey")
    op.drop_index("ix_project_primary_domain_id", table_name="projects")
    op.drop_column("projects", "primary_domain_id")

    # project_domains additions
    op.alter_column("project_domains", "updated_at", server_default=None)
    op.drop_column("project_domains", "updated_at")
    op.drop_column("project_domains", "integrations")
    op.drop_column("project_domains", "validation_state")
    op.drop_column("project_domains", "position")
    op.drop_column("project_domains", "type")

    # Drop enum if exists
    project_domain_type_old.drop(op.get_bind(), checkfirst=True)
