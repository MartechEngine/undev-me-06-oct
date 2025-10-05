from sqlalchemy import (
    Column,
    Integer,
    Float,
    Text,
    JSON,
    DateTime,
    ForeignKey,
    Index,
)
from sqlalchemy.sql import func

from app.db.base import Base


class ScanSummaryHistory(Base):
    __tablename__ = "scan_summary_history"

    id = Column(Integer, primary_key=True, autoincrement=True)

    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    scan_id = Column(Text, nullable=False)  # UUID of the scan
    scan_type = Column(Text, nullable=False)  # "quick" or "deep"
    
    # DCS Score Data
    overall_dcs_score = Column(Float, nullable=False)
    pillar_scores = Column(JSON, nullable=False)  # {"Technical": 85.2, "Content": 78.5, ...}
    catalog_version = Column(Text, nullable=False)
    catalog_checksum = Column(Text, nullable=False)
    
    # Issue Counts
    total_issues = Column(Integer, nullable=False, default=0)
    critical_issues = Column(Integer, nullable=False, default=0)
    high_issues = Column(Integer, nullable=False, default=0)
    medium_issues = Column(Integer, nullable=False, default=0)
    low_issues = Column(Integer, nullable=False, default=0)
    
    # Freshness & Cost Data
    pages_analyzed = Column(Integer, nullable=False, default=0)
    credits_spent = Column(Integer, nullable=False, default=0)
    credits_saved = Column(Integer, nullable=False, default=0)
    api_calls_made = Column(Integer, nullable=False, default=0)
    cache_hits = Column(Integer, nullable=False, default=0)
    
    # Freshness percentages
    fresh_percent = Column(Float, nullable=False, default=0.0)
    stale_percent = Column(Float, nullable=False, default=0.0)
    degraded_percent = Column(Float, nullable=False, default=0.0)
    unavailable_percent = Column(Float, nullable=False, default=0.0)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("idx_scan_history_project_created", "project_id", "created_at"),
        Index("idx_scan_history_scan_id", "scan_id"),
        Index("idx_scan_history_project_type", "project_id", "scan_type"),
    )





