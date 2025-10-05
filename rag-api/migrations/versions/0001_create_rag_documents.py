"""
Create rag_documents table with pgvector and indexes

Revision ID: 0001
Revises: 
Create Date: 2025-09-22
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Ensure pgvector extension is available
    op.execute("CREATE EXTENSION IF NOT EXISTS vector;")

    # Create table
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS rag_documents (
            id TEXT PRIMARY KEY,
            project_id INTEGER NOT NULL,
            source_id TEXT NOT NULL,
            source_type VARCHAR(50) NOT NULL DEFAULT 'library',
            title TEXT,
            content TEXT NOT NULL,
            metadata JSONB,
            chunk_index INTEGER NOT NULL DEFAULT 0,
            token_count INTEGER,
            embedding VECTOR(768) NOT NULL,
            created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
            updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
        );
        """
    )

    # Btree index on (project_id, source_type)
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_rag_documents_project_source_type
        ON rag_documents (project_id, source_type);
        """
    )

    # IVFFLAT index on embedding using cosine distance
    # Requires 'SET ivfflat.probes' if needed at query time; lists=100 is a sensible default for dev
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_rag_documents_embedding_ivfflat
        ON rag_documents USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);
        """
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_rag_documents_embedding_ivfflat;")
    op.execute("DROP INDEX IF EXISTS ix_rag_documents_project_source_type;")
    op.execute("DROP TABLE IF EXISTS rag_documents;")
