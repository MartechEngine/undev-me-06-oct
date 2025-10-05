"""Add pgvector extension and vector indexes for embedding_chunks

Revision ID: c1d2e3f4g5h6
Revises: 425e0896d747
Create Date: 2025-09-08 02:30:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'c1d2e3f4g5h6'
down_revision = '425e0896d747'
branch_labels = None
depends_on = None


def upgrade():
    # Enable pgvector extension
    op.execute('CREATE EXTENSION IF NOT EXISTS vector')
    
    # Create vector index for embedding_chunks.embedding using IVFFLAT
    # This assumes embedding_chunks table exists with embedding column
    op.execute('''
        CREATE INDEX IF NOT EXISTS idx_embedding_chunks_vector_ivfflat 
        ON embedding_chunks USING ivfflat (embedding vector_cosine_ops) 
        WITH (lists = 100)
    ''')
    
    # Alternative HNSW index (comment out IVFFLAT above if using this)
    # op.execute('''
    #     CREATE INDEX IF NOT EXISTS idx_embedding_chunks_vector_hnsw 
    #     ON embedding_chunks USING hnsw (embedding vector_cosine_ops) 
    #     WITH (m=16, ef_construction=200)
    # ''')
    
    # Add unique constraint for deduplication (use checksum column) guarded by column existence
    op.execute('''
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_name='embedding_chunks' AND column_name='checksum'
            ) THEN
                CREATE UNIQUE INDEX IF NOT EXISTS idx_embedding_chunks_dedup 
                ON embedding_chunks (project_id, source_id, checksum) 
                WHERE checksum IS NOT NULL;
            END IF;
        END
        $$;
    ''')


def downgrade():
    # Drop indexes
    op.execute('DROP INDEX IF EXISTS idx_embedding_chunks_vector_ivfflat')
    op.execute('DROP INDEX IF EXISTS idx_embedding_chunks_dedup')
    
    # Note: We don't drop the vector extension as other tables might use it
    # op.execute('DROP EXTENSION IF EXISTS vector')
