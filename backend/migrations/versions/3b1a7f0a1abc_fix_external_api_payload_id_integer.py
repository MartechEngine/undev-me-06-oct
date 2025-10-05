"""
Revision ID: 3b1a7f0a1abc
Revises: 2f3a9f1b1c9a
Create Date: 2025-08-23 07:52:00.000000

Purpose: In Postgres, align external_api_payloads.id to INTEGER since prior migration
         was already applied and won't re-run. This ensures consistency with models
         and SQLite behavior.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "3b1a7f0a1abc"
down_revision: Union[str, None] = "2f3a9f1b1c9a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Change external_api_payloads.id from BIGINT to INTEGER
    # Keep existing default nextval sequence and PK constraint intact.
    op.execute("ALTER TABLE external_api_payloads ALTER COLUMN id TYPE INTEGER USING id::integer")


def downgrade() -> None:
    # Revert type change
    op.execute("ALTER TABLE external_api_payloads ALTER COLUMN id TYPE BIGINT USING id::bigint")
