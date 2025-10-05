"""
Revision ID: m3rge_1c2d3e4f5a61_f1e2d3c4b5a6
Revises: 1c2d3e4f5a61, f1e2d3c4b5a6
Create Date: 2025-09-10 02:23:30.000000

Purpose: Merge multiple heads (1c2d3e4f5a61 and f1e2d3c4b5a6) into a single linear history.
This is a no-op schema merge.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "m3rge_1c2d3e4f5a61_f1e2d3c4b5a6"
down_revision: Union[str, tuple[str, ...], None] = ("1c2d3e4f5a61", "f1e2d3c4b5a6")
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # No schema changes; this revision only merges branches.
    pass


def downgrade() -> None:
    # This merge cannot be cleanly downgraded without manual branch separation.
    pass
