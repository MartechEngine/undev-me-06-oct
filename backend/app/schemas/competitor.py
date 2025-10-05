from pydantic import BaseModel, Field, validator, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models.project_competitor import CompetitorThreatLevel, CompetitorAnalysisStatus, AIReadinessLevel


class CompetitorInsight(BaseModel):
    name: str
    overlap: float
    keywords: int
    backlinks: int

    model_config = ConfigDict(from_attributes=True)


# Enhanced Competitor Schemas
class CompetitorBase(BaseModel):
    domain: str = Field(..., min_length=1, max_length=255)
    company_name: Optional[str] = Field(None, max_length=200)
    source: str = Field("manual", pattern="^(manual|ai_suggested)$")
    status: str = Field("active", pattern="^(active|rejected|pending)$")


class CompetitorCreate(CompetitorBase):
    project_id: int


class CompetitorUpdate(BaseModel):
    company_name: Optional[str] = Field(None, max_length=200)
    status: Optional[str] = Field(None, pattern="^(active|rejected|pending)$")
    threat_level: Optional[CompetitorThreatLevel] = None
    market_share_estimate: Optional[float] = Field(None, ge=0, le=100)
    revenue_estimate: Optional[str] = None
    employee_count_range: Optional[str] = None
    is_monitored: Optional[bool] = None
    monitoring_frequency: Optional[str] = Field(None, pattern="^(daily|weekly|monthly)$")
    alert_threshold: Optional[float] = Field(None, ge=0, le=1)


class CompetitorAnalysisRequest(BaseModel):
    analysis_depth: str = Field("standard", pattern="^(basic|standard|comprehensive)$")
    include_ai_readiness: bool = True
    include_digital_metrics: bool = True
    include_competitive_intelligence: bool = True
    force_refresh: bool = False


class CompetitorAnalysisResult(BaseModel):
    competitor_id: int
    domain: str
    company_name: Optional[str]
    analysis_status: CompetitorAnalysisStatus
    ai_score: Optional[float]
    threat_level: Optional[CompetitorThreatLevel]
    
    # Market Position
    market_share_estimate: Optional[float]
    revenue_estimate: Optional[str]
    employee_count_range: Optional[str]
    funding_raised: Optional[str]
    founded_year: Optional[int]
    headquarters_location: Optional[str]
    
    # Digital Presence
    website_traffic_estimate: Optional[int]
    domain_authority: Optional[int]
    social_media_followers: Optional[Dict[str, int]]
    content_frequency: Optional[str]
    seo_strength_score: Optional[float]
    
    # AI Readiness
    ai_readiness_level: Optional[AIReadinessLevel]
    ai_tools_detected: Optional[List[str]]
    automation_score: Optional[float]
    digital_maturity_score: Optional[float]
    
    # Competitive Intelligence
    strengths: Optional[List[str]]
    weaknesses: Optional[List[str]]
    key_products: Optional[List[str]]
    pricing_strategy: Optional[str]
    target_customers: Optional[List[str]]
    differentiation_factors: Optional[List[str]]
    
    # Analysis Metadata
    last_analyzed: Optional[datetime]
    analysis_confidence: Optional[float]
    data_freshness_days: Optional[int]
    analysis_duration_seconds: Optional[int]
    error_message: Optional[str]
    
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CompetitorVisualMap(BaseModel):
    title: str
    description: Optional[str]
    competitors: List[Dict[str, Any]]
    clusters: List[Dict[str, Any]]
    chart_config: Dict[str, Any]
    insights: List[str]
    map_type: str = Field("scatter", pattern="^(scatter|bubble|network|heatmap)$")
    

class CompetitorMapPosition(BaseModel):
    competitor_id: int
    x: float
    y: float
    cluster_id: Optional[str]
    size: Optional[float]  # For bubble charts
    color: Optional[str]   # For color coding
    

class AIReadinessReport(BaseModel):
    competitor_id: int
    domain: str
    company_name: Optional[str]
    ai_readiness_level: AIReadinessLevel
    overall_score: float
    
    # Detailed Scores
    automation_score: float
    digital_maturity_score: float
    ai_adoption_score: float
    innovation_score: float
    
    # AI Tools & Technologies
    ai_tools_detected: List[Dict[str, Any]]
    technology_stack: List[str]
    digital_channels: List[str]
    
    # Recommendations
    improvement_areas: List[str]
    competitive_advantages: List[str]
    threat_assessment: str
    
    # Benchmarking
    industry_percentile: Optional[float]
    peer_comparison: Optional[Dict[str, float]]
    
    analysis_date: datetime
    confidence_score: float


class CompetitorDashboard(BaseModel):
    total_competitors: int
    active_competitors: int
    monitored_competitors: int
    high_threat_competitors: int
    
    # Analysis Status
    pending_analyses: int
    completed_analyses: int
    failed_analyses: int
    
    # AI Readiness Distribution
    ai_readiness_distribution: Dict[str, int]
    threat_level_distribution: Dict[str, int]
    
    # Top Competitors
    top_threats: List[CompetitorAnalysisResult]
    most_ai_ready: List[CompetitorAnalysisResult]
    recent_additions: List[CompetitorAnalysisResult]
    
    # Insights
    key_insights: List[str]
    recommendations: List[str]
    

class CompetitorMetrics(BaseModel):
    avg_analysis_duration: float
    analysis_success_rate: float
    avg_ai_readiness_score: float
    avg_threat_score: float
    
    # Trends
    threat_level_trends: Dict[str, List[float]]
    ai_readiness_trends: Dict[str, List[float]]
    
    # Benchmarks
    industry_benchmarks: Dict[str, float]
    competitive_gaps: List[Dict[str, Any]]
    

class CompetitorComparison(BaseModel):
    competitors: List[CompetitorAnalysisResult]
    comparison_matrix: Dict[str, Dict[str, Any]]
    strengths_comparison: Dict[str, List[str]]
    weaknesses_comparison: Dict[str, List[str]]
    recommendations: List[str]
    

class CompetitorAlert(BaseModel):
    competitor_id: int
    alert_type: str
    message: str
    severity: str
    data_changes: Dict[str, Any]
    created_at: datetime
    

class BulkCompetitorAction(BaseModel):
    action: str = Field(..., pattern="^(analyze|delete|monitor|unmonitor|update_threat)$")
    competitor_ids: List[int] = Field(..., min_items=1)
    parameters: Optional[Dict[str, Any]] = {}
    

class BulkCompetitorResponse(BaseModel):
    action: str
    successful_count: int
    failed_count: int
    errors: List[Dict[str, Any]]
    processed_ids: List[int]
    

class CompetitorExport(BaseModel):
    export_type: str = Field(..., pattern="^(analysis|visual_map|ai_readiness|comparison)$")
    competitor_ids: Optional[List[int]] = None
    format: str = Field("json", pattern="^(json|csv|xlsx|pdf)$")
    include_visuals: bool = False
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    

class CompetitorExportResponse(BaseModel):
    export_id: str
    status: str
    file_url: Optional[str]
    record_count: int
    file_size_bytes: int
    expires_at: datetime
    created_at: datetime




