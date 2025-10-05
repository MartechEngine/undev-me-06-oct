"""
Rank Tracker Models

Database models for keyword tracking, ranking history, and SERP monitoring.
Supports subscription-based rank tracking with daily monitoring and historical data.
"""

from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean, Text, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.db.sql_types import JSONBType
from datetime import datetime, timezone

from app.db.base import Base


class TrackedKeyword(Base):
    """
    Tracked keywords for rank monitoring.
    
    Represents keywords that users want to monitor for ranking positions.
    Includes subscription management (active/paused) and monitoring configuration.
    """
    __tablename__ = "tracked_keywords"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    keyword = Column(String(500), nullable=False)
    target_url = Column(String(2000))  # Optional target URL to track
    
    # Subscription management
    status = Column(String(20), default="active")  # active, paused, stopped
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Monitoring configuration
    search_engine = Column(String(20), default="google")  # google, bing, yahoo
    location = Column(String(100))  # Geographic location for local SEO
    language = Column(String(10), default="en")
    device = Column(String(20), default="desktop")  # desktop, mobile, tablet
    
    # Tracking metadata
    last_checked = Column(DateTime(timezone=True))
    next_check = Column(DateTime(timezone=True))
    check_frequency = Column(String(20), default="daily")  # daily, weekly, monthly
    
    # Cost and credits
    cost_per_check = Column(Float, default=1.0)
    total_checks = Column(Integer, default=0)
    total_cost = Column(Float, default=0.0)
    
    # Relationships
    project = relationship("Project", back_populates="tracked_keywords")
    ranking_history = relationship("RankingHistory", back_populates="tracked_keyword", cascade="all, delete-orphan")
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_tracked_keywords_project_status', 'project_id', 'status'),
        Index('idx_tracked_keywords_next_check', 'next_check'),
        Index('idx_tracked_keywords_keyword', 'keyword'),
    )


class RankingHistory(Base):
    """
    Historical ranking data for tracked keywords.
    
    Stores daily ranking results including position, SERP features, and competitor analysis.
    Optimized for time-series queries and trend analysis.
    """
    __tablename__ = "ranking_history"

    id = Column(Integer, primary_key=True, index=True)
    tracked_keyword_id = Column(Integer, ForeignKey("tracked_keywords.id"), nullable=False)
    
    # Ranking data
    check_date = Column(DateTime(timezone=True), nullable=False)
    position = Column(Integer)  # Ranking position (1-100+, null if not found)
    previous_position = Column(Integer)  # Previous position for change calculation
    position_change = Column(Integer)  # Change from previous check
    
    # SERP data
    serp_features = Column(JSONBType())  # Featured snippets, local pack, etc.
    competitor_positions = Column(JSONBType())  # Competitor ranking positions
    search_volume = Column(Integer)  # Monthly search volume
    cpc = Column(Float)  # Cost per click
    competition = Column(Float)  # Competition score (0-1)
    
    # URL and snippet data
    ranking_url = Column(String(2000))  # Actual URL that ranked
    title = Column(Text)  # Page title in SERP
    description = Column(Text)  # Meta description in SERP
    
    # Quality metrics
    click_through_rate = Column(Float)  # Estimated CTR for position
    search_visibility = Column(Float)  # Visibility score
    
    # Data source and cost
    data_source = Column(String(50))  # API provider (DataForSEO, etc.)
    cost = Column(Float, default=1.0)
    credits_used = Column(Integer, default=1)
    
    # Metadata
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    
    # Relationships
    tracked_keyword = relationship("TrackedKeyword", back_populates="ranking_history")
    
    # Indexes for time-series queries
    __table_args__ = (
        Index('idx_ranking_history_keyword_date', 'tracked_keyword_id', 'check_date'),
        Index('idx_ranking_history_date', 'check_date'),
        Index('idx_ranking_history_position', 'position'),
    )


class SERPFeature(Base):
    """
    SERP features tracking for competitive analysis.
    
    Tracks presence and performance in SERP features like featured snippets,
    local pack, knowledge panels, etc.
    """
    __tablename__ = "serp_features"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    keyword = Column(String(500), nullable=False)
    
    # Feature data
    feature_type = Column(String(50), nullable=False)  # featured_snippet, local_pack, etc.
    check_date = Column(DateTime(timezone=True), nullable=False)
    is_present = Column(Boolean, default=False)
    position = Column(Integer)  # Position within the feature
    
    # Content analysis
    content = Column(Text)  # Feature content/snippet
    source_url = Column(String(2000))  # Source URL for the feature
    domain = Column(String(200))  # Domain that owns the feature
    
    # Competitive data
    our_presence = Column(Boolean, default=False)  # Whether our site appears
    competitor_presence = Column(JSONBType())  # Competitor analysis
    
    # Metadata
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    
    # Relationships
    project = relationship("Project")
    
    # Indexes
    __table_args__ = (
        Index('idx_serp_features_project_keyword', 'project_id', 'keyword'),
        Index('idx_serp_features_type_date', 'feature_type', 'check_date'),
    )


class LocalRanking(Base):
    """
    Local SEO ranking data for location-based searches.
    
    Tracks local pack positions, Google My Business performance,
    and location-specific ranking factors.
    """
    __tablename__ = "local_rankings"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    tracked_keyword_id = Column(Integer, ForeignKey("tracked_keywords.id"))
    
    # Location data
    location = Column(String(200), nullable=False)  # City, state, coordinates
    radius = Column(Integer, default=25)  # Search radius in miles/km
    
    # Ranking data
    check_date = Column(DateTime(timezone=True), nullable=False)
    local_pack_position = Column(Integer)  # Position in local pack (1-3)
    organic_position = Column(Integer)  # Organic ranking position
    
    # Local business data
    business_name = Column(String(200))
    address = Column(String(500))
    phone = Column(String(50))
    rating = Column(Float)  # Google rating (1-5)
    review_count = Column(Integer)
    
    # Competitive analysis
    competitor_local_pack = Column(JSONBType())  # Competitor local pack data
    market_share = Column(Float)  # Local market share estimate
    
    # Metadata
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    
    # Relationships
    project = relationship("Project")
    tracked_keyword = relationship("TrackedKeyword")
    
    # Indexes
    __table_args__ = (
        Index('idx_local_rankings_project_location', 'project_id', 'location'),
        Index('idx_local_rankings_date', 'check_date'),
    )





