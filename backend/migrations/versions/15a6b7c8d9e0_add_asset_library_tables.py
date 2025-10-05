"""
Add Asset Library (DAM) tables: assets, asset_folders, asset_tags, asset_collections, asset_collection_items, asset_usage

Revision ID: 15a6b7c8d9e0
Revises: 14f6a7b8c9d0
Create Date: 2025-09-08 20:31:45.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql as psql

# revision identifiers, used by Alembic.
revision: str = "15a6b7c8d9e0"
down_revision: Union[str, None] = "14f6a7b8c9d0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Ensure pgcrypto exists for gen_random_uuid()
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")

    # asset_folders
    op.create_table(
        "asset_folders",
        sa.Column("id", psql.UUID(as_uuid=True), primary_key=True, nullable=False, server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False, index=True),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=True, index=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("color", sa.String(length=7)),
        sa.Column("parent_id", psql.UUID(as_uuid=True), sa.ForeignKey("asset_folders.id"), nullable=True, index=True),
        sa.Column("path", sa.String(length=2000), nullable=False, index=True),
        sa.Column("is_public", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("asset_count", sa.Integer(), server_default=sa.text("0")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    # assets
    op.create_table(
        "assets",
        sa.Column("id", psql.UUID(as_uuid=True), primary_key=True, nullable=False, server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False, index=True),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=True, index=True),
        sa.Column("filename", sa.String(length=500), nullable=False),
        sa.Column("original_filename", sa.String(length=500), nullable=False),
        sa.Column("file_path", sa.String(length=1000), nullable=False),
        sa.Column("file_size", sa.BigInteger(), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("file_hash", sa.String(length=64), nullable=False, index=True),
        sa.Column("asset_type", sa.String(length=20), nullable=False, index=True),
        sa.Column("status", sa.String(length=20), server_default=sa.text("'uploading'"), index=True),
        sa.Column("title", sa.String(length=500)),
        sa.Column("description", sa.Text()),
        sa.Column("alt_text", sa.Text()),
        sa.Column("metadata_json", sa.JSON()),
        sa.Column("folder_id", psql.UUID(as_uuid=True), sa.ForeignKey("asset_folders.id"), nullable=True, index=True),
        sa.Column("is_public", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("is_favorite", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("download_count", sa.Integer(), server_default=sa.text("0")),
        sa.Column("view_count", sa.Integer(), server_default=sa.text("0")),
        sa.Column("last_accessed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    # asset_tags
    op.create_table(
        "asset_tags",
        sa.Column("id", psql.UUID(as_uuid=True), primary_key=True, nullable=False, server_default=sa.text("gen_random_uuid()")),
        sa.Column("asset_id", psql.UUID(as_uuid=True), sa.ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("tag_name", sa.String(length=100), nullable=False, index=True),
        sa.Column("tag_type", sa.String(length=50), server_default=sa.text("'user'")),
        sa.Column("confidence", sa.Float()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    # asset_collections
    op.create_table(
        "asset_collections",
        sa.Column("id", psql.UUID(as_uuid=True), primary_key=True, nullable=False, server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False, index=True),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=True, index=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("cover_asset_id", psql.UUID(as_uuid=True), sa.ForeignKey("assets.id")),
        sa.Column("is_public", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("is_shared", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("asset_count", sa.Integer(), server_default=sa.text("0")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    # asset_collection_items
    op.create_table(
        "asset_collection_items",
        sa.Column("id", psql.UUID(as_uuid=True), primary_key=True, nullable=False, server_default=sa.text("gen_random_uuid()")),
        sa.Column("collection_id", psql.UUID(as_uuid=True), sa.ForeignKey("asset_collections.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("asset_id", psql.UUID(as_uuid=True), sa.ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("sort_order", sa.Integer(), server_default=sa.text("0")),
        sa.Column("added_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    # asset_usage
    op.create_table(
        "asset_usage",
        sa.Column("id", psql.UUID(as_uuid=True), primary_key=True, nullable=False, server_default=sa.text("gen_random_uuid()")),
        sa.Column("asset_id", psql.UUID(as_uuid=True), sa.ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("usage_type", sa.String(length=50), nullable=False),
        sa.Column("usage_context", sa.String(length=100)),
        sa.Column("reference_id", sa.String(length=100)),
        sa.Column("usage_data", sa.JSON()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )


def downgrade() -> None:
    op.drop_table("asset_usage")
    op.drop_table("asset_collection_items")
    op.drop_table("asset_collections")
    op.drop_table("asset_tags")
    op.drop_table("assets")
    op.drop_table("asset_folders")
