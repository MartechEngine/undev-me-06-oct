from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models.social import (
    SocialPostStatus, SocialPlatform, ContentType, CreativePresetCategory,
    AssetType, ExportFormat, GenerationStatus
)

# Schemas for SocialPost
class SocialPostBase(BaseModel):
    platform: str
    content_type: Optional[str] = None
    scheduled_date: datetime
    status: Optional[SocialPostStatus] = SocialPostStatus.planned
    post_copy: Optional[str] = None
    media_asset_url: Optional[str] = None

class SocialPostCreate(SocialPostBase):
    pass

class SocialPostUpdate(BaseModel):
    scheduled_date: Optional[datetime] = None
    status: Optional[SocialPostStatus] = None
    post_copy: Optional[str] = None
    media_asset_url: Optional[str] = None

class SocialPostInDBBase(SocialPostBase):
    id: int
    campaign_id: int
    project_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class SocialPost(SocialPostInDBBase):
    pass

# Schemas for SocialCampaign
class SocialCampaignBase(BaseModel):
    name: str
    theme: Optional[str] = None
    brand_voice: Optional[str] = None
    start_date: datetime
    end_date: datetime
    target_platforms: List[str]
    posting_frequency: Optional[str] = 'weekly'
    content_types: Optional[List[str]] = []

class SocialCampaignCreate(SocialCampaignBase):
    pass

class SocialCampaignUpdate(BaseModel):
    name: Optional[str] = None
    theme: Optional[str] = None
    brand_voice: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    target_platforms: Optional[List[str]] = None
    posting_frequency: Optional[str] = None
    content_types: Optional[List[str]] = None

class SocialCampaignInDBBase(SocialCampaignBase):
    id: int
    project_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class SocialCampaign(SocialCampaignInDBBase):
    posts: List[SocialPost] = []



# Creative Preset Schemas
class CreativePresetBase(BaseModel):
    name: str
    description: Optional[str] = None
    category: CreativePresetCategory
    target_platform: Optional[SocialPlatform] = None
    content_type: Optional[ContentType] = None
    dimensions: Optional[Dict[str, int]] = None
    safe_zones: Optional[Dict[str, Any]] = None
    brand_colors: Optional[List[str]] = []
    brand_fonts: Optional[List[str]] = []
    logo_placement: Optional[Dict[str, Any]] = None
    brand_voice_guidelines: Optional[str] = None
    template_config: Optional[Dict[str, Any]] = {}
    default_prompt: Optional[str] = None
    style_parameters: Optional[Dict[str, Any]] = {}
    is_active: bool = True
    is_default: bool = False

class CreativePresetCreate(CreativePresetBase):
    pass

class CreativePresetUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[CreativePresetCategory] = None
    target_platform: Optional[SocialPlatform] = None
    content_type: Optional[ContentType] = None
    dimensions: Optional[Dict[str, int]] = None
    safe_zones: Optional[Dict[str, Any]] = None
    brand_colors: Optional[List[str]] = None
    brand_fonts: Optional[List[str]] = None
    logo_placement: Optional[Dict[str, Any]] = None
    brand_voice_guidelines: Optional[str] = None
    template_config: Optional[Dict[str, Any]] = None
    default_prompt: Optional[str] = None
    style_parameters: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None
    is_default: Optional[bool] = None

class CreativePreset(CreativePresetBase):
    id: int
    project_id: int
    usage_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Social Asset Schemas
class SocialAssetBase(BaseModel):
    name: str
    description: Optional[str] = None
    asset_type: AssetType
    file_path: str
    file_size: Optional[int] = None
    dimensions: Optional[Dict[str, int]] = None
    duration: Optional[float] = None
    format: Optional[str] = None
    tags: Optional[List[str]] = []
    folder_path: Optional[str] = None
    brand_compliant: bool = True
    compliance_notes: Optional[str] = None
    available_formats: Optional[List[str]] = []

class SocialAssetCreate(SocialAssetBase):
    creative_preset_id: Optional[int] = None
    generation_prompt: Optional[str] = None
    generation_seed: Optional[str] = None
    model_version: Optional[str] = None
    generation_parameters: Optional[Dict[str, Any]] = None
    parent_asset_id: Optional[int] = None
    is_original: bool = True

class SocialAssetUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None
    folder_path: Optional[str] = None
    brand_compliant: Optional[bool] = None
    compliance_notes: Optional[str] = None
    available_formats: Optional[List[str]] = None

class SocialAsset(SocialAssetBase):
    id: int
    project_id: int
    creative_preset_id: Optional[int] = None
    generation_prompt: Optional[str] = None
    generation_seed: Optional[str] = None
    model_version: Optional[str] = None
    generation_parameters: Optional[Dict[str, Any]] = None
    version: int = 1
    parent_asset_id: Optional[int] = None
    is_original: bool = True
    usage_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Content Generation Schemas
class ContentGenerationRequest(BaseModel):
    job_type: str = Field(..., description="Type of content to generate: 'text', 'image', 'video', 'carousel'")
    prompt: str = Field(..., description="Generation prompt")
    parameters: Optional[Dict[str, Any]] = Field(default={}, description="Generation parameters")
    post_id: Optional[int] = None
    creative_preset_id: Optional[int] = None
    target_platform: Optional[SocialPlatform] = None
    content_type: Optional[ContentType] = None
    export_formats: Optional[List[ExportFormat]] = [ExportFormat.original]

class ContentGenerationJob(BaseModel):
    id: int
    project_id: int
    post_id: Optional[int] = None
    creative_preset_id: Optional[int] = None
    job_type: str
    prompt: str
    parameters: Dict[str, Any]
    status: GenerationStatus
    progress_percentage: int = 0
    error_message: Optional[str] = None
    generated_content: Optional[Dict[str, Any]] = None
    generated_assets: Optional[List[int]] = []
    estimated_credits: Optional[int] = None
    actual_credits_used: Optional[int] = None
    generation_time_seconds: Optional[float] = None
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

class ContentGenerationResponse(BaseModel):
    job_id: int
    status: GenerationStatus
    estimated_credits: Optional[int] = None
    message: str = "Content generation job created successfully"


# Social Calendar Event Schemas
class SocialCalendarEventBase(BaseModel):
    title: str
    description: Optional[str] = None
    event_type: str = "post"  # 'post', 'campaign_start', 'campaign_end', 'review', 'holiday'
    start_date: datetime
    end_date: Optional[datetime] = None
    all_day: bool = False
    timezone: str = "UTC"
    priority: str = "medium"  # 'low', 'medium', 'high', 'urgent'
    status: str = "planned"  # 'planned', 'in_progress', 'completed', 'cancelled'
    related_posts: Optional[List[int]] = []
    assigned_to: Optional[str] = None
    reminder_minutes: Optional[int] = None

class SocialCalendarEventCreate(SocialCalendarEventBase):
    campaign_id: Optional[int] = None

class SocialCalendarEventUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    event_type: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    all_day: Optional[bool] = None
    timezone: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    related_posts: Optional[List[int]] = None
    assigned_to: Optional[str] = None
    reminder_minutes: Optional[int] = None

class SocialCalendarEvent(SocialCalendarEventBase):
    id: int
    project_id: int
    campaign_id: Optional[int] = None
    notification_sent: bool = False
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Social Analytics Schemas
class SocialAnalyticsBase(BaseModel):
    date: datetime
    platform: SocialPlatform
    impressions: int = 0
    reach: int = 0
    likes: int = 0
    comments: int = 0
    shares: int = 0
    saves: int = 0
    clicks: int = 0
    engagement_rate: float = 0.0
    click_through_rate: float = 0.0
    platform_metrics: Optional[Dict[str, Any]] = {}

class SocialAnalyticsCreate(SocialAnalyticsBase):
    post_id: Optional[int] = None
    campaign_id: Optional[int] = None

class SocialAnalytics(SocialAnalyticsBase):
    id: int
    project_id: int
    post_id: Optional[int] = None
    campaign_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Asset Export and Download Schemas
class AssetExportRequest(BaseModel):
    asset_ids: List[int]
    export_format: ExportFormat = ExportFormat.original
    include_metadata: bool = False
    zip_download: bool = True

class AssetExportResponse(BaseModel):
    export_id: str
    download_url: str
    expires_at: datetime
    file_count: int
    total_size_bytes: int

class AssetDownloadInfo(BaseModel):
    asset_id: int
    name: str
    file_path: str
    download_url: str
    expires_at: datetime
    file_size: int
    format: str


# Bulk Operations Schemas
class BulkContentGenerationRequest(BaseModel):
    requests: List[ContentGenerationRequest]
    batch_name: Optional[str] = None
    priority: str = "normal"  # 'low', 'normal', 'high'

class BulkContentGenerationResponse(BaseModel):
    batch_id: str
    job_ids: List[int]
    total_jobs: int
    estimated_total_credits: Optional[int] = None
    message: str = "Bulk content generation jobs created successfully"


# Social Planner Schemas
class SocialPlannerCalendarView(BaseModel):
    start_date: datetime
    end_date: datetime
    view_type: str = "month"  # 'week', 'month', 'quarter'
    platforms: Optional[List[SocialPlatform]] = None
    campaigns: Optional[List[int]] = None

class SocialPlannerSuggestion(BaseModel):
    suggested_date: datetime
    platform: SocialPlatform
    content_type: ContentType
    suggested_copy: str
    hashtags: List[str]
    reasoning: str
    confidence_score: float

class SocialPlannerAutoFill(BaseModel):
    start_date: datetime
    end_date: datetime
    platforms: List[SocialPlatform]
    content_types: List[ContentType]
    posting_frequency: str = "daily"  # 'daily', 'weekly', 'bi-weekly'
    campaign_id: Optional[int] = None
    use_ai_suggestions: bool = True




