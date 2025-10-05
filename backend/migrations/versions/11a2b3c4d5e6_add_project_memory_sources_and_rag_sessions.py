"""
Add Project Memory sources and RAG sessions

Revision ID: 11a2b3c4d5e6
Revises: 0a1b2c3d4e7
Create Date: 2025-09-08 20:13:10.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql as psql

# revision identifiers, used by Alembic.
revision: str = "11a2b3c4d5e6"
down_revision: Union[str, None] = "0a1b2c3d4e7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    dialect = bind.engine.dialect

    # project_memory_sources
    if not dialect.has_table(bind, "project_memory_sources"):
        op.create_table(
            "project_memory_sources",
            sa.Column("id", psql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False, index=True),
            sa.Column("source_id", sa.String(length=255), nullable=False),
            sa.Column("source_type", sa.String(length=50), nullable=False),
            sa.Column("status", sa.String(length=20), server_default=sa.text("'pending'")),
            sa.Column("chunk_count", sa.Integer(), server_default=sa.text("0")),
            sa.Column("total_tokens", sa.Integer(), server_default=sa.text("0")),
            sa.Column("title", sa.String(length=500)),
            sa.Column("url", sa.String(length=2000)),
            sa.Column("content_hash", sa.String(length=64)),
            sa.Column("last_ingested_at", sa.DateTime(timezone=True)),
            sa.Column("error_message", sa.Text()),
            sa.Column("processing_duration_ms", sa.Integer()),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )
        op.create_index("idx_memory_sources_project_type", "project_memory_sources", ["project_id", "source_type"]) 
        op.create_index("idx_memory_sources_status", "project_memory_sources", ["status"]) 

    # rag_sessions
    if not dialect.has_table(bind, "rag_sessions"):
        op.create_table(
            "rag_sessions",
            sa.Column("id", psql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False, index=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False, index=True),
            sa.Column("session_type", sa.String(length=50), nullable=False),
            sa.Column("prompt_template", sa.String(length=100)),
            sa.Column("model_name", sa.String(length=100)),
            sa.Column("temperature", sa.Float()),
            sa.Column("max_tokens", sa.Integer()),
            sa.Column("query_text", sa.Text()),
            sa.Column("retrieved_chunks", sa.JSON()),
            sa.Column("rerank_enabled", sa.Boolean(), server_default=sa.text("false")),
            sa.Column("input_tokens", sa.Integer(), server_default=sa.text("0")),
            sa.Column("output_tokens", sa.Integer(), server_default=sa.text("0")),
            sa.Column("embedding_calls", sa.Integer(), server_default=sa.text("0")),
            sa.Column("total_cost_credits", sa.Integer(), server_default=sa.text("0")),
            sa.Column("generated_content", sa.Text()),
            sa.Column("citations", sa.JSON()),
            sa.Column("fact_check_status", sa.String(length=20)),
            sa.Column("status", sa.String(length=20), server_default=sa.text("'pending'")),
            sa.Column("error_message", sa.Text()),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("completed_at", sa.DateTime(timezone=True)),
        )
        op.create_index("idx_rag_sessions_project_user", "rag_sessions", ["project_id", "user_id"]) 
        op.create_index("idx_rag_sessions_created", "rag_sessions", ["created_at"]) 
        op.create_index("idx_rag_sessions_type", "rag_sessions", ["session_type"]) 


def downgrade() -> None:
    op.drop_index("idx_rag_sessions_type", table_name="rag_sessions")
    op.drop_index("idx_rag_sessions_created", table_name="rag_sessions")
    op.drop_index("idx_rag_sessions_project_user", table_name="rag_sessions")
    op.drop_table("rag_sessions")

    op.drop_index("idx_memory_sources_status", table_name="project_memory_sources")
    op.drop_index("idx_memory_sources_project_type", table_name="project_memory_sources")
    op.drop_table("project_memory_sources")
