"""
Content Repurpose Schemas

Pydantic schemas for content repurposing API endpoints.
"""
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from datetime import datetime

from app.models.content_repurpose import RepurposeJobStatus, OutputType


class OutputConfig(BaseModel):
    """Configuration for a single output type."""
    type: OutputType
    variants: int = Field(default=1, ge=1, le=5)
    platform: Optional[str] = None
    tone: Optional[str] = "professional"
    target_audience: Optional[str] = None
    custom_instructions: Optional[str] = None


class ContentRepurposingJobCreate(BaseModel):
    """Schema for creating a content repurposing job."""
    title: str = Field(..., min_length=1, max_length=500)
    description: Optional[str] = None
    source_content: str = Field(..., min_length=10)
    source_url: Optional[str] = None
    source_type: Optional[str] = None
    target_outputs: List[OutputConfig] = Field(..., min_items=1, max_items=10)
    generation_config: Optional[Dict[str, Any]] = None


class ContentRepurposingJobUpdate(BaseModel):
    """Schema for updating a content repurposing job."""
    title: Optional[str] = Field(None, min_length=1, max_length=500)
    description: Optional[str] = None
    status: Optional[RepurposeJobStatus] = None


class RepurposeOutputOut(BaseModel):
    """Schema for repurpose output response."""
    id: int
    job_id: int
    output_type: str
    title: str
    content: str
    quality_score: Optional[float]
    word_count: Optional[int]
    character_count: Optional[int]
    target_platform: Optional[str]
    target_audience: Optional[str]
    tone: Optional[str]
    status: str
    credits_used: float
    generated_at: datetime
    
    class Config:
        from_attributes = True


class ContentRepurposingJobOut(BaseModel):
    """Schema for content repurposing job response."""
    id: int
    user_id: int
    project_id: int
    title: str
    description: Optional[str]
    status: str
    source_content: str
    source_url: Optional[str]
    source_type: Optional[str]
    target_outputs: List[Dict[str, Any]]
    generation_config: Optional[Dict[str, Any]]
    estimated_credits: Optional[float]
    consumed_credits: float
    total_outputs: int
    completed_outputs: int
    failed_outputs: int
    outputs_generated: Optional[List[Dict[str, Any]]]
    generation_summary: Optional[Dict[str, Any]]
    correlation_id: Optional[str]
    error_message: Optional[str]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    outputs: List[RepurposeOutputOut] = []
    
    class Config:
        from_attributes = True


class RepurposeTemplateCreate(BaseModel):
    """Schema for creating a repurpose template."""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    category: Optional[str] = None
    output_types: List[OutputConfig] = Field(..., min_items=1)
    default_params: Optional[Dict[str, Any]] = None
    is_public: bool = False


class RepurposeTemplateOut(BaseModel):
    """Schema for repurpose template response."""
    id: int
    user_id: int
    name: str
    description: Optional[str]
    category: Optional[str]
    output_types: List[Dict[str, Any]]
    default_params: Optional[Dict[str, Any]]
    usage_count: int
    is_public: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class CreditEstimateRequest(BaseModel):
    """Schema for credit estimation request."""
    source_content: str = Field(..., min_length=10)
    target_outputs: List[OutputConfig] = Field(..., min_items=1, max_items=10)


class CreditEstimateResponse(BaseModel):
    """Schema for credit estimation response."""
    estimated_credits: float
    breakdown: Dict[str, Any]
    can_afford: bool
    available_credits: float
