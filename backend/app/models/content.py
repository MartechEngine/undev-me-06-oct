from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, JSON, Float, Enum as SQLAlchemyEnum
from sqlalchemy.orm import relationship
from app.db.base import Base
import enum

class ContentStatus(str, enum.Enum):
    idea = "idea"
    brief = "brief"
    draft = "draft"
    in_review = "in_review"
    approved = "approved"
    scheduled = "scheduled"
    published = "published"
    archived = "archived"

class ContentBrief(Base):
    __tablename__ = "content_briefs"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String, nullable=False)
    status = Column(SQLAlchemyEnum(ContentStatus), default=ContentStatus.idea, nullable=False, index=True)
    target_keyword = Column(String, index=True)
    content_type = Column(String)
    word_count_target = Column(Integer)
    brief_content = Column(Text)
    outline = Column(JSON)
    scheduled_for = Column(DateTime(timezone=True), nullable=True, index=True)
    assignee_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default='now()')
    updated_at = Column(DateTime(timezone=True), server_default='now()', onupdate='now()')

    project = relationship("Project")
    user = relationship("User", foreign_keys=[user_id])
    assignee = relationship("User", foreign_keys=[assignee_id])
    drafts = relationship("ContentDraft", back_populates="brief", cascade="all, delete-orphan")

class ContentDraft(Base):
    __tablename__ = "content_drafts"

    id = Column(Integer, primary_key=True, index=True)
    brief_id = Column(Integer, ForeignKey("content_briefs.id"), nullable=False, index=True)
    version = Column(Integer, nullable=False, default=1)
    content = Column(Text)
    seo_analysis = Column(JSON)
    overall_score = Column(Float)
    created_at = Column(DateTime(timezone=True), server_default='now()')
    updated_at = Column(DateTime(timezone=True), server_default='now()', onupdate='now()')

    brief = relationship("ContentBrief", back_populates="drafts")





