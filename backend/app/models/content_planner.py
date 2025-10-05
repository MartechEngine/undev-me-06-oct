"""
Content Planner Models

Models for content planning, scheduling, and calendar management.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from enum import Enum

from app.db.base import Base


class ContentPlanStatus(str, Enum):
    """Content plan item status."""
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ContentPlanType(str, Enum):
    """Content plan item type."""
    BLOG_POST = "blog_post"
    SOCIAL_POST = "social_post"
    EMAIL_CAMPAIGN = "email_campaign"
    VIDEO = "video"
    INFOGRAPHIC = "infographic"
    WEBINAR = "webinar"
    OTHER = "other"


class ContentPlanItem(Base):
    """
    Represents a content plan item in the content planner.
    """
    __tablename__ = "content_plan_items"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    
    # Content metadata
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    content_type = Column(String(50), nullable=False)
    status = Column(String(20), default=ContentPlanStatus.DRAFT)
    
    # Scheduling
    scheduled_date = Column(DateTime(timezone=True), nullable=True)
    due_date = Column(DateTime(timezone=True), nullable=True)
    published_date = Column(DateTime(timezone=True), nullable=True)
    
    # Content details
    target_audience = Column(String(255), nullable=True)
    keywords = Column(JSON, nullable=True)  # Array of keywords
    channels = Column(JSON, nullable=True)  # Array of distribution channels
    
    # Planning metadata
    priority = Column(String(20), default="medium")  # low, medium, high
    estimated_hours = Column(Integer, nullable=True)
    actual_hours = Column(Integer, nullable=True)
    
    # Collaboration
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True)
    collaborators = Column(JSON, nullable=True)  # Array of user IDs
    
    # Integration
    writer_session_id = Column(UUID(as_uuid=True), nullable=True)  # Link to AI Writer session
    social_campaign_id = Column(UUID(as_uuid=True), nullable=True)  # Link to social campaign
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id])
    project = relationship("Project")
    assigned_user = relationship("User", foreign_keys=[assigned_to])


class ContentCalendar(Base):
    """
    Represents a content calendar configuration.
    """
    __tablename__ = "content_calendars"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    
    # Calendar metadata
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    color = Column(String(7), default="#3b82f6")  # Hex color
    
    # Configuration
    default_channels = Column(JSON, nullable=True)
    default_tags = Column(JSON, nullable=True)
    auto_schedule_rules = Column(JSON, nullable=True)
    
    # Settings
    is_public = Column(Boolean, default=False)
    is_default = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User")
    project = relationship("Project")