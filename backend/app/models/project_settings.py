from __future__ import annotations

from sqlalchemy import Column, Integer, ForeignKey, DateTime, JSON, UniqueConstraint, Index
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.db.base import Base


class ProjectSettings(Base):
    __tablename__ = "project_settings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    settings = Column(JSON, nullable=False, server_default="{}")

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    project = relationship("Project")

    __table_args__ = (
        UniqueConstraint("project_id", name="uq_project_settings_project"),
        Index("ix_project_settings_project", "project_id"),
    )
