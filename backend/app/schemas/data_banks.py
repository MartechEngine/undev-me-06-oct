"""
Data Banks Schemas

Pydantic schemas for data banks, artifacts, manifests, and storage management.
"""
from pydantic import BaseModel, Field, validator, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models.data_banks import StorageTier, DataBankType, CompressionType, AccessPattern, LicenseType


# Base schemas
class DataBankBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    bank_type: DataBankType
    storage_tier: Optional[StorageTier] = StorageTier.warm
    max_size_bytes: Optional[int] = Field(1073741824, gt=0)  # 1GB default
    access_pattern: Optional[AccessPattern] = AccessPattern.regular
    ttl_days: Optional[int] = Field(None, gt=0)
    auto_cleanup: Optional[bool] = True
    license_type: Optional[LicenseType] = LicenseType.proprietary
    compliance_tags: Optional[List[str]] = []
    data_classification: Optional[str] = "internal"
    storage_config: Optional[Dict[str, Any]] = {}
    access_rules: Optional[Dict[str, Any]] = {}
    retention_policy: Optional[Dict[str, Any]] = {}


class DataBankCreate(DataBankBase):
    project_id: Optional[int] = None


class DataBankUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    storage_tier: Optional[StorageTier] = None
    max_size_bytes: Optional[int] = Field(None, gt=0)
    access_pattern: Optional[AccessPattern] = None
    ttl_days: Optional[int] = Field(None, gt=0)
    auto_cleanup: Optional[bool] = None
    is_readonly: Optional[bool] = None
    storage_config: Optional[Dict[str, Any]] = None
    access_rules: Optional[Dict[str, Any]] = None
    retention_policy: Optional[Dict[str, Any]] = None


class DataBank(DataBankBase):
    id: int
    bank_id: str
    project_id: Optional[int]
    created_by_id: int
    current_size_bytes: int
    estimated_monthly_cost: float
    actual_monthly_cost: float
    cost_budget_limit: Optional[float]
    created_at: datetime
    updated_at: datetime
    last_accessed_at: Optional[datetime]
    expires_at: Optional[datetime]
    is_active: bool
    is_readonly: bool
    is_encrypted: bool

    model_config = ConfigDict(from_attributes=True)


# Artifact schemas
class DataArtifactBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    artifact_type: str = Field(..., min_length=1)
    compression_type: Optional[CompressionType] = CompressionType.none
    content_type: Optional[str] = None
    encoding: Optional[str] = "utf-8"
    source_url: Optional[str] = None
    source_system: Optional[str] = None
    scan_id: Optional[str] = None
    version: Optional[str] = "1.0"
    metadata: Optional[Dict[str, Any]] = {}
    tags: Optional[List[str]] = []


class DataArtifactCreate(DataArtifactBase):
    data_bank_id: int


class DataArtifact(DataArtifactBase):
    id: int
    artifact_id: str
    data_bank_id: int
    file_path: str
    file_size_bytes: int
    compressed_size_bytes: Optional[int]
    checksum_md5: str
    checksum_sha256: str
    access_count: int
    last_accessed_at: Optional[datetime]
    parent_artifact_id: Optional[int]
    created_at: datetime
    updated_at: datetime
    is_active: bool
    is_processed: bool
    processing_status: str

    model_config = ConfigDict(from_attributes=True)


# Manifest schemas
class DataManifestBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    manifest_type: str = Field(..., min_length=1)
    scan_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = {}
    tags: Optional[List[str]] = []


class DataManifestCreate(DataManifestBase):
    data_bank_id: int
    artifact_ids: List[int] = Field(..., min_items=1)
    project_id: Optional[int] = None


class DataManifest(DataManifestBase):
    id: int
    manifest_id: str
    data_bank_id: int
    project_id: Optional[int]
    created_by_id: int
    artifact_count: int
    total_size_bytes: int
    manifest_checksum: str
    verification_status: str
    last_verified_at: Optional[datetime]
    manifest_data: Dict[str, Any]
    created_at: datetime
    updated_at: datetime
    is_active: bool
    is_sealed: bool

    model_config = ConfigDict(from_attributes=True)


# Storage quota schemas
class StorageQuotaBase(BaseModel):
    max_storage_bytes: int = Field(..., gt=0)
    max_artifacts: Optional[int] = Field(None, gt=0)
    max_data_banks: Optional[int] = Field(None, gt=0)
    max_monthly_cost: Optional[float] = Field(None, gt=0)
    hot_storage_limit_bytes: Optional[int] = Field(None, gt=0)
    warm_storage_limit_bytes: Optional[int] = Field(None, gt=0)
    cold_storage_limit_bytes: Optional[int] = Field(None, gt=0)


class StorageQuotaCreate(StorageQuotaBase):
    project_id: Optional[int] = None
    user_id: Optional[int] = None


class StorageQuota(StorageQuotaBase):
    id: int
    project_id: Optional[int]
    user_id: Optional[int]
    current_storage_bytes: int
    current_artifacts: int
    current_data_banks: int
    current_monthly_cost: float
    hot_storage_bytes: int
    warm_storage_bytes: int
    cold_storage_bytes: int
    archive_storage_bytes: int
    created_at: datetime
    updated_at: datetime
    last_calculated_at: Optional[datetime]
    is_active: bool
    quota_exceeded: bool
    cost_exceeded: bool

    model_config = ConfigDict(from_attributes=True)


# Migration job schemas
class TierMigrationJobCreate(BaseModel):
    data_bank_id: int
    target_tier: StorageTier
    reason: Optional[str] = "manual"


class TierMigrationJob(BaseModel):
    id: int
    job_id: str
    data_bank_id: int
    from_tier: str
    to_tier: str
    reason: str
    triggered_by_id: Optional[int]
    total_artifacts: int
    migrated_artifacts: int
    failed_artifacts: int
    total_bytes: int
    migrated_bytes: int
    status: str
    progress_percentage: float
    error_message: Optional[str]
    estimated_cost_savings: float
    actual_cost_savings: float
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)


# Access log schemas
class DataAccessLog(BaseModel):
    id: int
    data_bank_id: Optional[int]
    artifact_id: Optional[int]
    access_type: str
    user_id: Optional[int]
    project_id: Optional[int]
    ip_address: Optional[str]
    user_agent: Optional[str]
    request_id: Optional[str]
    response_time_ms: Optional[int]
    bytes_transferred: Optional[int]
    operation_cost: float
    accessed_at: datetime
    success: bool
    error_message: Optional[str]

    model_config = ConfigDict(from_attributes=True)


# Utility schemas
class StorageStats(BaseModel):
    total_banks: int
    total_artifacts: int
    total_size_bytes: int
    total_monthly_cost: float
    storage_by_tier: Dict[str, int]
    cost_by_tier: Dict[str, float]
    banks_by_type: Dict[str, int]
    quota_usage_percentage: Optional[float]


class CostOptimizationRecommendation(BaseModel):
    bank_id: str
    bank_name: str
    current_tier: str
    recommended_tier: str
    monthly_savings: float
    reason: str


class IntegrityCheckResult(BaseModel):
    artifact_id: str
    artifact_name: str
    is_valid: bool
    checksum_match: bool
    file_exists: bool
    error_message: Optional[str]


# Request/Response schemas
class BulkUploadRequest(BaseModel):
    data_bank_id: int
    artifacts: List[Dict[str, Any]] = Field(..., min_items=1)
    create_manifest: Optional[bool] = True
    manifest_name: Optional[str] = None


class BulkUploadResponse(BaseModel):
    uploaded_artifacts: List[DataArtifact]
    manifest: Optional[DataManifest]
    total_size_bytes: int
    upload_time_seconds: float


class StorageAnalyticsRequest(BaseModel):
    project_id: Optional[int] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    include_access_logs: Optional[bool] = False


class StorageAnalyticsResponse(BaseModel):
    stats: StorageStats
    cost_trends: List[Dict[str, Any]]
    access_patterns: List[Dict[str, Any]]
    optimization_recommendations: List[CostOptimizationRecommendation]
    quota_alerts: List[Dict[str, Any]]




