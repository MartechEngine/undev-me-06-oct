from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Any, Dict
from datetime import datetime, date
from app.models.content_audit import AuditStatus, ContentRecommendation, ContentType, AuditScope

# Base schemas
class ContentAuditResultBase(BaseModel):
    url: str
    title: Optional[str] = None
    meta_description: Optional[str] = None
    content_type: Optional[ContentType] = None
    word_count: Optional[int] = None
    reading_time_minutes: Optional[float] = None
    seo_score: Optional[float] = None
    content_score: Optional[float] = None
    freshness_score: Optional[float] = None
    performance_score: Optional[float] = None
    accessibility_score: Optional[float] = None
    primary_recommendation: Optional[ContentRecommendation] = None
    recommendation_priority: Optional[int] = None
    recommendation_reasoning: Optional[str] = None
    estimated_effort_hours: Optional[float] = None
    critical_issues: Optional[List[str]] = None
    warnings: Optional[List[str]] = None
    opportunities: Optional[List[str]] = None
    ai_improvement_suggestions: Optional[List[str]] = None
    last_modified_date: Optional[date] = None
    raw_analysis_data: Optional[Dict[str, Any]] = None

class ContentAuditBase(BaseModel):
    name: str
    domain: str
    scope: Optional[AuditScope] = AuditScope.full_site
    include_paths: Optional[List[str]] = None
    exclude_paths: Optional[List[str]] = None
    max_pages: Optional[int] = 1000
    analyze_seo: Optional[bool] = True
    analyze_content_quality: Optional[bool] = True
    analyze_freshness: Optional[bool] = True
    analyze_performance: Optional[bool] = True
    analyze_accessibility: Optional[bool] = True
    generate_ai_insights: Optional[bool] = True

# Schema for creating a new audit
class ContentAuditCreate(ContentAuditBase):
    pass

# Schema for audit insights
class ContentAuditInsightBase(BaseModel):
    insight_type: str
    title: str
    description: Optional[str] = None
    impact_level: Optional[str] = None
    supporting_data: Optional[Dict[str, Any]] = None
    affected_urls: Optional[List[str]] = None
    metrics: Optional[Dict[str, Any]] = None
    ai_confidence: Optional[float] = None
    ai_reasoning: Optional[str] = None
    actionable: Optional[bool] = None
    estimated_impact: Optional[str] = None
    implementation_effort: Optional[str] = None

class ContentAuditInsight(ContentAuditInsightBase):
    id: int
    content_audit_id: int
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

# Schema for reading a result from the DB
class ContentAuditResultInDB(ContentAuditResultBase):
    id: int
    content_audit_id: int
    title_length: Optional[int] = None
    meta_description_length: Optional[int] = None
    h1_count: Optional[int] = None
    h2_count: Optional[int] = None
    internal_links_count: Optional[int] = None
    external_links_count: Optional[int] = None
    images_count: Optional[int] = None
    images_without_alt: Optional[int] = None
    readability_score: Optional[float] = None
    keyword_density: Optional[Dict[str, float]] = None
    sentiment_score: Optional[float] = None
    topic_relevance_score: Optional[float] = None
    content_age_days: Optional[int] = None
    last_updated_estimate: Optional[date] = None
    page_size_kb: Optional[float] = None
    load_time_estimate: Optional[float] = None
    mobile_friendly: Optional[bool] = None
    accessibility_issues: Optional[List[str]] = None
    estimated_monthly_traffic: Optional[int] = None
    bounce_rate_estimate: Optional[float] = None
    avg_time_on_page: Optional[float] = None
    ai_content_summary: Optional[str] = None
    content_gaps_identified: Optional[List[str]] = None
    crawl_metadata: Optional[Dict[str, Any]] = None
    created_at: datetime
    analyzed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

class ContentAuditResult(ContentAuditResultInDB):
    pass


# Schema for reading an audit from the DB
class ContentAuditInDBBase(ContentAuditBase):
    id: int
    audit_id: str
    project_id: int
    created_by_id: int
    status: AuditStatus
    progress_percentage: Optional[float] = None
    current_stage: Optional[str] = None
    error_message: Optional[str] = None
    total_pages_found: Optional[int] = None
    pages_analyzed: Optional[int] = None
    pages_with_issues: Optional[int] = None
    overall_health_score: Optional[float] = None
    avg_seo_score: Optional[float] = None
    avg_content_score: Optional[float] = None
    avg_freshness_score: Optional[float] = None
    ai_summary: Optional[str] = None
    ai_recommendations: Optional[List[Dict[str, Any]]] = None
    competitive_insights: Optional[Dict[str, Any]] = None
    estimated_credits: Optional[int] = None
    actual_credits_used: Optional[int] = None
    processing_time_seconds: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    results: List[ContentAuditResult] = []
    insights: List[ContentAuditInsight] = []

    model_config = ConfigDict(from_attributes=True)

class ContentAudit(ContentAuditInDBBase):
    pass




