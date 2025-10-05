"""
Align embedding_chunks with model: add missing columns and ensure vector(1536)

Revision ID: f9a0b1c2d3e4
Revises: d4e5f6a7b8c9
Create Date: 2025-09-22 12:35:00.000000
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "f9a0b1c2d3e4"
down_revision = "d4e5f6a7b8c9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Ensure table exists and add missing columns
    op.execute(
        """
        DO $$
        BEGIN
            -- Add columns if they don't exist
            IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name='embedding_chunks') THEN
                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name='embedding_chunks' AND column_name='source_type'
                ) THEN
                    ALTER TABLE embedding_chunks ADD COLUMN source_type VARCHAR(50) NOT NULL DEFAULT 'library';
                END IF;

                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name='embedding_chunks' AND column_name='title'
                ) THEN
                    ALTER TABLE embedding_chunks ADD COLUMN title VARCHAR(500);
                END IF;

                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name='embedding_chunks' AND column_name='meta_json'
                ) THEN
                    ALTER TABLE embedding_chunks ADD COLUMN meta_json JSON;
                END IF;

                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name='embedding_chunks' AND column_name='chunk_index'
                ) THEN
                    ALTER TABLE embedding_chunks ADD COLUMN chunk_index INTEGER DEFAULT 0;
                END IF;

                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name='embedding_chunks' AND column_name='token_count'
                ) THEN
                    ALTER TABLE embedding_chunks ADD COLUMN token_count INTEGER;
                END IF;

                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name='embedding_chunks' AND column_name='updated_at'
                ) THEN
                    ALTER TABLE embedding_chunks ADD COLUMN updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP;
                END IF;

                -- Ensure embedding dimension is 1536
                BEGIN
                    ALTER TABLE embedding_chunks ALTER COLUMN embedding TYPE vector(1536);
                EXCEPTION WHEN others THEN
                    RAISE NOTICE 'Could not alter embedding dimension; verify pgvector installation and existing data.';
                END;
            END IF;
        END
        $$;
        """
    )

    # Create helpful indexes if they don't exist
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_embedding_chunks_project_source
        ON embedding_chunks (project_id, source_type);
        """
    )


def downgrade() -> None:
    # Best effort downgrade: drop added indexes and columns (non-destructive for existing data)
    op.execute("DROP INDEX IF EXISTS idx_embedding_chunks_project_source")
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='embedding_chunks' AND column_name='updated_at') THEN
                ALTER TABLE embedding_chunks DROP COLUMN updated_at;
            END IF;
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='embedding_chunks' AND column_name='token_count') THEN
                ALTER TABLE embedding_chunks DROP COLUMN token_count;
            END IF;
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='embedding_chunks' AND column_name='chunk_index') THEN
                ALTER TABLE embedding_chunks DROP COLUMN chunk_index;
            END IF;
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='embedding_chunks' AND column_name='meta_json') THEN
                ALTER TABLE embedding_chunks DROP COLUMN meta_json;
            END IF;
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='embedding_chunks' AND column_name='title') THEN
                ALTER TABLE embedding_chunks DROP COLUMN title;
            END IF;
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='embedding_chunks' AND column_name='source_type') THEN
                ALTER TABLE embedding_chunks DROP COLUMN source_type;
            END IF;
        END
        $$;
        """
    )
