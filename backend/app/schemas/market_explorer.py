"""
Market Explorer Schemas

Pydantic schemas for AI-powered market analysis including competitor mapping,
trend analysis, opportunity identification, and SWOT analysis.
"""
from pydantic import BaseModel, Field, validator, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models.market_explorer import MarketAnalysisStatus, MarketSegment, CompetitorTier, MarketTrendType


# Base schemas
class MarketExplorerBase(BaseModel):
    market_name: str = Field(..., min_length=1, max_length=200)
    market_segment: MarketSegment
    target_geography: List[str] = Field(..., min_items=1)
    market_size_estimate: Optional[str] = None
    analysis_depth: Optional[str] = Field("comprehensive", pattern="^(basic|standard|comprehensive)$")
    include_competitors: Optional[bool] = True
    include_trends: Optional[bool] = True
    include_opportunities: Optional[bool] = True
    include_threats: Optional[bool] = True
    include_swot: Optional[bool] = True


class MarketExplorerCreate(MarketExplorerBase):
    pass


class MarketExplorerUpdate(BaseModel):
    market_name: Optional[str] = Field(None, min_length=1, max_length=200)
    market_segment: Optional[MarketSegment] = None
    target_geography: Optional[List[str]] = None
    market_size_estimate: Optional[str] = None
    analysis_depth: Optional[str] = Field(None, pattern="^(basic|standard|comprehensive)$")


class MarketExplorer(MarketExplorerBase):
    id: int
    explorer_id: str
    project_id: int
    created_by_id: int
    status: MarketAnalysisStatus
    progress_percentage: int
    current_stage: Optional[str]
    total_competitors_found: int
    total_trends_identified: int
    total_opportunities: int
    market_maturity_score: Optional[float]
    competition_intensity_score: Optional[float]
    growth_potential_score: Optional[float]
    executive_summary: Optional[str]
    key_insights: Optional[List[str]]
    recommendations: Optional[List[str]]
    risk_factors: Optional[List[str]]
    analysis_duration_minutes: Optional[int]
    data_sources_count: int
    confidence_score: Optional[float]
    last_updated_data: Optional[datetime]
    error_message: Optional[str]
    retry_count: int
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)


# Competitor schemas
class MarketCompetitorBase(BaseModel):
    company_name: str = Field(..., min_length=1, max_length=200)
    website_url: Optional[str] = None
    headquarters_location: Optional[str] = None
    founded_year: Optional[int] = Field(None, ge=1800, le=2030)
    employee_count_range: Optional[str] = None
    competitor_tier: CompetitorTier
    market_share_percentage: Optional[float] = Field(None, ge=0, le=100)
    revenue_estimate: Optional[str] = None
    funding_raised: Optional[str] = None


class MarketCompetitorCreate(MarketCompetitorBase):
    pass


class MarketCompetitor(MarketCompetitorBase):
    id: int
    competitor_id: str
    market_explorer_id: int
    strengths: List[str]
    weaknesses: List[str]
    key_products: List[str]
    pricing_strategy: Optional[str]
    target_customers: List[str]
    website_traffic_estimate: Optional[int]
    social_media_followers: Dict[str, int]
    content_strategy_summary: Optional[str]
    seo_strength_score: Optional[float]
    competitive_threat_level: Optional[str]
    differentiation_factors: List[str]
    potential_partnerships: bool
    acquisition_target: bool
    last_analyzed: datetime
    analysis_confidence: Optional[float]
    data_freshness_days: Optional[int]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Trend schemas
class MarketTrendBase(BaseModel):
    trend_name: str = Field(..., min_length=1, max_length=200)
    trend_type: MarketTrendType
    trend_description: Optional[str] = None
    impact_level: Optional[str] = Field(None, pattern="^(low|medium|high|transformative)$")
    timeline_months: Optional[int] = Field(None, ge=1, le=120)


class MarketTrendCreate(MarketTrendBase):
    pass


class MarketTrend(MarketTrendBase):
    id: int
    trend_id: str
    market_explorer_id: int
    affected_segments: List[str]
    adoption_rate_percentage: Optional[float]
    growth_rate_percentage: Optional[float]
    market_penetration: Optional[float]
    supporting_evidence: List[str]
    data_sources: List[str]
    expert_opinions: List[str]
    opportunities_created: List[str]
    threats_posed: List[str]
    recommended_actions: List[str]
    confidence_score: Optional[float]
    trend_strength: Optional[str]
    predictability: Optional[str]
    identified_at: datetime
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Opportunity schemas
class MarketOpportunityBase(BaseModel):
    opportunity_name: str = Field(..., min_length=1, max_length=200)
    opportunity_description: Optional[str] = None
    opportunity_category: Optional[str] = Field(None, pattern="^(product|market|technology|partnership)$")
    market_size_estimate: Optional[str] = None
    revenue_potential: Optional[str] = None
    time_to_market_months: Optional[int] = Field(None, ge=1, le=60)
    investment_required: Optional[str] = None


class MarketOpportunityCreate(MarketOpportunityBase):
    pass


class MarketOpportunity(MarketOpportunityBase):
    id: int
    opportunity_id: str
    market_explorer_id: int
    feasibility_score: Optional[float]
    complexity_level: Optional[str]
    required_capabilities: List[str]
    competitive_advantage: Optional[str]
    risk_level: Optional[str]
    key_risks: List[str]
    mitigation_strategies: List[str]
    priority_score: Optional[float]
    strategic_alignment: Optional[float]
    resource_availability: Optional[float]
    recommended_next_steps: List[str]
    success_metrics: List[str]
    timeline_milestones: List[str]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# SWOT schemas
class MarketSWOTBase(BaseModel):
    strengths: List[str] = []
    weaknesses: List[str] = []
    opportunities: List[str] = []
    threats: List[str] = []


class MarketSWOTCreate(MarketSWOTBase):
    pass


class MarketSWOT(MarketSWOTBase):
    id: int
    swot_id: str
    market_explorer_id: int
    so_strategies: List[str]
    wo_strategies: List[str]
    st_strategies: List[str]
    wt_strategies: List[str]
    analysis_framework: str
    confidence_level: Optional[float]
    analysis_depth: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Visual schemas
class MarketVisualBase(BaseModel):
    visual_type: str = Field(..., pattern="^(competitor_map|trend_chart|opportunity_matrix|swot_diagram)$")
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    file_format: Optional[str] = Field("json", pattern="^(png|svg|pdf|html|json)$")


class MarketVisualCreate(MarketVisualBase):
    pass


class MarketVisual(MarketVisualBase):
    id: int
    visual_id: str
    market_explorer_id: int
    file_path: Optional[str]
    file_size_bytes: Optional[int]
    chart_config: Dict[str, Any]
    data_points: Dict[str, Any]
    styling_options: Dict[str, Any]
    generation_method: str
    generation_time_seconds: Optional[float]
    ai_model_used: Optional[str]
    is_public: bool
    download_count: int
    last_accessed: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Request/Response schemas
class MarketAnalysisRequest(MarketExplorerCreate):
    pass


class MarketAnalysisResponse(BaseModel):
    explorer_id: str
    status: MarketAnalysisStatus
    message: str
    estimated_completion_minutes: Optional[int] = None


class MarketAnalysisProgress(BaseModel):
    explorer_id: str
    status: MarketAnalysisStatus
    progress_percentage: int
    current_stage: Optional[str]
    estimated_remaining_minutes: Optional[int]


class MarketAnalysisSummary(BaseModel):
    explorer_id: str
    market_name: str
    status: MarketAnalysisStatus
    progress_percentage: int
    total_competitors: int
    total_trends: int
    total_opportunities: int
    market_scores: Dict[str, Optional[float]]
    key_insights: List[str]
    recommendations: List[str]
    analysis_duration_minutes: Optional[int]
    confidence_score: Optional[float]
    created_at: datetime
    completed_at: Optional[datetime]


class MarketAnalysisDetail(MarketExplorer):
    competitors: List[MarketCompetitor] = []
    trends: List[MarketTrend] = []
    opportunities: List[MarketOpportunity] = []
    swot_analysis: Optional[MarketSWOT] = None
    visual_assets: List[MarketVisual] = []


class CompetitorAnalysisRequest(BaseModel):
    competitor_name: str = Field(..., min_length=1)
    website_url: Optional[str] = None
    analysis_depth: Optional[str] = Field("standard", pattern="^(basic|standard|comprehensive)$")


class CompetitorMap(BaseModel):
    title: str
    competitors: List[Dict[str, Any]]
    chart_config: Dict[str, Any]
    insights: List[str]


class TrendAnalysis(BaseModel):
    title: str
    trends: List[Dict[str, Any]]
    chart_config: Dict[str, Any]
    insights: List[str]


class OpportunityMatrix(BaseModel):
    title: str
    opportunities: List[Dict[str, Any]]
    chart_config: Dict[str, Any]
    insights: List[str]


class MarketDashboard(BaseModel):
    total_analyses: int
    active_analyses: int
    completed_analyses: int
    failed_analyses: int
    avg_analysis_duration: float
    total_competitors_tracked: int
    total_trends_identified: int
    total_opportunities_found: int
    recent_analyses: List[MarketAnalysisSummary]
    top_market_segments: List[Dict[str, Any]]
    trending_opportunities: List[Dict[str, Any]]


class MarketMetrics(BaseModel):
    analysis_success_rate: float
    avg_competitors_per_analysis: float
    avg_trends_per_analysis: float
    avg_opportunities_per_analysis: float
    most_analyzed_segments: List[Dict[str, Any]]
    geographic_distribution: Dict[str, int]
    analysis_depth_distribution: Dict[str, int]
    confidence_score_avg: float


# Bulk operations
class BulkMarketAction(BaseModel):
    action: str = Field(..., pattern="^(delete|archive|reanalyze|export)$")
    explorer_ids: List[str] = Field(..., min_items=1)
    parameters: Optional[Dict[str, Any]] = {}


class BulkMarketResponse(BaseModel):
    action: str
    successful_count: int
    failed_count: int
    errors: List[Dict[str, Any]]
    processed_ids: List[str]


# Export schemas
class MarketDataExport(BaseModel):
    export_type: str = Field(..., pattern="^(analysis|competitors|trends|opportunities|visuals)$")
    explorer_ids: Optional[List[str]] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    format: Optional[str] = Field("json", pattern="^(json|csv|xlsx|pdf)$")
    include_visuals: Optional[bool] = False


class MarketDataExportResponse(BaseModel):
    export_id: str
    status: str
    file_url: Optional[str]
    record_count: int
    file_size_bytes: int
    expires_at: datetime
    created_at: datetime




