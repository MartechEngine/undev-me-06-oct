"""
Revision ID: f1e2d3c4b5a6
Revises: 425e0896d747
Create Date: 2025-09-10 02:15:00.000000

Purpose: Add missing columns to projects table to align with ORM model
 - status VARCHAR(20) NOT NULL (active | archived | deleted)
 - primary_domain VARCHAR NULL

The migration uses IF NOT EXISTS to be idempotent for environments that may already have these columns.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "f1e2d3c4b5a6"
down_revision: Union[str, None] = "425e0896d747"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add status column with a temporary default to backfill existing rows, then drop default
    op.execute("""
        ALTER TABLE projects
        ADD COLUMN IF NOT EXISTS status VARCHAR(20) DEFAULT 'active'
    """)
    # Ensure NOT NULL after backfill
    op.execute("""
        UPDATE projects SET status = 'active' WHERE status IS NULL
    """)
    op.execute("""
        ALTER TABLE projects
        ALTER COLUMN status SET NOT NULL
    """)
    # Remove default to keep behavior consistent with ORM default (application-level)
    op.execute("""
        ALTER TABLE projects
        ALTER COLUMN status DROP DEFAULT
    """)

    # Add primary_domain column if missing
    op.execute("""
        ALTER TABLE projects
        ADD COLUMN IF NOT EXISTS primary_domain VARCHAR NULL
    """)


def downgrade() -> None:
    # Drop columns if they exist (safe for partial environments)
    op.execute("""
        ALTER TABLE projects
        DROP COLUMN IF EXISTS primary_domain
    """)
    op.execute("""
        ALTER TABLE projects
        DROP COLUMN IF EXISTS status
    """)
