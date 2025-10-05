from __future__ import annotations

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON, Index
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.db.base import Base


class DomainValidationResult(Base):
    __tablename__ = "domain_validation_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    domain_id = Column(Integer, ForeignKey("project_domains.id", ondelete="SET NULL"), nullable=True, index=True)

    # Validation method and status
    method = Column(String(20), nullable=False, default="auto")  # auto|dns|http|ssl|content
    status = Column(String(20), nullable=False, default="queued")  # queued|running|passed|failed

    # Details and messages
    checks = Column(JSON, nullable=False, server_default="{}")
    message = Column(String, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    project = relationship("Project")
    domain = relationship("ProjectDomain", back_populates="validation_results")

    __table_args__ = (
        Index("ix_domain_validation_project_status", "project_id", "status"),
        Index("ix_domain_validation_project_created", "project_id", "created_at"),
        Index("ix_domain_validation_domain", "domain_id"),
    )
