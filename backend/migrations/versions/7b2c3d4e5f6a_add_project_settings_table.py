"""add project_settings table

Revision ID: 7b2c3d4e5f6a
Revises: m3rge_1c2d3e4f5a61_f1e2d3c4b5a6_merge_heads
Create Date: 2025-09-13 11:05:00.000000
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '7b2c3d4e5f6a'
down_revision = 'm3rge_1c2d3e4f5a61_f1e2d3c4b5a6'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'project_settings',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('project_id', sa.Integer(), sa.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False),
        sa.Column('settings', sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_unique_constraint('uq_project_settings_project', 'project_settings', ['project_id'])
    op.create_index('ix_project_settings_project', 'project_settings', ['project_id'])


def downgrade() -> None:
    op.drop_index('ix_project_settings_project', table_name='project_settings')
    op.drop_constraint('uq_project_settings_project', 'project_settings', type_='unique')
    op.drop_table('project_settings')
