from sqlalchemy import (
    Column,
    Integer,
    Text,
    SmallInteger,
    DateTime,
    Numeric,
    ForeignKey,
    UniqueConstraint,
    Index,
    CHAR,
    JSON,
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.db.base import Base


class ScanResult(Base):
    __tablename__ = "scan_results"

    id = Column(Integer, primary_key=True, autoincrement=True)

    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    scan_id = Column(CHAR(36), nullable=False)
    page_id = Column(Integer, ForeignKey("crawled_pages.id"), nullable=True)

    project = relationship("Project", back_populates="scan_results")
    page = relationship("CrawledPage")
    issues = relationship("ScanIssue", back_populates="scan")

    status = Column(Text, nullable=False)
    attempt = Column(SmallInteger, nullable=False, server_default="1")

    dcs_score = Column(Numeric(4, 1))
    scores_json = Column(JSON, nullable=False, server_default="{}")
    metrics_json = Column(JSON, nullable=False, server_default="{}")

    evidence_manifest_uri = Column(Text)

    started_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True))

    __table_args__ = (
        UniqueConstraint("scan_id", "page_id", name="uq_scan_results_scan_page"),
        Index("idx_scan_results_status", "project_id", "status", "started_at"),
        Index("ix_scan_result_project_scan", "project_id", "scan_id"),
    )

    # Back-compat alias for API schemas that expect created_at
    @property
    def created_at(self):  # pragma: no cover - simple alias property
        return self.started_at





