"""add hot-path composite indexes

Revision ID: 7d4e5f6a8b9c
Revises: m3rge_1c2d3e4f5a61_f1e2d3c4b5a6_merge_heads
Create Date: 2025-09-13 11:20:00.000000
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '7d4e5f6a8b9c'
down_revision = 'm3rge_1c2d3e4f5a61_f1e2d3c4b5a6'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # external_api_payloads
    op.create_index('ix_eap_provider_endpoint_params', 'external_api_payloads', ['provider', 'endpoint', 'params_hash'])
    op.create_index('ix_eap_owner_provider', 'external_api_payloads', ['owner_project_id', 'provider'])

    # scan_results
    op.create_index('ix_scan_result_project_scan', 'scan_results', ['project_id', 'scan_id'])

    # scan_issues
    op.create_index('ix_scan_issue_scan_severity_pillar', 'scan_issues', ['scan_id', 'severity', 'pillar'])
    op.create_index('ix_scan_issue_project_scan', 'scan_issues', ['project_id', 'scan_id'])

    # projects
    op.create_index('ix_project_owner_status', 'projects', ['owner_id', 'status'])
    op.create_index('ix_project_owner_domain', 'projects', ['owner_id', 'primary_domain'])


def downgrade() -> None:
    op.drop_index('ix_project_owner_domain', table_name='projects')
    op.drop_index('ix_project_owner_status', table_name='projects')
    op.drop_index('ix_scan_issue_project_scan', table_name='scan_issues')
    op.drop_index('ix_scan_issue_scan_severity_pillar', table_name='scan_issues')
    op.drop_index('ix_scan_result_project_scan', table_name='scan_results')
    op.drop_index('ix_eap_owner_provider', table_name='external_api_payloads')
    op.drop_index('ix_eap_provider_endpoint_params', table_name='external_api_payloads')
