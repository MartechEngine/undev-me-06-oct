"""
Content Analysis Models

Models for content audit, benchmarking, and freshness tracking.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Boolean, Float
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from enum import Enum

from app.db.base import Base


class ContentAnalysisType(str, Enum):
    """Content analysis type."""
    AUDIT = "audit"
    BENCHMARK = "benchmark"
    FRESHNESS = "freshness"


class ContentAnalysisStatus(str, Enum):
    """Content analysis status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ContentAnalysis(Base):
    """
    Represents a content analysis job (audit, benchmark, or freshness).
    """
    __tablename__ = "content_analyses"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    
    # Analysis metadata
    analysis_type = Column(String(20), nullable=False)
    status = Column(String(20), default=ContentAnalysisStatus.PENDING)
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    
    # Configuration
    target_urls = Column(JSON, nullable=True)  # URLs to analyze
    competitor_urls = Column(JSON, nullable=True)  # Competitor URLs for benchmarking
    analysis_config = Column(JSON, nullable=True)  # Analysis-specific config
    
    # Results
    summary_metrics = Column(JSON, nullable=True)  # High-level metrics
    detailed_results = Column(JSON, nullable=True)  # Detailed analysis results
    recommendations = Column(JSON, nullable=True)  # AI-generated recommendations
    
    # Progress tracking
    total_pages = Column(Integer, default=0)
    processed_pages = Column(Integer, default=0)
    failed_pages = Column(Integer, default=0)
    
    # Timestamps
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User")
    project = relationship("Project")


class ContentPage(Base):
    """
    Represents a content page analyzed in a content analysis.
    """
    __tablename__ = "content_pages"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    analysis_id = Column(UUID(as_uuid=True), ForeignKey("content_analyses.id"), nullable=False, index=True)
    
    # Page metadata
    url = Column(String(2000), nullable=False)
    title = Column(String(1000), nullable=True)
    meta_description = Column(Text, nullable=True)
    word_count = Column(Integer, nullable=True)
    
    # SEO metrics
    seo_score = Column(Float, nullable=True)
    readability_score = Column(Float, nullable=True)
    performance_score = Column(Float, nullable=True)
    
    # Content metrics
    content_quality_score = Column(Float, nullable=True)
    freshness_score = Column(Float, nullable=True)
    engagement_potential = Column(Float, nullable=True)
    
    # Analysis results
    issues_found = Column(JSON, nullable=True)  # Array of issues
    suggestions = Column(JSON, nullable=True)  # Array of suggestions
    keywords_found = Column(JSON, nullable=True)  # Array of keywords
    
    # Freshness tracking
    last_modified = Column(DateTime(timezone=True), nullable=True)
    content_age_days = Column(Integer, nullable=True)
    update_frequency = Column(String(50), nullable=True)  # daily, weekly, monthly, etc.
    
    # Benchmarking
    competitor_comparison = Column(JSON, nullable=True)  # Comparison with competitors
    
    # Status
    analysis_status = Column(String(20), default="pending")
    error_message = Column(Text, nullable=True)
    
    # Timestamps
    analyzed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    analysis = relationship("ContentAnalysis")


class ContentBenchmark(Base):
    """
    Represents benchmark data for competitor analysis.
    """
    __tablename__ = "content_benchmarks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    analysis_id = Column(UUID(as_uuid=True), ForeignKey("content_analyses.id"), nullable=False, index=True)
    
    # Competitor info
    competitor_domain = Column(String(255), nullable=False)
    competitor_name = Column(String(255), nullable=True)
    
    # Benchmark metrics
    avg_content_length = Column(Integer, nullable=True)
    avg_seo_score = Column(Float, nullable=True)
    avg_readability = Column(Float, nullable=True)
    content_volume = Column(Integer, nullable=True)  # Number of pages
    
    # Content strategy insights
    top_keywords = Column(JSON, nullable=True)
    content_types = Column(JSON, nullable=True)
    publishing_frequency = Column(String(50), nullable=True)
    
    # Performance indicators
    estimated_traffic = Column(Integer, nullable=True)
    social_engagement = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    analysis = relationship("ContentAnalysis")
