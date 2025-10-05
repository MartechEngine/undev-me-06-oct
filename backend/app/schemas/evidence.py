from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any, Union
from datetime import datetime
from enum import Enum

from app.models.evidence import EvidenceType, EvidenceStatus, EvidenceSource

# Request/Response Models
class EvidenceItemCreate(BaseModel):
    name: str = Field(..., max_length=200)
    description: Optional[str] = None
    type: EvidenceType
    source: EvidenceSource
    file_name: Optional[str] = Field(None, max_length=200)
    content_text: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    tags: Optional[List[str]] = None
    captured_at: Optional[datetime] = None
    capture_url: Optional[str] = Field(None, max_length=1000)
    capture_method: Optional[str] = Field(None, max_length=100)
    capture_settings: Optional[Dict[str, Any]] = None
    folder_path: Optional[str] = Field(None, max_length=500)
    is_confidential: bool = False

class EvidenceItemUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    content_text: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    tags: Optional[List[str]] = None
    folder_path: Optional[str] = Field(None, max_length=500)
    is_favorite: Optional[bool] = None
    is_confidential: Optional[bool] = None

class EvidenceItemResponse(BaseModel):
    id: int
    project_id: int
    name: str
    description: Optional[str]
    type: EvidenceType
    source: EvidenceSource
    file_name: Optional[str]
    file_size: Optional[int]
    mime_type: Optional[str]
    content_text: Optional[str]
    metadata: Optional[Dict[str, Any]] = Field(None, validation_alias="metadata_json")
    tags: Optional[List[str]]
    captured_at: Optional[datetime]
    capture_url: Optional[str]
    status: EvidenceStatus
    folder_path: Optional[str]
    is_favorite: bool
    is_confidential: bool
    usage_count: int
    last_used_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class EvidenceItemSummary(BaseModel):
    id: int
    name: str
    type: EvidenceType
    status: EvidenceStatus
    file_size: Optional[int]
    created_at: datetime
    usage_count: int
    is_favorite: bool

    class Config:
        from_attributes = True

# File Upload Models
class EvidenceUploadRequest(BaseModel):
    evidence_item_id: int
    chunk_index: int = 0
    total_chunks: int = 1
    file_hash: Optional[str] = None

class EvidenceUploadResponse(BaseModel):
    upload_id: str
    upload_url: str
    evidence_item_id: int
    chunk_uploaded: int
    total_chunks: int
    upload_complete: bool

# Annotation Models
class EvidenceAnnotationCreate(BaseModel):
    annotation_text: str
    annotation_type: str = "comment"
    position_data: Optional[Dict[str, Any]] = None
    parent_annotation_id: Optional[int] = None

class EvidenceAnnotationUpdate(BaseModel):
    annotation_text: Optional[str] = None
    is_resolved: Optional[bool] = None

class EvidenceAnnotationResponse(BaseModel):
    id: int
    evidence_item_id: int
    user_id: int
    annotation_text: str
    annotation_type: str
    position_data: Optional[Dict[str, Any]]
    parent_annotation_id: Optional[int]
    is_resolved: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Collection Models
class EvidenceCollectionCreate(BaseModel):
    name: str = Field(..., max_length=200)
    description: Optional[str] = None
    color: Optional[str] = Field(None, pattern=r'^#[0-9A-Fa-f]{6}$')
    icon: Optional[str] = Field(None, max_length=50)
    is_public: bool = False

class EvidenceCollectionUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    color: Optional[str] = Field(None, pattern=r'^#[0-9A-Fa-f]{6}$')
    icon: Optional[str] = Field(None, max_length=50)
    is_public: Optional[bool] = None

class EvidenceCollectionResponse(BaseModel):
    id: int
    project_id: int
    name: str
    description: Optional[str]
    color: Optional[str]
    icon: Optional[str]
    is_public: bool
    item_count: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class EvidenceCollectionItemAdd(BaseModel):
    evidence_item_id: int
    notes: Optional[str] = None

# Template Models
class EvidenceTemplateCreate(BaseModel):
    name: str = Field(..., max_length=200)
    description: Optional[str] = None
    evidence_type: EvidenceType
    capture_settings: Optional[Dict[str, Any]] = None
    metadata_schema: Optional[Dict[str, Any]] = None
    approval_workflow: Optional[Dict[str, Any]] = None
    category: Optional[str] = Field(None, max_length=100)

class EvidenceTemplateUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    capture_settings: Optional[Dict[str, Any]] = None
    metadata_schema: Optional[Dict[str, Any]] = None
    approval_workflow: Optional[Dict[str, Any]] = None
    category: Optional[str] = Field(None, max_length=100)
    is_active: Optional[bool] = None

class EvidenceTemplateResponse(BaseModel):
    id: int
    project_id: Optional[int]
    name: str
    description: Optional[str]
    evidence_type: EvidenceType
    capture_settings: Optional[Dict[str, Any]]
    metadata_schema: Optional[Dict[str, Any]]
    approval_workflow: Optional[Dict[str, Any]]
    is_global: bool
    is_active: bool
    category: Optional[str]
    usage_count: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Search and Filter Models
class EvidenceSearchRequest(BaseModel):
    query: Optional[str] = None
    types: Optional[List[EvidenceType]] = None
    sources: Optional[List[EvidenceSource]] = None
    statuses: Optional[List[EvidenceStatus]] = None
    tags: Optional[List[str]] = None
    folder_path: Optional[str] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    is_favorite: Optional[bool] = None
    is_confidential: Optional[bool] = None
    limit: int = Field(50, ge=1, le=100)
    offset: int = Field(0, ge=0)

class EvidenceSearchResponse(BaseModel):
    items: List[EvidenceItemSummary]
    total_count: int
    has_more: bool
    facets: Dict[str, Any]

# Approval Workflow Models
class EvidenceReviewRequest(BaseModel):
    status: EvidenceStatus
    review_notes: Optional[str] = None

class EvidenceReviewResponse(BaseModel):
    evidence_item_id: int
    status: EvidenceStatus
    reviewed_by: int
    reviewed_at: datetime
    review_notes: Optional[str]

# Bulk Operations
class EvidenceBulkAction(BaseModel):
    action: str  # move, tag, delete, approve, etc.
    evidence_item_ids: List[int]
    parameters: Optional[Dict[str, Any]] = None

class EvidenceBulkResponse(BaseModel):
    success_count: int
    failed_count: int
    errors: List[str]

# Analytics Models
class EvidenceAnalytics(BaseModel):
    total_items: int
    items_by_type: Dict[str, int]
    items_by_status: Dict[str, int]
    items_by_source: Dict[str, int]
    storage_usage: Dict[str, Any]
    recent_activity: List[Dict[str, Any]]
    top_tags: List[Dict[str, Any]]

# Integration Models
class EvidenceCaptureRequest(BaseModel):
    template_id: Optional[int] = None
    name: str
    type: EvidenceType
    source: EvidenceSource
    capture_url: Optional[str] = None
    capture_settings: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None
    auto_approve: bool = False

class EvidenceCaptureResponse(BaseModel):
    job_id: str
    evidence_item_id: int
    status: str
    estimated_completion: Optional[datetime]

# Export Models
class EvidenceExportRequest(BaseModel):
    evidence_item_ids: Optional[List[int]] = None
    collection_id: Optional[int] = None
    search_criteria: Optional[EvidenceSearchRequest] = None
    export_format: str = "zip"  # zip, pdf, json
    include_metadata: bool = True
    include_annotations: bool = True

class EvidenceExportResponse(BaseModel):
    export_id: str
    download_url: Optional[str]
    status: str
    file_size: Optional[int]
    expires_at: Optional[datetime]




