from pydantic import BaseModel, Field, ConfigDict
from typing import List, Dict, Any, Optional
from datetime import datetime
from app.models.reporting import (
    ReportTemplateCategory, ReportStatus, ReportFormat, ScheduleFrequency
)

# Report Template Schemas
class ReportTemplateBase(BaseModel):
    name: str
    description: Optional[str] = None
    category: ReportTemplateCategory
    template_config: Dict[str, Any]
    default_parameters: Optional[Dict[str, Any]] = {}
    required_data_sources: Optional[List[str]] = []
    cover_image_config: Optional[Dict[str, Any]] = {}
    brand_settings: Optional[Dict[str, Any]] = {}
    layout_settings: Optional[Dict[str, Any]] = {}
    is_global: bool = False
    is_active: bool = True
    version: str = "1.0"

class ReportTemplateCreate(ReportTemplateBase):
    parent_template_id: Optional[int] = None

class ReportTemplateUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    template_config: Optional[Dict[str, Any]] = None
    default_parameters: Optional[Dict[str, Any]] = None
    cover_image_config: Optional[Dict[str, Any]] = None
    brand_settings: Optional[Dict[str, Any]] = None
    layout_settings: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None

class ReportTemplate(ReportTemplateBase):
    id: int
    project_id: Optional[int] = None
    usage_count: int = 0
    parent_template_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Report Schemas
class ReportBase(BaseModel):
    name: str
    description: Optional[str] = None
    date_range_start: Optional[datetime] = None
    date_range_end: Optional[datetime] = None
    parameters: Optional[Dict[str, Any]] = {}
    output_formats: Optional[List[ReportFormat]] = [ReportFormat.pdf]
    is_stakeholder_version: bool = False

class ReportCreate(ReportBase):
    template_id: int
    evidence_artifacts: Optional[List[int]] = []
    blog_evidence_appendix: Optional[Dict[str, Any]] = {}

class ReportUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None
    status: Optional[ReportStatus] = None

class Report(ReportBase):
    id: int
    project_id: int
    template_id: int
    status: ReportStatus
    progress_percentage: int = 0
    error_message: Optional[str] = None
    file_paths: Optional[Dict[str, str]] = {}
    download_urls: Optional[Dict[str, str]] = {}
    evidence_artifacts: Optional[Dict[str, Any]] = {}
    blog_evidence_appendix: Optional[Dict[str, Any]] = {}
    generation_time_seconds: Optional[float] = None
    file_size_bytes: Optional[int] = None
    page_count: Optional[int] = None
    access_permissions: Optional[Dict[str, Any]] = {}
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

# Report Schedule Schemas
class ReportScheduleBase(BaseModel):
    name: str
    description: Optional[str] = None
    frequency: ScheduleFrequency
    day_of_week: Optional[int] = None
    day_of_month: Optional[int] = None
    hour: int = 9
    minute: int = 0
    timezone: str = "UTC"
    auto_date_range: bool = True
    parameters: Optional[Dict[str, Any]] = {}
    output_formats: Optional[List[ReportFormat]] = [ReportFormat.pdf]
    generate_stakeholder_version: bool = False
    auto_cleanup_days: int = 90
    is_active: bool = True

class ReportScheduleCreate(ReportScheduleBase):
    template_id: int

class ReportScheduleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    frequency: Optional[ScheduleFrequency] = None
    day_of_week: Optional[int] = None
    day_of_month: Optional[int] = None
    hour: Optional[int] = None
    minute: Optional[int] = None
    timezone: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None
    output_formats: Optional[List[ReportFormat]] = None
    is_active: Optional[bool] = None

class ReportSchedule(ReportScheduleBase):
    id: int
    project_id: int
    template_id: int
    last_run_at: Optional[datetime] = None
    next_run_at: Optional[datetime] = None
    run_count: int = 0
    failure_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Evidence Artifact Schemas
class EvidenceArtifactBase(BaseModel):
    name: str
    description: Optional[str] = None
    artifact_type: str
    source_type: Optional[str] = None
    source_id: Optional[str] = None
    source_url: Optional[str] = None
    file_path: str
    file_size: Optional[int] = None
    mime_type: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = {}
    ttl_expires_at: Optional[datetime] = None

class EvidenceArtifactCreate(EvidenceArtifactBase):
    pass

class EvidenceArtifactUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    ttl_expires_at: Optional[datetime] = None

class EvidenceArtifact(EvidenceArtifactBase):
    id: int
    project_id: int
    is_expired: bool = False
    usage_count: int = 0
    last_accessed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Report Generation Schemas
class ReportGenerationRequest(BaseModel):
    template_id: int
    name: str
    description: Optional[str] = None
    date_range_start: Optional[datetime] = None
    date_range_end: Optional[datetime] = None
    parameters: Optional[Dict[str, Any]] = {}
    output_formats: List[ReportFormat] = [ReportFormat.pdf]
    evidence_artifacts: Optional[List[int]] = []
    generate_stakeholder_version: bool = False
    include_blog_evidence: bool = False

class ReportGenerationResponse(BaseModel):
    job_id: int
    report_id: int
    status: ReportStatus
    estimated_completion_minutes: Optional[int] = None
    message: str = "Report generation started successfully"

class ReportDownloadInfo(BaseModel):
    report_id: int
    format: ReportFormat
    download_url: str
    expires_at: datetime
    file_size_bytes: int
    page_count: Optional[int] = None

# Template Gallery Schemas
class TemplateGalleryItem(BaseModel):
    id: int
    name: str
    description: str
    category: ReportTemplateCategory
    preview_image_url: Optional[str] = None
    usage_count: int
    is_global: bool
    version: str
    created_at: datetime

class TemplateGalleryResponse(BaseModel):
    templates: List[TemplateGalleryItem]
    categories: List[ReportTemplateCategory]
    total_count: int

# Report Analytics Schemas
class ReportAnalytics(BaseModel):
    total_reports: int
    reports_by_status: Dict[str, int]
    reports_by_template: Dict[str, int]
    reports_by_format: Dict[str, int]
    average_generation_time: float
    total_file_size_mb: float
    most_used_templates: List[Dict[str, Any]]
    recent_reports: List[Dict[str, Any]]

# Legacy schemas for backward compatibility
class ReportSummary(BaseModel):
    total_projects: int
    total_scans: int
    total_issues_found: int
    total_credits_used: int

class ProjectReport(BaseModel):
    id: int
    name: str
    scan_count: int

class ReportOut(BaseModel):
    summary: ReportSummary
    projects: List[ProjectReport]

# Pagination envelopes
class ReportTemplateList(BaseModel):
    items: List["ReportTemplate"]
    total: int
    page: int
    page_size: int

class ReportList(BaseModel):
    items: List["Report"]
    total: int
    page: int
    page_size: int

class ReportScheduleList(BaseModel):
    items: List["ReportSchedule"]
    total: int
    page: int
    page_size: int




