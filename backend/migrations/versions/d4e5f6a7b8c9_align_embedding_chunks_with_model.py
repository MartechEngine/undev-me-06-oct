"""
Align embedding_chunks schema with current model (UUID PK, vector(1536)) and fix pgvector indexes

Revision ID: d4e5f6a7b8c9
Revises: c1d2e3f4g5h6
Create Date: 2025-09-08 19:20:00.000000
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "d4e5f6a7b8c9"
down_revision = "c1d2e3f4g5h6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Ensure pgvector extension (no-op if already installed)
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    # Switch primary key to UUID using existing chunk_id if present
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_name='embedding_chunks' AND column_name='chunk_id'
            ) THEN
                -- Only proceed if current id is not uuid
                IF EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name='embedding_chunks' AND column_name='id' AND data_type <> 'uuid'
                ) THEN
                    -- Rename old integer id column
                    ALTER TABLE embedding_chunks RENAME COLUMN id TO id_old;
                    -- Add new uuid id column
                    ALTER TABLE embedding_chunks ADD COLUMN id uuid;
                    -- Populate from existing chunk_id
                    UPDATE embedding_chunks SET id = chunk_id;
                    -- Enforce not null
                    ALTER TABLE embedding_chunks ALTER COLUMN id SET NOT NULL;
                    -- Drop old PK if exists and create new PK on id
                    BEGIN
                        ALTER TABLE embedding_chunks DROP CONSTRAINT embedding_chunks_pkey;
                    EXCEPTION WHEN undefined_object THEN
                        -- ignore
                    END;
                    ALTER TABLE embedding_chunks ADD PRIMARY KEY (id);
                    -- Clean up old columns
                    ALTER TABLE embedding_chunks DROP COLUMN chunk_id;
                    ALTER TABLE embedding_chunks DROP COLUMN id_old;
                END IF;
            END IF;
        END
        $$;
        """
    )

    # Align embedding vector dimension to 1536 (used by current embedding model)
    op.execute(
        """
        DO $$
        BEGIN
            BEGIN
                ALTER TABLE embedding_chunks
                ALTER COLUMN embedding TYPE vector(1536);
            EXCEPTION WHEN others THEN
                RAISE NOTICE 'Could not alter embedding dimension; verify column and pgvector installation';
            END;
        END
        $$;
        """
    )

    # Fix dedup index to use checksum column (older migration incorrectly used content_hash)
    op.execute("DROP INDEX IF EXISTS idx_embedding_chunks_dedup")
    op.execute(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS idx_embedding_chunks_dedup
        ON embedding_chunks (project_id, source_id, checksum)
        WHERE checksum IS NOT NULL
        """
    )


def downgrade() -> None:
    # Best-effort downgrade: drop created index and attempt to revert embedding dimension
    op.execute("DROP INDEX IF EXISTS idx_embedding_chunks_dedup")
    op.execute(
        """
        DO $$
        BEGIN
            BEGIN
                ALTER TABLE embedding_chunks
                ALTER COLUMN embedding TYPE vector(768);
            EXCEPTION WHEN others THEN
                -- ignore: keep current dimension
            END;
        END
        $$;
        """
    )
