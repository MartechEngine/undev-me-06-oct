from sqlalchemy import Column, Integer, Text, DateTime, ForeignKey, Float
from sqlalchemy.sql import func
from app.db.sql_types import JSONBType

from app.db.base import Base


class PSIResult(Base):
    __tablename__ = "psi_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)

    url = Column(Text, nullable=False)
    device = Column(Text, nullable=False)  # "desktop" | "mobile"

    # Scores
    performance_score = Column(Float)
    accessibility_score = Column(Float)
    best_practices_score = Column(Float)
    seo_score = Column(Float)

    # JSON blobs for details
    core_web_vitals = Column(JSONBType())  # { fcp, lcp, cls, fid }
    opportunities = Column(JSONBType())
    diagnostics = Column(JSONBType())

    tested_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
