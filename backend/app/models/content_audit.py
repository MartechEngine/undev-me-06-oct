from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, JSON, Enum as SQLAlchemyEnum, Float, Date, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base
import enum
import uuid

class AuditStatus(str, enum.Enum):
    pending = "pending"
    queued = "queued"
    crawling = "crawling"
    analyzing = "analyzing"
    ai_processing = "ai_processing"
    generating_insights = "generating_insights"
    completed = "completed"
    failed = "failed"
    canceled = "canceled"

class ContentRecommendation(str, enum.Enum):
    keep = "keep"
    update = "update"
    refresh = "refresh"
    consolidate = "consolidate"
    redirect = "redirect"
    delete = "delete"
    archive = "archive"

class ContentType(str, enum.Enum):
    blog_post = "blog_post"
    landing_page = "landing_page"
    product_page = "product_page"
    category_page = "category_page"
    about_page = "about_page"
    contact_page = "contact_page"
    resource = "resource"
    documentation = "documentation"
    other = "other"

class AuditScope(str, enum.Enum):
    full_site = "full_site"
    blog_only = "blog_only"
    specific_paths = "specific_paths"
    competitor_comparison = "competitor_comparison"

class ContentAudit(Base):
    __tablename__ = "content_audits"

    id = Column(Integer, primary_key=True, index=True)
    audit_id = Column(String(36), unique=True, nullable=False, index=True, default=lambda: str(uuid.uuid4()))
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Audit Configuration
    name = Column(String(255), nullable=False)
    domain = Column(String(255), nullable=False)
    scope = Column(SQLAlchemyEnum(AuditScope), default=AuditScope.full_site, nullable=False)
    include_paths = Column(JSON, default=list)  # List of path patterns to include
    exclude_paths = Column(JSON, default=list)  # List of path patterns to exclude
    max_pages = Column(Integer, default=1000)  # Crawl limit
    
    # Audit Status and Progress
    status = Column(SQLAlchemyEnum(AuditStatus), default=AuditStatus.pending, nullable=False, index=True)
    progress_percentage = Column(Float, default=0.0)
    current_stage = Column(String(100))
    error_message = Column(Text)
    
    # Crawl Statistics
    total_pages_found = Column(Integer, default=0)
    pages_analyzed = Column(Integer, default=0)
    pages_with_issues = Column(Integer, default=0)
    
    # Analysis Configuration
    analyze_seo = Column(Boolean, default=True)
    analyze_content_quality = Column(Boolean, default=True)
    analyze_freshness = Column(Boolean, default=True)
    analyze_performance = Column(Boolean, default=True)
    analyze_accessibility = Column(Boolean, default=True)
    generate_ai_insights = Column(Boolean, default=True)
    
    # Results Summary
    overall_health_score = Column(Float)
    avg_seo_score = Column(Float)
    avg_content_score = Column(Float)
    avg_freshness_score = Column(Float)
    
    # AI Insights
    ai_summary = Column(Text)
    ai_recommendations = Column(JSON, default=list)
    competitive_insights = Column(JSON, default=dict)
    
    # Metadata
    estimated_credits = Column(Integer)
    actual_credits_used = Column(Integer, default=0)
    processing_time_seconds = Column(Integer)
    
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))

    # Relationships
    project = relationship("Project")
    created_by = relationship("User")
    results = relationship("ContentAuditResult", back_populates="audit", cascade="all, delete-orphan")
    insights = relationship("ContentAuditInsight", back_populates="audit", cascade="all, delete-orphan")

class ContentAuditResult(Base):
    __tablename__ = "content_audit_results"

    id = Column(Integer, primary_key=True, index=True)
    content_audit_id = Column(Integer, ForeignKey("content_audits.id"), nullable=False, index=True)
    
    # Page Information
    url = Column(String(2048), nullable=False, index=True)
    title = Column(String(500))
    meta_description = Column(Text)
    content_type = Column(SQLAlchemyEnum(ContentType), default=ContentType.other)
    word_count = Column(Integer)
    reading_time_minutes = Column(Float)
    
    # SEO Analysis
    seo_score = Column(Float)
    title_length = Column(Integer)
    meta_description_length = Column(Integer)
    h1_count = Column(Integer)
    h2_count = Column(Integer)
    internal_links_count = Column(Integer)
    external_links_count = Column(Integer)
    images_count = Column(Integer)
    images_without_alt = Column(Integer)
    
    # Content Quality Analysis
    content_score = Column(Float)
    readability_score = Column(Float)
    keyword_density = Column(JSON, default=dict)  # {keyword: density}
    sentiment_score = Column(Float)
    topic_relevance_score = Column(Float)
    
    # Freshness Analysis
    freshness_score = Column(Float)
    last_modified_date = Column(Date)
    content_age_days = Column(Integer)
    last_updated_estimate = Column(Date)
    
    # Performance Analysis
    performance_score = Column(Float)
    page_size_kb = Column(Float)
    load_time_estimate = Column(Float)
    mobile_friendly = Column(Boolean)
    
    # Accessibility Analysis
    accessibility_score = Column(Float)
    accessibility_issues = Column(JSON, default=list)
    
    # Traffic and Engagement (if available)
    estimated_monthly_traffic = Column(Integer)
    bounce_rate_estimate = Column(Float)
    avg_time_on_page = Column(Float)
    
    # AI Analysis
    ai_content_summary = Column(Text)
    ai_improvement_suggestions = Column(JSON, default=list)
    content_gaps_identified = Column(JSON, default=list)
    
    # Recommendations
    primary_recommendation = Column(SQLAlchemyEnum(ContentRecommendation))
    recommendation_priority = Column(Integer, default=3)  # 1=high, 2=medium, 3=low
    recommendation_reasoning = Column(Text)
    estimated_effort_hours = Column(Float)
    
    # Issues and Flags
    critical_issues = Column(JSON, default=list)
    warnings = Column(JSON, default=list)
    opportunities = Column(JSON, default=list)
    
    # Raw Data
    raw_analysis_data = Column(JSON, default=dict)
    crawl_metadata = Column(JSON, default=dict)
    
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    analyzed_at = Column(DateTime(timezone=True))

    # Relationships
    audit = relationship("ContentAudit", back_populates="results")


class ContentAuditInsight(Base):
    __tablename__ = "content_audit_insights"
    
    id = Column(Integer, primary_key=True, index=True)
    content_audit_id = Column(Integer, ForeignKey("content_audits.id"), nullable=False, index=True)
    
    # Insight Information
    insight_type = Column(String(100), nullable=False)  # e.g., "content_gap", "opportunity", "trend"
    title = Column(String(255), nullable=False)
    description = Column(Text)
    impact_level = Column(String(20), default="medium")  # high, medium, low
    
    # Data and Evidence
    supporting_data = Column(JSON, default=dict)
    affected_urls = Column(JSON, default=list)
    metrics = Column(JSON, default=dict)
    
    # AI Generated
    ai_confidence = Column(Float)  # 0.0 to 1.0
    ai_reasoning = Column(Text)
    
    # Actionability
    actionable = Column(Boolean, default=True)
    estimated_impact = Column(String(100))  # e.g., "10-20% traffic increase"
    implementation_effort = Column(String(50))  # e.g., "low", "medium", "high"
    
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    
    # Relationships
    audit = relationship("ContentAudit", back_populates="insights")





