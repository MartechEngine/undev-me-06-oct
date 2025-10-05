"""merge new heads into single linear head

Revision ID: 7e5f6a9b0c1d
Revises: 7a1b2c3d4e5f, 7b2c3d4e5f6a, 7c3d4e5f6a7b, 7d4e5f6a8b9c, a7b8c9d0e1f2
Create Date: 2025-09-13 11:40:00.000000
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "7e5f6a9b0c1d"
down_revision: Union[str, tuple[str, ...], None] = (
    "7a1b2c3d4e5f",
    "7b2c3d4e5f6a",
    "7c3d4e5f6a7b",
    "7d4e5f6a8b9c",
    "a7b8c9d0e1f2",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # No schema changes; this revision merges multiple heads into one.
    pass


def downgrade() -> None:
    # This merge cannot be cleanly downgraded without manual branch separation.
    pass
