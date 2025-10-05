"""
Notification schemas for API request/response validation.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class NotificationBase(BaseModel):
    """Base notification schema with common fields."""
    type: str = Field(..., description="Notification type")
    title: str = Field(..., max_length=255, description="Notification title")
    content: str = Field(..., description="Notification content")
    link_url: Optional[str] = Field(None, max_length=500, description="Optional action URL")
    priority: str = Field("normal", description="Priority level (low, normal, high, urgent)")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional context data")


class NotificationCreate(NotificationBase):
    """Schema for creating new notifications."""
    user_id: int = Field(..., description="Target user ID")
    project_id: Optional[int] = Field(None, description="Optional project ID")
    expires_at: Optional[datetime] = Field(None, description="Optional expiration time")


class NotificationResponse(NotificationBase):
    """Schema for notification API responses."""
    id: int = Field(..., description="Notification ID")
    user_id: int = Field(..., description="User ID")
    project_id: Optional[int] = Field(None, description="Project ID")
    is_read: bool = Field(..., description="Read status")
    created_at: datetime = Field(..., description="Creation timestamp")
    expires_at: Optional[datetime] = Field(None, description="Expiration timestamp")
    is_expired: bool = Field(..., description="Whether notification has expired")

    class Config:
        from_attributes = True


class NotificationListResponse(BaseModel):
    """Schema for paginated notification list responses."""
    notifications: List[NotificationResponse] = Field(..., description="List of notifications")
    total_count: Optional[int] = Field(None, description="Total count (for unread_only queries)")
    limit: int = Field(..., description="Request limit")
    offset: int = Field(..., description="Request offset")
    has_more: bool = Field(..., description="Whether more notifications are available")


class MarkReadRequest(BaseModel):
    """Schema for marking notifications as read."""
    notification_ids: List[int] = Field(..., description="List of notification IDs to mark as read")


class UnreadCountResponse(BaseModel):
    """Schema for unread notification count response."""
    unread_count: int = Field(..., description="Number of unread notifications")


class NotificationUpdate(BaseModel):
    """Schema for updating notification properties."""
    is_read: Optional[bool] = Field(None, description="Read status")
    expires_at: Optional[datetime] = Field(None, description="Expiration time")




