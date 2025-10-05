"""
Notification model for persistent notification system.
Stores user notifications with metadata and expiration support.
"""

from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.base import Base


class Notification(Base):
    """
    Notification model for storing persistent user notifications.
    
    Supports various notification types with metadata, expiration,
    and read/unread status tracking.
    """
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    
    # Notification content
    type = Column(String(50), nullable=False, index=True)  # scan_complete, credit_low, rank_change, etc.
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    link_url = Column(String(500), nullable=True)  # Optional action URL
    
    # Notification metadata
    priority = Column(String(20), nullable=False, default="normal", index=True)  # low, normal, high, urgent
    metadata_ = Column("metadata", JSON, nullable=True)  # Additional context data
    
    # Status tracking
    is_read = Column(Boolean, nullable=False, default=False, index=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=True, index=True)  # Optional expiration
    
    # Relationships
    user = relationship("User", back_populates="notifications")
    project = relationship("Project", back_populates="notifications")
    
    def __repr__(self):
        return f"<Notification(id={self.id}, type='{self.type}', user_id={self.user_id}, is_read={self.is_read})>"
    
    @property
    def is_expired(self) -> bool:
        """Check if notification has expired."""
        if self.expires_at is None:
            return False
        return datetime.utcnow() > self.expires_at
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert notification to dictionary for API responses."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "project_id": self.project_id,
            "type": self.type,
            "title": self.title,
            "content": self.content,
            "link_url": self.link_url,
            "priority": self.priority,
            "metadata": self.metadata_ or {},
            "is_read": self.is_read,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "is_expired": self.is_expired
        }





