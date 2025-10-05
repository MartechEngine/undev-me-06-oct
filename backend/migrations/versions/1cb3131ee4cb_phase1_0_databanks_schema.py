"""
Revision ID: 1cb3131ee4cb
Revises: 6862b1433d22
Create Date: 2025-08-22 17:10:50.006870

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql as psql

# revision identifiers, used by Alembic.
revision: str = '1cb3131ee4cb'
down_revision: Union[str, None] = '6862b1433d22'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # external_api_jobs
    op.create_table(
        'external_api_jobs',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('key', sa.Text(), nullable=False),
        sa.Column('provider', sa.Text(), nullable=False),
        sa.Column('endpoint', sa.Text(), nullable=False),
        sa.Column('params_hash', sa.String(length=64), nullable=False),
        sa.Column('request_json', psql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('status', sa.Text(), nullable=False),
        sa.Column('owner_worker', sa.Text()),
        sa.Column('attempts', sa.SmallInteger(), nullable=False, server_default=sa.text('0')),
        sa.Column('last_error', sa.Text()),
        sa.Column('started_at', sa.DateTime(timezone=True)),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.CheckConstraint("status IN ('queued','running','succeeded','failed','canceled')", name='ck_external_api_jobs_status'),
    )
    # Unique active single-flight index and lookup index
    op.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS uq_external_api_jobs_key_active
        ON external_api_jobs(key)
        WHERE status IN ('queued','running')
    """)
    op.create_index('idx_external_api_jobs_lookup', 'external_api_jobs', ['provider', 'endpoint', 'params_hash'])

    # external_api_payloads
    op.create_table(
        'external_api_payloads',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('provider', sa.Text(), nullable=False),
        sa.Column('endpoint', sa.Text(), nullable=False),
        sa.Column('params_hash', sa.String(length=64), nullable=False),
        sa.Column('fetched_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('ttl_expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('license_enforced', sa.Boolean(), nullable=False, server_default=sa.text('TRUE')),
        sa.Column('gcs_uri', sa.Text(), nullable=False),
        sa.Column('checksum_sha256', sa.CHAR(length=64), nullable=False),
        sa.Column('owner_project_id', sa.BigInteger(), sa.ForeignKey('projects.id', ondelete=None), nullable=True),
        sa.Column('cost_units', sa.Integer(), server_default=sa.text('0')),
        sa.Column('cost_cents', sa.Integer(), server_default=sa.text('0')),
        sa.Column('derived_metrics', psql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb")),
    )
    op.create_unique_constraint('uq_external_api_payloads_key_time', 'external_api_payloads', ['provider', 'endpoint', 'params_hash', 'fetched_at'])
    op.create_index('idx_external_api_payloads_lookup', 'external_api_payloads', ['provider', 'endpoint', 'params_hash', 'fetched_at'])
    # Note: partial index with CURRENT_TIMESTAMP is invalid (non-IMMUTABLE). Use a normal btree index.
    op.create_index('idx_external_api_payloads_ttl', 'external_api_payloads', ['ttl_expires_at'])

    # crawled_pages
    op.create_table(
        'crawled_pages',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('project_id', sa.BigInteger(), sa.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False),
        sa.Column('url', sa.Text(), nullable=False),
        sa.Column('url_checksum', sa.CHAR(length=40), nullable=False),
        sa.Column('http_status', sa.Integer()),
        sa.Column('robots_allowed', sa.Boolean(), server_default=sa.text('TRUE')),
        sa.Column('last_crawled_at', sa.DateTime(timezone=True)),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
    )
    op.create_unique_constraint('uq_crawled_pages_project_url', 'crawled_pages', ['project_id', 'url_checksum'])
    op.create_index('idx_crawled_pages_recent', 'crawled_pages', ['project_id', 'last_crawled_at'])

    # page_assets
    op.create_table(
        'page_assets',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('project_id', sa.BigInteger(), sa.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False),
        sa.Column('page_id', sa.BigInteger(), sa.ForeignKey('crawled_pages.id', ondelete='CASCADE'), nullable=False),
        sa.Column('asset_type', sa.Text(), nullable=False),
        sa.Column('gcs_uri', sa.Text(), nullable=False),
        sa.Column('checksum_sha256', sa.CHAR(length=64), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
    )
    op.create_index('idx_page_assets_page', 'page_assets', ['page_id'])
    op.create_unique_constraint('uq_page_assets_checksum', 'page_assets', ['project_id', 'checksum_sha256'])

    # scan_results
    op.create_table(
        'scan_results',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('project_id', sa.BigInteger(), sa.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False),
        sa.Column('scan_id', sa.CHAR(length=36), nullable=False),
        sa.Column('page_id', sa.BigInteger(), sa.ForeignKey('crawled_pages.id'), nullable=True),
        sa.Column('status', sa.Text(), nullable=False),
        sa.Column('attempt', sa.SmallInteger(), nullable=False, server_default=sa.text('1')),
        sa.Column('dcs_score', sa.Numeric(4, 1)),
        sa.Column('scores_json', psql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column('metrics_json', psql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column('evidence_manifest_uri', sa.Text()),
        sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('completed_at', sa.DateTime(timezone=True)),
        sa.CheckConstraint("status IN ('queued','running','completed','failed','canceled')", name='ck_scan_results_status'),
    )
    op.create_unique_constraint('uq_scan_results_scan_page', 'scan_results', ['scan_id', 'page_id'])
    op.create_index('idx_scan_results_status', 'scan_results', ['project_id', 'status', 'started_at'])
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_scan_results_dcs
        ON scan_results(project_id, dcs_score DESC)
        WHERE status = 'completed'
    """)

    # embedding_chunks - uses pgvector; create via raw SQL to ensure correct type
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector') THEN
                CREATE TABLE IF NOT EXISTS embedding_chunks (
                    id BIGSERIAL PRIMARY KEY,
                    project_id BIGINT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    source_id TEXT NOT NULL,
                    chunk_id UUID NOT NULL DEFAULT gen_random_uuid(),
                    content TEXT NOT NULL,
                    content_tsv tsvector,
                    embedding vector(768),
                    checksum CHAR(64) NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX IF NOT EXISTS idx_embedding_chunks_project ON embedding_chunks(project_id);
                CREATE INDEX IF NOT EXISTS idx_embedding_chunks_source ON embedding_chunks(project_id, source_id);
                CREATE INDEX IF NOT EXISTS idx_embedding_chunks_tsv ON embedding_chunks USING GIN (content_tsv);
                BEGIN
                    CREATE INDEX IF NOT EXISTS idx_embedding_chunks_vec
                        ON embedding_chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists=100);
                EXCEPTION
                    WHEN undefined_object THEN
                        RAISE NOTICE 'ivfflat operator/class not available; skipping vector index';
                END;
                ALTER TABLE embedding_chunks
                    ADD CONSTRAINT uq_embedding_chunks_checksum
                    UNIQUE (project_id, source_id, checksum);
            ELSE
                RAISE NOTICE 'pgvector extension not available; skipping embedding_chunks table';
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    # Drop in reverse order respecting dependencies
    op.execute('DROP INDEX IF EXISTS idx_embedding_chunks_vec')
    op.execute('DROP INDEX IF EXISTS idx_embedding_chunks_tsv')
    op.execute('DROP INDEX IF EXISTS idx_embedding_chunks_source')
    op.execute('DROP INDEX IF EXISTS idx_embedding_chunks_project')
    op.execute('ALTER TABLE IF EXISTS embedding_chunks DROP CONSTRAINT IF EXISTS uq_embedding_chunks_checksum')
    op.execute('DROP TABLE IF EXISTS embedding_chunks')

    op.execute('DROP INDEX IF EXISTS idx_scan_results_dcs')
    op.drop_index('idx_scan_results_status', table_name='scan_results')
    op.drop_constraint('uq_scan_results_scan_page', 'scan_results', type_='unique')
    op.drop_table('scan_results')

    op.drop_constraint('uq_page_assets_checksum', 'page_assets', type_='unique')
    op.drop_index('idx_page_assets_page', table_name='page_assets')
    op.drop_table('page_assets')

    op.drop_index('idx_crawled_pages_recent', table_name='crawled_pages')
    op.drop_constraint('uq_crawled_pages_project_url', 'crawled_pages', type_='unique')
    op.drop_table('crawled_pages')

    op.drop_index('idx_external_api_payloads_ttl', table_name='external_api_payloads')
    op.drop_index('idx_external_api_payloads_lookup', table_name='external_api_payloads')
    op.drop_constraint('uq_external_api_payloads_key_time', 'external_api_payloads', type_='unique')
    op.drop_table('external_api_payloads')

    op.drop_index('idx_external_api_jobs_lookup', table_name='external_api_jobs')
    op.execute('DROP INDEX IF EXISTS uq_external_api_jobs_key_active')
    op.drop_table('external_api_jobs')
