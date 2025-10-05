"""
Market Explorer Models

AI-powered market analysis with comprehensive market intelligence,
competitor mapping, trend analysis, and automated insights generation.
"""
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, JSON, Float, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
from enum import Enum
import uuid

from app.db.base import Base
from app.db.sql_types import StringArray


class MarketAnalysisStatus(str, Enum):
    """Status of market analysis jobs."""
    queued = "queued"
    analyzing = "analyzing"
    generating_insights = "generating_insights"
    creating_visuals = "creating_visuals"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"


class MarketSegment(str, Enum):
    """Market segment categories."""
    b2b_saas = "b2b_saas"
    b2c_ecommerce = "b2c_ecommerce"
    fintech = "fintech"
    healthcare = "healthcare"
    education = "education"
    real_estate = "real_estate"
    automotive = "automotive"
    retail = "retail"
    manufacturing = "manufacturing"
    consulting = "consulting"
    media_entertainment = "media_entertainment"
    travel_hospitality = "travel_hospitality"
    food_beverage = "food_beverage"
    fashion_beauty = "fashion_beauty"
    technology = "technology"
    other = "other"


class CompetitorTier(str, Enum):
    """Competitor classification tiers."""
    direct = "direct"
    indirect = "indirect"
    substitute = "substitute"
    emerging = "emerging"
    potential = "potential"


class MarketTrendType(str, Enum):
    """Types of market trends."""
    growth = "growth"
    decline = "decline"
    seasonal = "seasonal"
    disruptive = "disruptive"
    regulatory = "regulatory"
    technological = "technological"
    consumer_behavior = "consumer_behavior"
    economic = "economic"


class MarketExplorer(Base):
    """Main market analysis entity."""
    __tablename__ = "market_explorers"
    
    id = Column(Integer, primary_key=True, index=True)
    explorer_id = Column(String, unique=True, nullable=False, default=lambda: str(uuid.uuid4()))
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Market Definition
    market_name = Column(String, nullable=False)
    market_segment = Column(String, nullable=False)  # MarketSegment enum
    target_geography = Column(StringArray(), nullable=False)  # Countries/regions
    market_size_estimate = Column(String)  # e.g., "$10B TAM"
    
    # Analysis Configuration
    analysis_depth = Column(String, default="comprehensive")  # basic, standard, comprehensive
    include_competitors = Column(Boolean, default=True)
    include_trends = Column(Boolean, default=True)
    include_opportunities = Column(Boolean, default=True)
    include_threats = Column(Boolean, default=True)
    include_swot = Column(Boolean, default=True)
    
    # Status and Progress
    status = Column(String, default=MarketAnalysisStatus.queued, nullable=False, index=True)
    progress_percentage = Column(Integer, default=0)
    current_stage = Column(String)
    
    # Results Summary
    total_competitors_found = Column(Integer, default=0)
    total_trends_identified = Column(Integer, default=0)
    total_opportunities = Column(Integer, default=0)
    market_maturity_score = Column(Float)  # 0-100
    competition_intensity_score = Column(Float)  # 0-100
    growth_potential_score = Column(Float)  # 0-100
    
    # AI Analysis Results
    executive_summary = Column(Text)
    key_insights = Column(JSON)  # List of key insights
    recommendations = Column(JSON)  # List of actionable recommendations
    risk_factors = Column(JSON)  # List of identified risks
    
    # Metadata
    analysis_duration_minutes = Column(Integer)
    data_sources_count = Column(Integer, default=0)
    confidence_score = Column(Float)  # 0-1
    last_updated_data = Column(DateTime(timezone=True))
    
    # Error Handling
    error_message = Column(Text)
    retry_count = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    completed_at = Column(DateTime(timezone=True))
    
    # Relationships
    project = relationship("Project", back_populates="market_explorers")
    created_by = relationship("User")
    competitors = relationship("MarketCompetitor", back_populates="market_explorer", cascade="all, delete-orphan")
    trends = relationship("MarketTrend", back_populates="market_explorer", cascade="all, delete-orphan")
    opportunities = relationship("MarketOpportunity", back_populates="market_explorer", cascade="all, delete-orphan")
    swot_analysis = relationship("MarketSWOT", back_populates="market_explorer", uselist=False, cascade="all, delete-orphan")
    visual_assets = relationship("MarketVisual", back_populates="market_explorer", cascade="all, delete-orphan")


class MarketCompetitor(Base):
    """Competitor analysis within market exploration."""
    __tablename__ = "market_competitors"
    
    id = Column(Integer, primary_key=True, index=True)
    competitor_id = Column(String, unique=True, nullable=False, default=lambda: str(uuid.uuid4()))
    market_explorer_id = Column(Integer, ForeignKey("market_explorers.id"), nullable=False, index=True)
    
    # Basic Information
    company_name = Column(String, nullable=False)
    website_url = Column(String)
    headquarters_location = Column(String)
    founded_year = Column(Integer)
    employee_count_range = Column(String)  # e.g., "51-200"
    
    # Classification
    competitor_tier = Column(String, nullable=False)  # CompetitorTier enum
    market_share_percentage = Column(Float)
    revenue_estimate = Column(String)
    funding_raised = Column(String)
    
    # Competitive Analysis
    strengths = Column(JSON)  # List of strengths
    weaknesses = Column(JSON)  # List of weaknesses
    key_products = Column(JSON)  # List of products/services
    pricing_strategy = Column(String)
    target_customers = Column(JSON)  # Customer segments
    
    # Digital Presence
    website_traffic_estimate = Column(Integer)
    social_media_followers = Column(JSON)  # Platform -> follower count
    content_strategy_summary = Column(Text)
    seo_strength_score = Column(Float)  # 0-100
    
    # AI Analysis
    competitive_threat_level = Column(String)  # low, medium, high, critical
    differentiation_factors = Column(JSON)
    potential_partnerships = Column(Boolean, default=False)
    acquisition_target = Column(Boolean, default=False)
    
    # Monitoring
    last_analyzed = Column(DateTime(timezone=True), server_default=func.now())
    analysis_confidence = Column(Float)  # 0-1
    data_freshness_days = Column(Integer)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    market_explorer = relationship("MarketExplorer", back_populates="competitors")


class MarketTrend(Base):
    """Market trends and patterns analysis."""
    __tablename__ = "market_trends"
    
    id = Column(Integer, primary_key=True, index=True)
    trend_id = Column(String, unique=True, nullable=False, default=lambda: str(uuid.uuid4()))
    market_explorer_id = Column(Integer, ForeignKey("market_explorers.id"), nullable=False, index=True)
    
    # Trend Information
    trend_name = Column(String, nullable=False)
    trend_type = Column(String, nullable=False)  # MarketTrendType enum
    trend_description = Column(Text)
    
    # Impact Analysis
    impact_level = Column(String)  # low, medium, high, transformative
    affected_segments = Column(JSON)  # List of affected market segments
    timeline_months = Column(Integer)  # Expected timeline in months
    
    # Trend Metrics
    adoption_rate_percentage = Column(Float)
    growth_rate_percentage = Column(Float)
    market_penetration = Column(Float)  # 0-100
    
    # Evidence and Sources
    supporting_evidence = Column(JSON)  # List of evidence points
    data_sources = Column(JSON)  # List of data sources
    expert_opinions = Column(JSON)  # Expert quotes/opinions
    
    # Business Implications
    opportunities_created = Column(JSON)  # Business opportunities
    threats_posed = Column(JSON)  # Potential threats
    recommended_actions = Column(JSON)  # Recommended responses
    
    # Confidence and Quality
    confidence_score = Column(Float)  # 0-1
    trend_strength = Column(String)  # weak, moderate, strong, dominant
    predictability = Column(String)  # low, medium, high
    
    # Timestamps
    identified_at = Column(DateTime(timezone=True), server_default=func.now())
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    market_explorer = relationship("MarketExplorer", back_populates="trends")


class MarketOpportunity(Base):
    """Market opportunities identified through analysis."""
    __tablename__ = "market_opportunities"
    
    id = Column(Integer, primary_key=True, index=True)
    opportunity_id = Column(String, unique=True, nullable=False, default=lambda: str(uuid.uuid4()))
    market_explorer_id = Column(Integer, ForeignKey("market_explorers.id"), nullable=False, index=True)
    
    # Opportunity Details
    opportunity_name = Column(String, nullable=False)
    opportunity_description = Column(Text)
    opportunity_category = Column(String)  # product, market, technology, partnership
    
    # Sizing and Potential
    market_size_estimate = Column(String)
    revenue_potential = Column(String)
    time_to_market_months = Column(Integer)
    investment_required = Column(String)
    
    # Feasibility Analysis
    feasibility_score = Column(Float)  # 0-100
    complexity_level = Column(String)  # low, medium, high, very_high
    required_capabilities = Column(JSON)  # List of required capabilities
    competitive_advantage = Column(Text)
    
    # Risk Assessment
    risk_level = Column(String)  # low, medium, high, very_high
    key_risks = Column(JSON)  # List of key risks
    mitigation_strategies = Column(JSON)  # Risk mitigation approaches
    
    # Prioritization
    priority_score = Column(Float)  # 0-100 (calculated score)
    strategic_alignment = Column(Float)  # 0-100
    resource_availability = Column(Float)  # 0-100
    
    # Action Plan
    recommended_next_steps = Column(JSON)  # List of next steps
    success_metrics = Column(JSON)  # KPIs to track
    timeline_milestones = Column(JSON)  # Key milestones
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    market_explorer = relationship("MarketExplorer", back_populates="opportunities")


class MarketSWOT(Base):
    """SWOT Analysis for market exploration."""
    __tablename__ = "market_swot"
    
    id = Column(Integer, primary_key=True, index=True)
    swot_id = Column(String, unique=True, nullable=False, default=lambda: str(uuid.uuid4()))
    market_explorer_id = Column(Integer, ForeignKey("market_explorers.id"), nullable=False, index=True)
    
    # SWOT Components
    strengths = Column(JSON)  # List of internal strengths
    weaknesses = Column(JSON)  # List of internal weaknesses
    opportunities = Column(JSON)  # List of external opportunities
    threats = Column(JSON)  # List of external threats
    
    # Strategic Insights
    so_strategies = Column(JSON)  # Strength-Opportunity strategies
    wo_strategies = Column(JSON)  # Weakness-Opportunity strategies
    st_strategies = Column(JSON)  # Strength-Threat strategies
    wt_strategies = Column(JSON)  # Weakness-Threat strategies
    
    # Analysis Metadata
    analysis_framework = Column(String, default="traditional")
    confidence_level = Column(Float)  # 0-1
    analysis_depth = Column(String)  # surface, detailed, comprehensive
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    market_explorer = relationship("MarketExplorer", back_populates="swot_analysis")


class MarketVisual(Base):
    """Visual assets generated for market analysis."""
    __tablename__ = "market_visuals"
    
    id = Column(Integer, primary_key=True, index=True)
    visual_id = Column(String, unique=True, nullable=False, default=lambda: str(uuid.uuid4()))
    market_explorer_id = Column(Integer, ForeignKey("market_explorers.id"), nullable=False, index=True)
    
    # Visual Information
    visual_type = Column(String, nullable=False)  # competitor_map, trend_chart, opportunity_matrix, swot_diagram
    title = Column(String, nullable=False)
    description = Column(Text)
    
    # File Information
    file_path = Column(String)
    file_format = Column(String)  # png, svg, pdf, html
    file_size_bytes = Column(Integer)
    
    # Visual Configuration
    chart_config = Column(JSON)  # Chart configuration/parameters
    data_points = Column(JSON)  # Data used to generate visual
    styling_options = Column(JSON)  # Colors, fonts, layout options
    
    # Generation Metadata
    generation_method = Column(String)  # ai_generated, template_based, custom
    generation_time_seconds = Column(Float)
    ai_model_used = Column(String)
    
    # Usage and Access
    is_public = Column(Boolean, default=False)
    download_count = Column(Integer, default=0)
    last_accessed = Column(DateTime(timezone=True))
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    market_explorer = relationship("MarketExplorer", back_populates="visual_assets")


class MarketDataSource(Base):
    """Data sources used in market analysis."""
    __tablename__ = "market_data_sources"
    
    id = Column(Integer, primary_key=True, index=True)
    source_id = Column(String, unique=True, nullable=False, default=lambda: str(uuid.uuid4()))
    
    # Source Information
    source_name = Column(String, nullable=False)
    source_type = Column(String, nullable=False)  # api, web_scraping, database, manual, third_party
    source_url = Column(String)
    provider_name = Column(String)
    
    # Data Quality
    reliability_score = Column(Float)  # 0-1
    freshness_hours = Column(Integer)  # How fresh the data is
    coverage_scope = Column(String)  # global, regional, industry_specific
    
    # Usage Tracking
    total_queries = Column(Integer, default=0)
    successful_queries = Column(Integer, default=0)
    last_used = Column(DateTime(timezone=True))
    
    # Configuration
    api_endpoint = Column(String)
    rate_limit_per_hour = Column(Integer)
    requires_authentication = Column(Boolean, default=False)
    cost_per_query = Column(Float)
    
    # Status
    is_active = Column(Boolean, default=True)
    last_health_check = Column(DateTime(timezone=True))
    health_status = Column(String, default="unknown")  # healthy, degraded, down, unknown
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


# Indexes for performance
Index('idx_market_explorer_project_status', MarketExplorer.project_id, MarketExplorer.status)
Index('idx_market_explorer_created_at', MarketExplorer.created_at.desc())
Index('idx_market_competitor_tier', MarketCompetitor.competitor_tier)
Index('idx_market_trend_type', MarketTrend.trend_type)
Index('idx_market_opportunity_priority', MarketOpportunity.priority_score.desc())
Index('idx_market_visual_type', MarketVisual.visual_type)
Index('idx_market_data_source_active', MarketDataSource.is_active)





