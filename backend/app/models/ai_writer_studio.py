"""
AI Writer Studio Models

Enhanced models for the AI Writer Studio with three-panel layout,
RAG integration, live scoring, and comprehensive content creation workflow.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Boolean, Float
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from enum import Enum

from app.db.base import Base


class ContentType(str, Enum):
    """Content type enumeration."""
    BLOG_POST = "blog_post"
    ARTICLE = "article"
    SOCIAL_POST = "social_post"
    EMAIL = "email"
    AD_COPY = "ad_copy"
    PRODUCT_DESCRIPTION = "product_description"
    PRESS_RELEASE = "press_release"
    LANDING_PAGE = "landing_page"
    OTHER = "other"


class ContentStatus(str, Enum):
    """Content creation status."""
    DRAFT = "draft"
    WRITING = "writing"
    REVIEWING = "reviewing"
    COMPLETED = "completed"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class WritingSession(Base):
    """
    Represents a writing session in the AI Writer Studio.
    Each session contains the three-panel layout state and progress.
    """
    __tablename__ = "writing_sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    
    # Session metadata
    title = Column(String(500), nullable=False)
    content_type = Column(String(50), nullable=False)
    status = Column(String(20), default=ContentStatus.DRAFT)
    
    # Three-panel layout state
    brief_content = Column(Text, nullable=True)  # Left panel: Brief/outline
    main_content = Column(Text, nullable=True)   # Center panel: Main content
    notes_content = Column(Text, nullable=True)  # Right panel: Notes/research
    
    # Content scoring and analytics
    current_score = Column(Float, nullable=True)
    score_breakdown = Column(JSON, nullable=True)  # Detailed scoring metrics
    word_count = Column(Integer, default=0)
    reading_time_minutes = Column(Float, nullable=True)
    
    # RAG integration metadata
    research_sources = Column(JSON, nullable=True)  # Sources used for RAG
    citations_used = Column(JSON, nullable=True)    # Citations in content
    fact_check_status = Column(String(20), nullable=True)  # verified, pending, failed
    
    # AI assistance tracking
    ai_suggestions_count = Column(Integer, default=0)
    ai_rewrites_count = Column(Integer, default=0)
    ai_research_queries = Column(JSON, nullable=True)
    
    # Collaboration
    is_shared = Column(Boolean, default=False)
    collaborators = Column(JSON, nullable=True)  # Array of user IDs
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    last_saved_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    user = relationship("User")
    project = relationship("Project")
    versions = relationship("ContentVersion", back_populates="session", cascade="all, delete-orphan")
    ai_interactions = relationship("AIWriterInteraction", back_populates="session", cascade="all, delete-orphan")


class ContentVersion(Base):
    """
    Version history for content in writing sessions.
    Enables undo/redo functionality and change tracking.
    """
    __tablename__ = "content_versions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("writing_sessions.id"), nullable=False, index=True)
    
    # Version metadata
    version_number = Column(Integer, nullable=False)
    version_label = Column(String(100), nullable=True)  # User-defined label
    change_description = Column(Text, nullable=True)
    
    # Content snapshot
    brief_content = Column(Text, nullable=True)
    main_content = Column(Text, nullable=True)
    notes_content = Column(Text, nullable=True)
    
    # Metrics at this version
    word_count = Column(Integer, default=0)
    content_score = Column(Float, nullable=True)
    
    # Change tracking
    changes_made = Column(JSON, nullable=True)  # Detailed change log
    ai_assisted = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    session = relationship("WritingSession", back_populates="versions")


class AIWriterInteraction(Base):
    """
    Track AI interactions within the writer studio for analytics and improvement.
    """
    __tablename__ = "ai_writer_interactions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("writing_sessions.id"), nullable=False, index=True)
    
    # Interaction details
    interaction_type = Column(String(50), nullable=False)  # suggestion, rewrite, research, score, etc.
    user_prompt = Column(Text, nullable=True)
    ai_response = Column(Text, nullable=True)
    
    # Context and grounding
    panel_context = Column(String(20), nullable=True)  # brief, main, notes
    rag_sources_used = Column(JSON, nullable=True)
    project_memory_used = Column(JSON, nullable=True)
    
    # Performance metrics
    response_time_ms = Column(Integer, nullable=True)
    tokens_used = Column(Integer, default=0)
    model_used = Column(String(100), nullable=True)
    
    # User feedback
    user_accepted = Column(Boolean, nullable=True)
    user_rating = Column(Integer, nullable=True)  # 1-5 rating
    user_feedback = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    session = relationship("WritingSession", back_populates="ai_interactions")


class ContentTemplate(Base):
    """
    Reusable content templates for different content types.
    """
    __tablename__ = "content_templates"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Template metadata
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    content_type = Column(String(50), nullable=False)
    category = Column(String(100), nullable=True)
    
    # Template content
    brief_template = Column(Text, nullable=True)
    main_template = Column(Text, nullable=True)
    notes_template = Column(Text, nullable=True)
    
    # Template configuration
    scoring_criteria = Column(JSON, nullable=True)
    suggested_length = Column(Integer, nullable=True)  # Word count
    target_audience = Column(String(255), nullable=True)
    
    # Usage tracking
    usage_count = Column(Integer, default=0)
    is_public = Column(Boolean, default=False)
    is_featured = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User")


class ContentScoreHistory(Base):
    """
    Historical content scoring data for analytics and improvement tracking.
    """
    __tablename__ = "content_score_history"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("writing_sessions.id"), nullable=False, index=True)
    
    # Scoring details
    overall_score = Column(Float, nullable=False)
    score_breakdown = Column(JSON, nullable=False)  # Detailed metrics
    
    # Scoring criteria
    readability_score = Column(Float, nullable=True)
    seo_score = Column(Float, nullable=True)
    engagement_score = Column(Float, nullable=True)
    clarity_score = Column(Float, nullable=True)
    tone_score = Column(Float, nullable=True)
    
    # Content metrics at scoring time
    word_count = Column(Integer, nullable=False)
    paragraph_count = Column(Integer, nullable=True)
    sentence_count = Column(Integer, nullable=True)
    
    # Context
    content_type = Column(String(50), nullable=False)
    scoring_model = Column(String(100), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    session = relationship("WritingSession")





