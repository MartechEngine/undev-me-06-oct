from pydantic import BaseModel, Field, model_validator, ConfigDict
from typing import Optional, List, Any, Dict
from datetime import datetime
from app.models.repurpose import RepurposingStatus, ContentFormat, ContentTone, ContentLength

class ContentRepurposingJobBase(BaseModel):
    name: str
    target_format: ContentFormat
    target_tone: Optional[ContentTone] = ContentTone.professional
    target_length: Optional[ContentLength] = ContentLength.medium
    target_audience: Optional[str] = None
    custom_instructions: Optional[str] = None
    original_content_draft_id: Optional[int] = None
    source_url: Optional[str] = None
    source_text: Optional[str] = None
    source_title: Optional[str] = None
    generate_multiple_variants: Optional[bool] = False
    variant_count: Optional[int] = 1
    include_hashtags: Optional[bool] = True
    include_cta: Optional[bool] = True
    preserve_key_points: Optional[bool] = True

class ContentRepurposingJobCreate(ContentRepurposingJobBase):
    @model_validator(mode="after")
    def check_source_provided(self):
        sources = ['original_content_draft_id', 'source_url', 'source_text']
        provided_sources = [getattr(self, s) for s in sources if getattr(self, s) is not None]
        if len(provided_sources) != 1:
            raise ValueError('Exactly one source (original_content_draft_id, source_url, or source_text) must be provided.')
        return self

class ContentRepurposeOutputBase(BaseModel):
    variant_name: str
    content_format: ContentFormat
    generated_content: str
    title: Optional[str] = None
    subtitle: Optional[str] = None
    main_content: Optional[str] = None
    call_to_action: Optional[str] = None
    hashtags: Optional[List[str]] = None
    mentions: Optional[List[str]] = None
    format_specific_data: Optional[Dict[str, Any]] = None
    word_count: Optional[int] = None
    character_count: Optional[int] = None
    reading_time_minutes: Optional[float] = None
    predicted_engagement: Optional[float] = None
    predicted_reach: Optional[float] = None
    virality_score: Optional[float] = None
    seo_keywords: Optional[List[str]] = None
    optimization_notes: Optional[str] = None

class ContentRepurposeOutput(ContentRepurposeOutputBase):
    id: int
    job_id: int
    generation_metadata: Optional[Dict[str, Any]] = None
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class ContentRepurposingJobUpdate(BaseModel):
    status: Optional[RepurposingStatus] = None
    repurposed_content: Optional[Any] = None
    error_message: Optional[str] = None

class ContentRepurposingJobInDBBase(ContentRepurposingJobBase):
    id: int
    job_id: str
    project_id: int
    created_by_id: int
    status: RepurposingStatus
    progress_percentage: Optional[float] = None
    current_stage: Optional[str] = None
    error_message: Optional[str] = None
    source_metadata: Optional[Dict[str, Any]] = None
    repurposed_content: Optional[Dict[str, Any]] = None
    content_variants: Optional[List[Dict[str, Any]]] = None
    content_analysis: Optional[Dict[str, Any]] = None
    optimization_suggestions: Optional[List[str]] = None
    readability_score: Optional[float] = None
    engagement_score: Optional[float] = None
    seo_score: Optional[float] = None
    brand_alignment_score: Optional[float] = None
    ai_model_used: Optional[str] = None
    ai_confidence: Optional[float] = None
    ai_processing_time: Optional[float] = None
    estimated_credits: Optional[int] = None
    actual_credits_used: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    outputs: List[ContentRepurposeOutput] = []

    model_config = ConfigDict(from_attributes=True)

class ContentRepurposingJob(ContentRepurposingJobInDBBase):
    pass

class RepurposeTemplateBase(BaseModel):
    name: str
    description: Optional[str] = None
    content_format: ContentFormat
    template_content: str
    tone: Optional[ContentTone] = ContentTone.professional
    length: Optional[ContentLength] = ContentLength.medium
    required_variables: Optional[List[str]] = None
    optional_variables: Optional[List[str]] = None
    is_active: Optional[bool] = True
    is_public: Optional[bool] = False

class RepurposeTemplateCreate(RepurposeTemplateBase):
    pass

class RepurposeTemplate(RepurposeTemplateBase):
    id: int
    project_id: int
    created_by_id: int
    usage_count: Optional[int] = None
    avg_performance_score: Optional[float] = None
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)




