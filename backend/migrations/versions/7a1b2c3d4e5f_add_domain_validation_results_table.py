"""add domain_validation_results table

Revision ID: 7a1b2c3d4e5f
Revises: m3rge_1c2d3e4f5a61_f1e2d3c4b5a6_merge_heads
Create Date: 2025-09-13 10:58:00.000000
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '7a1b2c3d4e5f'
down_revision = 'm3rge_1c2d3e4f5a61_f1e2d3c4b5a6'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'domain_validation_results',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('project_id', sa.Integer(), sa.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False),
        sa.Column('method', sa.String(length=20), nullable=False, server_default='auto'),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='queued'),
        sa.Column('checks', sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column('message', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_index('ix_domain_validation_project_status', 'domain_validation_results', ['project_id', 'status'])
    op.create_index('ix_domain_validation_project_created', 'domain_validation_results', ['project_id', 'created_at'])


def downgrade() -> None:
    op.drop_index('ix_domain_validation_project_created', table_name='domain_validation_results')
    op.drop_index('ix_domain_validation_project_status', table_name='domain_validation_results')
    op.drop_table('domain_validation_results')
