"""
Content Repurpose Models

Models for content repurposing following the established architecture patterns.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Boolean, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from enum import Enum

from app.db.base import Base


class RepurposeJobStatus(str, Enum):
    """Content repurpose job status following 7-stage orchestration pattern."""
    QUEUED = "queued"
    RESERVING_CREDITS = "reserving_credits"
    RUNNING_SUBTASKS = "running_subtasks"
    AGGREGATING = "aggregating"
    AI_ENRICHMENT = "ai_enrichment"
    SCORING = "scoring"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class OutputType(str, Enum):
    """Content output type."""
    BLOG_POST = "blog_post"
    SOCIAL_POST = "social_post"
    EMAIL_SUBJECT = "email_subject"
    EMAIL_BODY = "email_body"
    AD_COPY = "ad_copy"
    VIDEO_SCRIPT = "video_script"
    INFOGRAPHIC_TEXT = "infographic_text"
    PODCAST_OUTLINE = "podcast_outline"
    PRESS_RELEASE = "press_release"
    LANDING_PAGE = "landing_page"


class ContentRepurposingJob(Base):
    """
    Content repurposing job following the established job processing pattern.
    """
    __tablename__ = "content_repurposing_jobs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    
    # Job metadata
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String(20), default=RepurposeJobStatus.QUEUED.value, index=True)
    
    # Source content
    source_content = Column(Text, nullable=False)
    source_url = Column(String(2000), nullable=True)
    source_type = Column(String(50), nullable=True)
    
    # Generation configuration
    target_outputs = Column(JSON, nullable=False)  # Array of output types and configs
    generation_config = Column(JSON, nullable=True)  # AI generation parameters
    
    # Credit management (following append-only ledger pattern)
    estimated_credits = Column(Float, nullable=True)
    reserved_credits = Column(Float, nullable=True)
    consumed_credits = Column(Float, default=0.0)
    credit_reservation_id = Column(String(100), nullable=True)
    
    # Progress tracking
    total_outputs = Column(Integer, default=0)
    completed_outputs = Column(Integer, default=0)
    failed_outputs = Column(Integer, default=0)
    
    # Results
    outputs_generated = Column(JSON, nullable=True)  # Array of generated outputs
    generation_summary = Column(JSON, nullable=True)  # Summary metrics
    
    # SSE tracking (following real-time communication pattern)
    correlation_id = Column(String(100), nullable=True, index=True)
    
    # Error handling
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)
    
    # Timestamps
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User")
    project = relationship("Project")
    outputs = relationship("RepurposeOutput", back_populates="job", cascade="all, delete-orphan")


class RepurposeOutput(Base):
    """
    Individual output from a content repurposing job.
    """
    __tablename__ = "repurpose_outputs"
    
    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("content_repurposing_jobs.id"), nullable=False, index=True)
    
    # Output metadata
    output_type = Column(String(50), nullable=False, index=True)
    title = Column(String(500), nullable=False)
    content = Column(Text, nullable=False)
    
    # Generation details
    prompt_used = Column(Text, nullable=True)
    model_used = Column(String(100), nullable=True)
    generation_params = Column(JSON, nullable=True)
    
    # Quality metrics
    quality_score = Column(Float, nullable=True)
    word_count = Column(Integer, nullable=True)
    character_count = Column(Integer, nullable=True)
    
    # Metadata
    target_platform = Column(String(100), nullable=True)
    target_audience = Column(String(255), nullable=True)
    tone = Column(String(50), nullable=True)
    
    # Status
    status = Column(String(20), default="completed")
    error_message = Column(Text, nullable=True)
    
    # Credits (following credit system architecture)
    credits_used = Column(Float, default=0.0)
    
    # Timestamps
    generated_at = Column(DateTime(timezone=True), server_default=func.now())
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    job = relationship("ContentRepurposingJob", back_populates="outputs")


class RepurposeTemplate(Base):
    """
    Template for content repurposing configurations.
    """
    __tablename__ = "repurpose_templates"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Template metadata
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    category = Column(String(100), nullable=True, index=True)
    
    # Template configuration
    output_types = Column(JSON, nullable=False)  # Array of output type configs
    default_params = Column(JSON, nullable=True)  # Default generation parameters
    
    # Usage tracking
    usage_count = Column(Integer, default=0)
    is_public = Column(Boolean, default=False, index=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User")
