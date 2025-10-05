"""
Asset Library (DAM) Models

Database models for the Digital Asset Management system that handles
images, videos, documents, and other media assets with metadata,
tagging, and organization features.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Boolean, BigInteger, Float
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from enum import Enum

from app.db.base import Base


class AssetType(str, Enum):
    """Asset type enumeration."""
    IMAGE = "image"
    VIDEO = "video"
    DOCUMENT = "document"
    AUDIO = "audio"
    ARCHIVE = "archive"
    OTHER = "other"


class AssetStatus(str, Enum):
    """Asset processing status."""
    UPLOADING = "uploading"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"
    ARCHIVED = "archived"


class Asset(Base):
    """
    Core asset model representing any uploaded file or media.
    """
    __tablename__ = "assets"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    
    # File information
    filename = Column(String(500), nullable=False)
    original_filename = Column(String(500), nullable=False)
    file_path = Column(String(1000), nullable=False)  # Storage path
    file_size = Column(BigInteger, nullable=False)  # Size in bytes
    mime_type = Column(String(100), nullable=False)
    file_hash = Column(String(64), nullable=False, index=True)  # SHA-256 hash for deduplication
    
    # Asset metadata
    asset_type = Column(String(20), nullable=False, index=True)
    status = Column(String(20), default=AssetStatus.UPLOADING, index=True)
    title = Column(String(500), nullable=True)
    description = Column(Text, nullable=True)
    alt_text = Column(Text, nullable=True)  # For accessibility
    
    # Media-specific metadata (JSON field for flexibility)
    metadata_json = Column(JSON, nullable=True)  # width, height, duration, etc.
    
    # Organization
    folder_id = Column(UUID(as_uuid=True), ForeignKey("asset_folders.id"), nullable=True, index=True)
    is_public = Column(Boolean, default=False)
    is_favorite = Column(Boolean, default=False)
    
    # Usage tracking
    download_count = Column(Integer, default=0)
    view_count = Column(Integer, default=0)
    last_accessed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User")
    project = relationship("Project")
    folder = relationship("AssetFolder", back_populates="assets")
    tags = relationship("AssetTag", back_populates="asset", cascade="all, delete-orphan")
    collections = relationship("AssetCollectionItem", back_populates="asset")


class AssetFolder(Base):
    """
    Hierarchical folder structure for organizing assets.
    """
    __tablename__ = "asset_folders"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    color = Column(String(7), nullable=True)  # Hex color code
    
    # Hierarchy
    parent_id = Column(UUID(as_uuid=True), ForeignKey("asset_folders.id"), nullable=True, index=True)
    path = Column(String(2000), nullable=False, index=True)  # Full path for efficient queries
    
    # Metadata
    is_public = Column(Boolean, default=False)
    asset_count = Column(Integer, default=0)  # Cached count
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User")
    project = relationship("Project")
    parent = relationship("AssetFolder", remote_side=[id])
    children = relationship("AssetFolder", back_populates="parent")
    assets = relationship("Asset", back_populates="folder")


class AssetTag(Base):
    """
    Tags for categorizing and searching assets.
    """
    __tablename__ = "asset_tags"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    asset_id = Column(UUID(as_uuid=True), ForeignKey("assets.id"), nullable=False, index=True)
    
    tag_name = Column(String(100), nullable=False, index=True)
    tag_type = Column(String(50), default="user")  # user, auto, ai_generated
    confidence = Column(Float, nullable=True)  # For AI-generated tags
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    asset = relationship("Asset", back_populates="tags")


class AssetCollection(Base):
    """
    Collections for grouping related assets (like albums or campaigns).
    """
    __tablename__ = "asset_collections"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    cover_asset_id = Column(UUID(as_uuid=True), ForeignKey("assets.id"), nullable=True)
    
    # Settings
    is_public = Column(Boolean, default=False)
    is_shared = Column(Boolean, default=False)
    
    # Metadata
    asset_count = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User")
    project = relationship("Project")
    cover_asset = relationship("Asset", foreign_keys=[cover_asset_id])
    items = relationship("AssetCollectionItem", back_populates="collection", cascade="all, delete-orphan")


class AssetCollectionItem(Base):
    """
    Many-to-many relationship between collections and assets with ordering.
    """
    __tablename__ = "asset_collection_items"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    collection_id = Column(UUID(as_uuid=True), ForeignKey("asset_collections.id"), nullable=False, index=True)
    asset_id = Column(UUID(as_uuid=True), ForeignKey("assets.id"), nullable=False, index=True)
    
    # Ordering within collection
    sort_order = Column(Integer, default=0)
    
    # Timestamps
    added_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    collection = relationship("AssetCollection", back_populates="items")
    asset = relationship("Asset", back_populates="collections")


class AssetUsage(Base):
    """
    Track where and how assets are being used across the platform.
    """
    __tablename__ = "asset_usage"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    asset_id = Column(UUID(as_uuid=True), ForeignKey("assets.id"), nullable=False, index=True)
    
    # Usage context
    usage_type = Column(String(50), nullable=False)  # content_post, social_media, email_campaign, etc.
    usage_context = Column(String(100), nullable=True)  # Specific context identifier
    reference_id = Column(String(100), nullable=True)  # ID of the content using this asset
    
    # Usage metadata
    usage_data = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    asset = relationship("Asset")





