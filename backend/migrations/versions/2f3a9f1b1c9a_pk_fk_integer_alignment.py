"""
Revision ID: 2f3a9f1b1c9a
Revises: 1cb3131ee4cb
Create Date: 2025-08-23 07:20:00.000000

Purpose: Align primary/foreign key types to INTEGER for tables introduced in Phase 1.0
          to match model changes and ensure cross-DB compatibility (e.g., SQLite autoincrement).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "2f3a9f1b1c9a"
down_revision: Union[str, None] = "1cb3131ee4cb"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Drop FKs that reference columns we are changing types for
    op.drop_constraint("page_assets_page_id_fkey", "page_assets", type_="foreignkey")
    op.drop_constraint("page_assets_project_id_fkey", "page_assets", type_="foreignkey")
    op.drop_constraint("scan_results_page_id_fkey", "scan_results", type_="foreignkey")
    op.drop_constraint("scan_results_project_id_fkey", "scan_results", type_="foreignkey")
    op.drop_constraint("crawled_pages_project_id_fkey", "crawled_pages", type_="foreignkey")
    op.drop_constraint("external_api_payloads_owner_project_id_fkey", "external_api_payloads", type_="foreignkey")

    # Change types using explicit USING casts
    # crawled_pages
    op.execute("ALTER TABLE crawled_pages ALTER COLUMN id TYPE INTEGER USING id::integer")
    op.execute("ALTER TABLE crawled_pages ALTER COLUMN project_id TYPE INTEGER USING project_id::integer")

    # page_assets
    op.execute("ALTER TABLE page_assets ALTER COLUMN id TYPE INTEGER USING id::integer")
    op.execute("ALTER TABLE page_assets ALTER COLUMN project_id TYPE INTEGER USING project_id::integer")
    op.execute("ALTER TABLE page_assets ALTER COLUMN page_id TYPE INTEGER USING page_id::integer")

    # scan_results
    op.execute("ALTER TABLE scan_results ALTER COLUMN id TYPE INTEGER USING id::integer")
    op.execute("ALTER TABLE scan_results ALTER COLUMN project_id TYPE INTEGER USING project_id::integer")
    op.execute("ALTER TABLE scan_results ALTER COLUMN page_id TYPE INTEGER USING page_id::integer")

    # external_api_payloads
    op.execute("ALTER TABLE external_api_payloads ALTER COLUMN id TYPE INTEGER USING id::integer")
    op.execute("ALTER TABLE external_api_payloads ALTER COLUMN owner_project_id TYPE INTEGER USING owner_project_id::integer")

    # Recreate FKs with ON DELETE behavior as before
    op.create_foreign_key(
        "fk_crawled_pages_project_id_projects_id", "crawled_pages", "projects", ["project_id"], ["id"], ondelete="CASCADE"
    )
    op.create_foreign_key(
        "fk_page_assets_project_id_projects_id", "page_assets", "projects", ["project_id"], ["id"], ondelete="CASCADE"
    )
    op.create_foreign_key(
        "fk_page_assets_page_id_crawled_pages_id", "page_assets", "crawled_pages", ["page_id"], ["id"], ondelete="CASCADE"
    )
    op.create_foreign_key(
        "fk_scan_results_project_id_projects_id", "scan_results", "projects", ["project_id"], ["id"], ondelete="CASCADE"
    )
    op.create_foreign_key(
        "fk_scan_results_page_id_crawled_pages_id", "scan_results", "crawled_pages", ["page_id"], ["id"]
    )
    op.create_foreign_key(
        "fk_external_api_payloads_owner_project_id_projects_id", "external_api_payloads", "projects", ["owner_project_id"], ["id"]
    )


def downgrade() -> None:
    # Drop new FKs
    op.drop_constraint("fk_external_api_payloads_owner_project_id_projects_id", "external_api_payloads", type_="foreignkey")
    op.drop_constraint("fk_scan_results_page_id_crawled_pages_id", "scan_results", type_="foreignkey")
    op.drop_constraint("fk_scan_results_project_id_projects_id", "scan_results", type_="foreignkey")
    op.drop_constraint("fk_page_assets_page_id_crawled_pages_id", "page_assets", type_="foreignkey")
    op.drop_constraint("fk_page_assets_project_id_projects_id", "page_assets", type_="foreignkey")
    op.drop_constraint("fk_crawled_pages_project_id_projects_id", "crawled_pages", type_="foreignkey")

    # Revert types back to BIGINT
    op.execute("ALTER TABLE scan_results ALTER COLUMN page_id TYPE BIGINT USING page_id::bigint")
    op.execute("ALTER TABLE scan_results ALTER COLUMN project_id TYPE BIGINT USING project_id::bigint")
    op.execute("ALTER TABLE scan_results ALTER COLUMN id TYPE BIGINT USING id::bigint")

    op.execute("ALTER TABLE page_assets ALTER COLUMN page_id TYPE BIGINT USING page_id::bigint")
    op.execute("ALTER TABLE page_assets ALTER COLUMN project_id TYPE BIGINT USING project_id::bigint")
    op.execute("ALTER TABLE page_assets ALTER COLUMN id TYPE BIGINT USING id::bigint")

    op.execute("ALTER TABLE crawled_pages ALTER COLUMN project_id TYPE BIGINT USING project_id::bigint")
    op.execute("ALTER TABLE crawled_pages ALTER COLUMN id TYPE BIGINT USING id::bigint")

    op.execute("ALTER TABLE external_api_payloads ALTER COLUMN owner_project_id TYPE BIGINT USING owner_project_id::bigint")
    op.execute("ALTER TABLE external_api_payloads ALTER COLUMN id TYPE BIGINT USING id::bigint")

    # Recreate original FKs
    op.create_foreign_key(
        "crawled_pages_project_id_fkey", "crawled_pages", "projects", ["project_id"], ["id"], ondelete="CASCADE"
    )
    op.create_foreign_key(
        "page_assets_project_id_fkey", "page_assets", "projects", ["project_id"], ["id"], ondelete="CASCADE"
    )
    op.create_foreign_key(
        "page_assets_page_id_fkey", "page_assets", "crawled_pages", ["page_id"], ["id"], ondelete="CASCADE"
    )
    op.create_foreign_key(
        "scan_results_project_id_fkey", "scan_results", "projects", ["project_id"], ["id"], ondelete="CASCADE"
    )
    op.create_foreign_key(
        "scan_results_page_id_fkey", "scan_results", "crawled_pages", ["page_id"], ["id"]
    )
    op.create_foreign_key(
        "external_api_payloads_owner_project_id_fkey", "external_api_payloads", "projects", ["owner_project_id"], ["id"]
    )
