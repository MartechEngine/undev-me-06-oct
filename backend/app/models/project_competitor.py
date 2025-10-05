from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, UniqueConstraint, Float, Boolean, Text, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.db.base import Base
from enum import Enum


class CompetitorThreatLevel(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class CompetitorAnalysisStatus(str, Enum):
    pending = "pending"
    analyzing = "analyzing"
    completed = "completed"
    failed = "failed"


class AIReadinessLevel(str, Enum):
    basic = "basic"
    intermediate = "intermediate"
    advanced = "advanced"
    expert = "expert"


class ProjectCompetitor(Base):
    __tablename__ = "project_competitors"
    __table_args__ = (
        UniqueConstraint("project_id", "domain", name="uq_project_competitors_project_domain"),
    )

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    domain = Column(String(255), nullable=False, index=True)
    company_name = Column(String(200))
    source = Column(String(20), nullable=False, default="manual")  # manual | ai_suggested
    status = Column(String(20), nullable=False, default="active")  # active | rejected | pending
    
    # Enhanced AI Analysis
    ai_score = Column(Float)  # 0.0 to 1.0 competitive threat score
    ai_rationale = Column(Text)
    threat_level = Column(String(20), default=CompetitorThreatLevel.medium)
    analysis_status = Column(String(20), default=CompetitorAnalysisStatus.pending)
    
    # Market Position & Metrics
    market_share_estimate = Column(Float)  # percentage
    revenue_estimate = Column(String(50))
    employee_count_range = Column(String(50))
    funding_raised = Column(String(50))
    founded_year = Column(Integer)
    headquarters_location = Column(String(100))
    
    # Digital Presence Metrics
    website_traffic_estimate = Column(Integer)
    domain_authority = Column(Integer)
    social_media_followers = Column(JSON)  # {"linkedin": 1000, "twitter": 500}
    content_frequency = Column(String(20))  # daily, weekly, monthly
    seo_strength_score = Column(Float)  # 0.0 to 100.0
    
    # AI Readiness Analysis
    ai_readiness_level = Column(String(20), default=AIReadinessLevel.basic)
    ai_tools_detected = Column(JSON)  # List of AI tools/technologies detected
    automation_score = Column(Float)  # 0.0 to 1.0
    digital_maturity_score = Column(Float)  # 0.0 to 1.0
    
    # Competitive Intelligence
    strengths = Column(JSON)  # List of key strengths
    weaknesses = Column(JSON)  # List of key weaknesses
    key_products = Column(JSON)  # List of main products/services
    pricing_strategy = Column(Text)
    target_customers = Column(JSON)  # List of target customer segments
    differentiation_factors = Column(JSON)  # Unique selling propositions
    
    # Visual Mapping Coordinates
    map_position_x = Column(Float)  # X coordinate for visual mapping
    map_position_y = Column(Float)  # Y coordinate for visual mapping
    map_cluster_id = Column(String(50))  # Cluster assignment for grouping
    
    # Analysis Metadata
    last_analyzed = Column(DateTime(timezone=True))
    analysis_confidence = Column(Float)  # 0.0 to 1.0
    data_freshness_days = Column(Integer)
    analysis_duration_seconds = Column(Integer)
    error_message = Column(Text)
    
    # Tracking
    is_monitored = Column(Boolean, default=False)
    monitoring_frequency = Column(String(20))  # daily, weekly, monthly
    alert_threshold = Column(Float)  # Threshold for competitive alerts
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    project = relationship("Project", backref="competitors")





