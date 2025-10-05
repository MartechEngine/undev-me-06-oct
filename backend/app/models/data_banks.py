"""
Data Banks Models

Multi-tier storage architecture for scan artifacts, project data, and global resources
with cost optimization, TTL policies, and license compliance.
"""
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, JSON, Float, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime, timedelta
from enum import Enum
import uuid

from app.db.base import Base
from app.db.sql_types import StringArray


class StorageTier(str, Enum):
    """Storage tier levels for cost optimization."""
    hot = "hot"          # Immediate access, high cost
    warm = "warm"        # Quick access, medium cost  
    cold = "cold"        # Slower access, low cost
    archive = "archive"  # Long-term storage, lowest cost


class DataBankType(str, Enum):
    """Types of data banks."""
    global_raw = "global_raw"           # Shared raw data across projects
    project_specific = "project_specific"  # Project-scoped processed data
    scan_artifacts = "scan_artifacts"   # Scan result artifacts
    user_uploads = "user_uploads"       # User-uploaded content
    system_cache = "system_cache"       # System-level cache data


class CompressionType(str, Enum):
    """Data compression types."""
    none = "none"
    gzip = "gzip"
    lz4 = "lz4"
    zstd = "zstd"


class AccessPattern(str, Enum):
    """Data access patterns for optimization."""
    frequent = "frequent"     # Accessed multiple times per day
    regular = "regular"       # Accessed weekly
    occasional = "occasional" # Accessed monthly
    rare = "rare"            # Accessed less than monthly


class LicenseType(str, Enum):
    """Data license types for compliance."""
    public = "public"
    commercial = "commercial"
    restricted = "restricted"
    proprietary = "proprietary"


class DataBank(Base):
    """
    Main data bank entity representing a storage container
    with multi-tier capabilities and cost optimization.
    """
    __tablename__ = "data_banks"

    id = Column(Integer, primary_key=True, index=True)
    bank_id = Column(String, unique=True, index=True, default=lambda: str(uuid.uuid4()))
    
    # Basic metadata
    name = Column(String, nullable=False, index=True)
    description = Column(Text)
    bank_type = Column(String, nullable=False, index=True)  # DataBankType enum
    
    # Ownership and scope
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Storage configuration
    storage_tier = Column(String, nullable=False, default=StorageTier.warm)
    max_size_bytes = Column(Integer, default=1073741824)  # 1GB default
    current_size_bytes = Column(Integer, default=0)
    
    # Access and lifecycle
    access_pattern = Column(String, default=AccessPattern.regular)
    ttl_days = Column(Integer, nullable=True)  # Time to live in days
    auto_cleanup = Column(Boolean, default=True)
    
    # Cost tracking
    estimated_monthly_cost = Column(Float, default=0.0)
    actual_monthly_cost = Column(Float, default=0.0)
    cost_budget_limit = Column(Float, nullable=True)
    
    # Compliance and licensing
    license_type = Column(String, default=LicenseType.proprietary)
    compliance_tags = Column(StringArray(), default=list)
    data_classification = Column(String, default="internal")  # public, internal, confidential, restricted
    
    # Metadata and configuration
    storage_config = Column(JSON, default={})
    access_rules = Column(JSON, default={})
    retention_policy = Column(JSON, default={})
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_accessed_at = Column(DateTime(timezone=True))
    expires_at = Column(DateTime(timezone=True), nullable=True)
    
    # Status tracking
    is_active = Column(Boolean, default=True)
    is_readonly = Column(Boolean, default=False)
    is_encrypted = Column(Boolean, default=True)
    
    # Relationships
    artifacts = relationship("DataArtifact", back_populates="data_bank", cascade="all, delete-orphan")
    manifests = relationship("DataManifest", back_populates="data_bank", cascade="all, delete-orphan")
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_data_banks_project_type', 'project_id', 'bank_type'),
        Index('idx_data_banks_tier_access', 'storage_tier', 'access_pattern'),
        Index('idx_data_banks_expires', 'expires_at'),
        Index('idx_data_banks_cost', 'estimated_monthly_cost'),
    )


class DataArtifact(Base):
    """
    Individual data artifacts stored within data banks
    with checksums, compression, and metadata.
    """
    __tablename__ = "data_artifacts"

    id = Column(Integer, primary_key=True, index=True)
    artifact_id = Column(String, unique=True, index=True, default=lambda: str(uuid.uuid4()))
    
    # Bank relationship
    data_bank_id = Column(Integer, ForeignKey("data_banks.id"), nullable=False, index=True)
    
    # Artifact metadata
    name = Column(String, nullable=False, index=True)
    description = Column(Text)
    artifact_type = Column(String, nullable=False, index=True)  # json, csv, image, pdf, etc.
    
    # Storage details
    file_path = Column(String, nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    compression_type = Column(String, default=CompressionType.none)
    compressed_size_bytes = Column(Integer, nullable=True)
    
    # Data integrity
    checksum_md5 = Column(String, nullable=False, index=True)
    checksum_sha256 = Column(String, nullable=False)
    
    # Content metadata
    content_type = Column(String)  # MIME type
    encoding = Column(String, default="utf-8")
    
    # Source tracking
    source_url = Column(String, nullable=True)
    source_system = Column(String, nullable=True)
    scan_id = Column(String, nullable=True, index=True)
    
    # Access and lifecycle
    access_count = Column(Integer, default=0)
    last_accessed_at = Column(DateTime(timezone=True))
    
    # Versioning
    version = Column(String, default="1.0")
    parent_artifact_id = Column(Integer, ForeignKey("data_artifacts.id"), nullable=True)
    
    # Custom metadata
    metadata_json = Column(JSON, default={})
    tags = Column(StringArray(), default=list)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Status
    is_active = Column(Boolean, default=True)
    is_processed = Column(Boolean, default=False)
    processing_status = Column(String, default="pending")  # pending, processing, completed, failed
    
    # Relationships
    data_bank = relationship("DataBank", back_populates="artifacts")
    children = relationship("DataArtifact", backref="parent", remote_side=[id])
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_artifacts_bank_type', 'data_bank_id', 'artifact_type'),
        Index('idx_artifacts_scan', 'scan_id'),
        Index('idx_artifacts_checksum', 'checksum_md5'),
        Index('idx_artifacts_size', 'file_size_bytes'),
        Index('idx_artifacts_accessed', 'last_accessed_at'),
    )


class DataManifest(Base):
    """
    Manifests tracking collections of artifacts with checksums
    and integrity verification for scan results.
    """
    __tablename__ = "data_manifests"

    id = Column(Integer, primary_key=True, index=True)
    manifest_id = Column(String, unique=True, index=True, default=lambda: str(uuid.uuid4()))
    
    # Bank relationship
    data_bank_id = Column(Integer, ForeignKey("data_banks.id"), nullable=False, index=True)
    
    # Manifest metadata
    name = Column(String, nullable=False, index=True)
    description = Column(Text)
    manifest_type = Column(String, nullable=False)  # scan_result, user_upload, system_backup
    
    # Source tracking
    scan_id = Column(String, nullable=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Manifest content
    artifact_count = Column(Integer, default=0)
    total_size_bytes = Column(Integer, default=0)
    
    # Integrity verification
    manifest_checksum = Column(String, nullable=False)  # Checksum of all artifact checksums
    verification_status = Column(String, default="pending")  # pending, verified, failed
    last_verified_at = Column(DateTime(timezone=True))
    
    # Manifest data (JSON structure with artifact references)
    manifest_data = Column(JSON, nullable=False, default={})
    
    # Metadata
    metadata_json = Column(JSON, default={})
    tags = Column(StringArray(), default=list)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Status
    is_active = Column(Boolean, default=True)
    is_sealed = Column(Boolean, default=False)  # Once sealed, cannot be modified
    
    # Relationships
    data_bank = relationship("DataBank", back_populates="manifests")
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_manifests_bank_scan', 'data_bank_id', 'scan_id'),
        Index('idx_manifests_project', 'project_id'),
        Index('idx_manifests_type', 'manifest_type'),
        Index('idx_manifests_verification', 'verification_status'),
    )


class StorageQuota(Base):
    """
    Storage quotas and usage tracking for projects and users.
    """
    __tablename__ = "storage_quotas"

    id = Column(Integer, primary_key=True, index=True)
    
    # Scope
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    
    # Quota limits
    max_storage_bytes = Column(Integer, nullable=False)
    max_artifacts = Column(Integer, nullable=True)
    max_data_banks = Column(Integer, nullable=True)
    
    # Current usage
    current_storage_bytes = Column(Integer, default=0)
    current_artifacts = Column(Integer, default=0)
    current_data_banks = Column(Integer, default=0)
    
    # Cost limits
    max_monthly_cost = Column(Float, nullable=True)
    current_monthly_cost = Column(Float, default=0.0)
    
    # Tier-specific limits
    hot_storage_limit_bytes = Column(Integer, nullable=True)
    warm_storage_limit_bytes = Column(Integer, nullable=True)
    cold_storage_limit_bytes = Column(Integer, nullable=True)
    
    # Usage by tier
    hot_storage_bytes = Column(Integer, default=0)
    warm_storage_bytes = Column(Integer, default=0)
    cold_storage_bytes = Column(Integer, default=0)
    archive_storage_bytes = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_calculated_at = Column(DateTime(timezone=True))
    
    # Status
    is_active = Column(Boolean, default=True)
    quota_exceeded = Column(Boolean, default=False)
    cost_exceeded = Column(Boolean, default=False)
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_quotas_project', 'project_id'),
        Index('idx_quotas_user', 'user_id'),
        Index('idx_quotas_exceeded', 'quota_exceeded', 'cost_exceeded'),
    )


class DataAccessLog(Base):
    """
    Access logging for data banks and artifacts for audit and optimization.
    """
    __tablename__ = "data_access_logs"

    id = Column(Integer, primary_key=True, index=True)
    
    # Target references
    data_bank_id = Column(Integer, ForeignKey("data_banks.id"), nullable=True, index=True)
    artifact_id = Column(Integer, ForeignKey("data_artifacts.id"), nullable=True, index=True)
    
    # Access details
    access_type = Column(String, nullable=False)  # read, write, delete, list
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    
    # Request context
    ip_address = Column(String)
    user_agent = Column(String)
    request_id = Column(String, index=True)
    
    # Performance metrics
    response_time_ms = Column(Integer)
    bytes_transferred = Column(Integer)
    
    # Cost tracking
    operation_cost = Column(Float, default=0.0)
    
    # Timestamps
    accessed_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Status
    success = Column(Boolean, default=True)
    error_message = Column(Text, nullable=True)
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_access_logs_bank_time', 'data_bank_id', 'accessed_at'),
        Index('idx_access_logs_artifact_time', 'artifact_id', 'accessed_at'),
        Index('idx_access_logs_user_time', 'user_id', 'accessed_at'),
        Index('idx_access_logs_project_time', 'project_id', 'accessed_at'),
        Index('idx_access_logs_type_time', 'access_type', 'accessed_at'),
    )


class TierMigrationJob(Base):
    """
    Background jobs for migrating data between storage tiers.
    """
    __tablename__ = "tier_migration_jobs"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String, unique=True, index=True, default=lambda: str(uuid.uuid4()))
    
    # Migration details
    data_bank_id = Column(Integer, ForeignKey("data_banks.id"), nullable=False, index=True)
    from_tier = Column(String, nullable=False)
    to_tier = Column(String, nullable=False)
    
    # Job metadata
    reason = Column(String, nullable=False)  # cost_optimization, access_pattern, manual, ttl_expiry
    triggered_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Progress tracking
    total_artifacts = Column(Integer, default=0)
    migrated_artifacts = Column(Integer, default=0)
    failed_artifacts = Column(Integer, default=0)
    total_bytes = Column(Integer, default=0)
    migrated_bytes = Column(Integer, default=0)
    
    # Status
    status = Column(String, default="pending")  # pending, running, completed, failed, cancelled
    progress_percentage = Column(Float, default=0.0)
    error_message = Column(Text, nullable=True)
    
    # Cost impact
    estimated_cost_savings = Column(Float, default=0.0)
    actual_cost_savings = Column(Float, default=0.0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_migration_jobs_bank', 'data_bank_id'),
        Index('idx_migration_jobs_status', 'status'),
        Index('idx_migration_jobs_created', 'created_at'),
    )





