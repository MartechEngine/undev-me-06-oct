from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Numeric, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.db.base import Base


class AICompetitorCandidate(Base):
    __tablename__ = "ai_competitor_candidates"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    candidate_domain = Column(String(255), nullable=False)
    score = Column(Numeric(8, 4), nullable=False)
    scoring_version = Column(String(50), nullable=False)
    rationale_json = Column(JSON, nullable=True)
    provenance_json = Column(JSON, nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    project = relationship("Project")





