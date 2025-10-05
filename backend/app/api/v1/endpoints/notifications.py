"""
Notification API endpoints for persistent notification management.
Provides endpoints for fetching, marking as read, and managing user notifications.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.notification_service import NotificationService
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.notification import (
    NotificationResponse,
    NotificationListResponse,
    MarkReadRequest,
    UnreadCountResponse
)
from app.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.get("/", response_model=NotificationListResponse)
async def get_notifications(
    project_id: Optional[int] = Query(None, description="Filter by project ID"),
    unread_only: bool = Query(False, description="Only return unread notifications"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of notifications"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get notifications for the current user.
    
    Args:
        project_id: Optional project filter
        unread_only: Only return unread notifications
        limit: Maximum number of notifications (1-100)
        offset: Pagination offset
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        List of notifications with pagination info
    """
    try:
        service = NotificationService(db)
        
        notifications = service.get_user_notifications(
            user_id=current_user.id,
            project_id=project_id,
            unread_only=unread_only,
            limit=limit,
            offset=offset
        )
        
        # Get total count for pagination
        total_count = service.get_unread_count(current_user.id, project_id) if unread_only else None
        
        return NotificationListResponse(
            notifications=[NotificationResponse.from_orm(n) for n in notifications],
            total_count=total_count,
            limit=limit,
            offset=offset,
            has_more=len(notifications) == limit
        )
        
    except Exception as e:
        logger.error(f"Failed to get notifications for user {current_user.id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve notifications")


@router.get("/unread-count", response_model=UnreadCountResponse)
async def get_unread_count(
    project_id: Optional[int] = Query(None, description="Filter by project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get count of unread notifications for the current user.
    
    Args:
        project_id: Optional project filter
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Unread notification count
    """
    try:
        service = NotificationService(db)
        
        unread_count = service.get_unread_count(
            user_id=current_user.id,
            project_id=project_id
        )
        
        return UnreadCountResponse(unread_count=unread_count)
        
    except Exception as e:
        logger.error(f"Failed to get unread count for user {current_user.id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get unread count")


@router.post("/mark-read")
async def mark_notifications_read(
    request: MarkReadRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Mark specific notifications as read.
    
    Args:
        request: Request containing notification IDs to mark as read
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Success response with count of marked notifications
    """
    try:
        service = NotificationService(db)
        
        marked_count = await service.mark_as_read(
            notification_ids=request.notification_ids,
            user_id=current_user.id
        )
        
        return {
            "success": True,
            "marked_count": marked_count,
            "message": f"Marked {marked_count} notifications as read"
        }
        
    except Exception as e:
        logger.error(f"Failed to mark notifications as read for user {current_user.id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to mark notifications as read")


@router.post("/mark-all-read")
async def mark_all_notifications_read(
    project_id: Optional[int] = Query(None, description="Filter by project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Mark all notifications as read for the current user.
    
    Args:
        project_id: Optional project filter
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Success response with count of marked notifications
    """
    try:
        service = NotificationService(db)
        
        marked_count = await service.mark_all_read(
            user_id=current_user.id,
            project_id=project_id
        )
        
        return {
            "success": True,
            "marked_count": marked_count,
            "message": f"Marked all {marked_count} notifications as read"
        }
        
    except Exception as e:
        logger.error(f"Failed to mark all notifications as read for user {current_user.id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to mark all notifications as read")


@router.get("/{notification_id}", response_model=NotificationResponse)
async def get_notification(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get a specific notification by ID.
    
    Args:
        notification_id: Notification ID
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Notification details
    """
    try:
        service = NotificationService(db)
        
        # Get user's notifications and find the specific one
        notifications = service.get_user_notifications(
            user_id=current_user.id,
            limit=1000  # Large limit to find the notification
        )
        
        notification = next((n for n in notifications if n.id == notification_id), None)
        
        if not notification:
            raise HTTPException(
                status_code=404,
                detail="Notification not found or access denied"
            )
        
        return NotificationResponse.from_orm(notification)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get notification {notification_id} for user {current_user.id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve notification")


@router.delete("/{notification_id}")
async def delete_notification(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete a specific notification.
    
    Args:
        notification_id: Notification ID
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Success response
    """
    try:
        # Verify notification belongs to user and delete it
        from app.models.notification import Notification
        
        notification = db.query(Notification).filter(
            Notification.id == notification_id,
            Notification.user_id == current_user.id
        ).first()
        
        if not notification:
            raise HTTPException(
                status_code=404,
                detail="Notification not found or access denied"
            )
        
        db.delete(notification)
        db.commit()
        
        return {
            "success": True,
            "message": "Notification deleted successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to delete notification {notification_id} for user {current_user.id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to delete notification")




