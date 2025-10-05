"""add refresh_tokens and password_reset_tokens tables

Revision ID: 7c3d4e5f6a7b
Revises: m3rge_1c2d3e4f5a61_f1e2d3c4b5a6_merge_heads
Create Date: 2025-09-13 11:12:00.000000
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '7c3d4e5f6a7b'
down_revision = 'm3rge_1c2d3e4f5a61_f1e2d3c4b5a6'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # refresh_tokens
    op.create_table(
        'refresh_tokens',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('token_hash', sa.String(), nullable=False, unique=True, index=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('revoked', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('rotated_from_id', sa.Integer(), sa.ForeignKey('refresh_tokens.id'), nullable=True),
        sa.Column('created_ip', sa.String(), nullable=True),
        sa.Column('user_agent', sa.String(), nullable=True),
    )
    op.create_index('ix_refresh_tokens_user_valid', 'refresh_tokens', ['user_id', 'revoked', 'expires_at'])

    # password_reset_tokens
    op.create_table(
        'password_reset_tokens',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('token_hash', sa.String(), nullable=False, unique=True, index=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('used', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('used_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('created_ip', sa.String(), nullable=True),
        sa.Column('user_agent', sa.String(), nullable=True),
    )
    op.create_index('ix_password_reset_user_valid', 'password_reset_tokens', ['user_id', 'used', 'expires_at'])


def downgrade() -> None:
    op.drop_index('ix_password_reset_user_valid', table_name='password_reset_tokens')
    op.drop_table('password_reset_tokens')
    op.drop_index('ix_refresh_tokens_user_valid', table_name='refresh_tokens')
    op.drop_table('refresh_tokens')
