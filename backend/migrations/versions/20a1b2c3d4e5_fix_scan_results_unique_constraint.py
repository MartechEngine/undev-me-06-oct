"""fix scan results unique constraint for null page_id

Revision ID: 20a1b2c3d4e5
Revises: 19e0f1a2b3c4
Create Date: 2025-10-04 23:30:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '20a1b2c3d4e5'
down_revision = ('9b2c1d4e5f6d', 'f9a0b1c2d3e4')
branch_labels = None
depends_on = None


def upgrade():
    """
    Fix the unique constraint issue for scan_results where page_id is NULL.
    
    The existing constraint UNIQUE(scan_id, page_id) doesn't work for aggregate scans
    because NULL values are not considered equal in SQL, allowing unlimited duplicates.
    
    Solution: Add a partial unique index that enforces uniqueness for aggregate scans.
    """
    
    # Step 1: Clean up duplicate rows (keep only the ones with data, or the latest one)
    op.execute("""
        DELETE FROM scan_results
        WHERE id IN (
            SELECT sr.id
            FROM scan_results sr
            INNER JOIN (
                SELECT 
                    scan_id,
                    MAX(CASE 
                        WHEN (scores_json::text != '{}'::text AND metrics_json::text != '{}'::text) 
                        THEN id 
                        ELSE NULL 
                    END) as id_with_data,
                    MAX(id) as latest_id
                FROM scan_results
                WHERE page_id IS NULL
                GROUP BY scan_id
                HAVING COUNT(*) > 1
            ) dups ON sr.scan_id = dups.scan_id
            WHERE sr.page_id IS NULL
            AND sr.id != COALESCE(dups.id_with_data, dups.latest_id)
        )
    """)
    
    # Step 2: Add a partial unique index for aggregate scans (where page_id IS NULL)
    # This enforces that each scan_id can only have ONE row where page_id IS NULL
    op.create_index(
        'uq_scan_results_aggregate_scan',
        'scan_results',
        ['scan_id'],
        unique=True,
        postgresql_where=sa.text('page_id IS NULL')
    )


def downgrade():
    """Remove the partial unique index."""
    op.drop_index('uq_scan_results_aggregate_scan', table_name='scan_results')
