from sqlalchemy import Column, Integer, String, ForeignKey, JSON, DateTime, Enum, CHAR, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.db.base import Base

class IssueSeverity(str, enum.Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

class ScanIssue(Base):
    __tablename__ = "scan_issues"

    id = Column(Integer, primary_key=True, index=True)
    scan_id = Column(CHAR(36), ForeignKey("scan_results.scan_id"))
    project_id = Column(Integer, ForeignKey("projects.id"))

    issue_name = Column(String, index=True)
    pillar = Column(String, index=True)
    # Use enum values (lowercase) to match DB enum labels
    severity = Column(Enum(IssueSeverity, values_callable=lambda x: [e.value for e in x], name="issue_severity"), index=True)
    description = Column(String)
    why_it_matters = Column(String)
    how_to_fix = Column(String)
    
    affected_pages_count = Column(Integer)
    key_metrics = Column(JSON) # e.g., { "LCP": 3.2, "unit": "s" }
    example_pages = Column(JSON) # List of example URLs

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Counterpart on ScanResult is `issues`
    scan = relationship("ScanResult", back_populates="issues")
    project = relationship("Project")

    __table_args__ = (
        Index("ix_scan_issue_scan_severity_pillar", "scan_id", "severity", "pillar"),
        Index("ix_scan_issue_project_scan", "project_id", "scan_id"),
    )
