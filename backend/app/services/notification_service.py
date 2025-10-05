"""
Notification Service for persistent notification management.
Handles creation, retrieval, and management of user notifications.
"""

from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_, or_

from app.db.session import get_db
from app.models.notification import Notification
from app.core.sse_manager import sse_manager, SSEEventType
from app.core.logging import get_logger

logger = get_logger(__name__)


class NotificationService:
    """Service for managing persistent notifications."""
    
    def __init__(self, db: Session = None):
        self.db = db or next(get_db())
    
    async def create_notification(
        self,
        user_id: int,
        notification_type: str,
        title: str,
        content: str,
        project_id: Optional[int] = None,
        link_url: Optional[str] = None,
        priority: str = "normal",
        metadata: Optional[Dict[str, Any]] = None,
        expires_at: Optional[datetime] = None
    ) -> Notification:
        """
        Create a new notification and optionally send real-time update.
        
        Args:
            user_id: Target user ID
            notification_type: Type of notification (scan_complete, credit_low, etc.)
            title: Notification title
            content: Notification content
            project_id: Optional project ID for project-specific notifications
            link_url: Optional action URL
            priority: Priority level (low, normal, high, urgent)
            metadata: Additional context data
            expires_at: Optional expiration time
        
        Returns:
            Created notification object
        """
        try:
            # Create notification record
            notification = Notification(
                user_id=user_id,
                project_id=project_id,
                type=notification_type,
                title=title,
                content=content,
                link_url=link_url,
                priority=priority,
                metadata_=metadata or {},
                expires_at=expires_at
            )
            
            self.db.add(notification)
            self.db.commit()
            self.db.refresh(notification)
            
            # Send real-time notification via SSE
            await self._send_sse_notification(notification)
            
            logger.info(f"Created notification {notification.id} for user {user_id}")
            return notification
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to create notification: {str(e)}")
            raise
    
    def get_user_notifications(
        self,
        user_id: int,
        project_id: Optional[int] = None,
        unread_only: bool = False,
        limit: int = 50,
        offset: int = 0
    ) -> List[Notification]:
        """
        Get notifications for a user.
        
        Args:
            user_id: User ID
            project_id: Optional project filter
            unread_only: Only return unread notifications
            limit: Maximum number of notifications
            offset: Pagination offset
        
        Returns:
            List of notifications
        """
        query = self.db.query(Notification).filter(
            Notification.user_id == user_id
        )
        
        # Filter by project if specified
        if project_id is not None:
            query = query.filter(
                and_(
                    Notification.project_id == project_id,
                    Notification.project_id.isnot(None)
                )
            )
        
        # Filter by read status
        if unread_only:
            query = query.filter(Notification.is_read == False)
        
        # Filter out expired notifications
        query = query.filter(
            or_(
                Notification.expires_at.is_(None),
                Notification.expires_at > datetime.utcnow()
            )
        )
        
        # Order by creation time (newest first)
        query = query.order_by(desc(Notification.created_at))
        
        # Apply pagination
        notifications = query.offset(offset).limit(limit).all()
        
        return notifications
    
    def get_unread_count(self, user_id: int, project_id: Optional[int] = None) -> int:
        """
        Get count of unread notifications for a user.
        
        Args:
            user_id: User ID
            project_id: Optional project filter
        
        Returns:
            Count of unread notifications
        """
        query = self.db.query(Notification).filter(
            and_(
                Notification.user_id == user_id,
                Notification.is_read == False
            )
        )
        
        if project_id is not None:
            query = query.filter(Notification.project_id == project_id)
        
        # Filter out expired notifications
        query = query.filter(
            or_(
                Notification.expires_at.is_(None),
                Notification.expires_at > datetime.utcnow()
            )
        )
        
        return query.count()
    
    async def mark_as_read(
        self,
        notification_ids: List[int],
        user_id: int
    ) -> int:
        """
        Mark notifications as read.
        
        Args:
            notification_ids: List of notification IDs to mark as read
            user_id: User ID for security check
        
        Returns:
            Number of notifications marked as read
        """
        try:
            updated_count = self.db.query(Notification).filter(
                and_(
                    Notification.id.in_(notification_ids),
                    Notification.user_id == user_id,
                    Notification.is_read == False
                )
            ).update(
                {"is_read": True},
                synchronize_session=False
            )
            
            self.db.commit()
            
            # Send SSE update for unread count
            if updated_count > 0:
                await self._send_unread_count_update(user_id)
            
            logger.info(f"Marked {updated_count} notifications as read for user {user_id}")
            return updated_count
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to mark notifications as read: {str(e)}")
            raise
    
    async def mark_all_read(self, user_id: int, project_id: Optional[int] = None) -> int:
        """
        Mark all notifications as read for a user.
        
        Args:
            user_id: User ID
            project_id: Optional project filter
        
        Returns:
            Number of notifications marked as read
        """
        try:
            query = self.db.query(Notification).filter(
                and_(
                    Notification.user_id == user_id,
                    Notification.is_read == False
                )
            )
            
            if project_id is not None:
                query = query.filter(Notification.project_id == project_id)
            
            updated_count = query.update(
                {"is_read": True},
                synchronize_session=False
            )
            
            self.db.commit()
            
            # Send SSE update for unread count
            if updated_count > 0:
                await self._send_unread_count_update(user_id)
            
            logger.info(f"Marked all ({updated_count}) notifications as read for user {user_id}")
            return updated_count
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to mark all notifications as read: {str(e)}")
            raise
    
    def cleanup_expired_notifications(self) -> int:
        """
        Remove expired notifications from the database.
        Should be called periodically by a cleanup job.
        
        Returns:
            Number of notifications cleaned up
        """
        try:
            deleted_count = self.db.query(Notification).filter(
                and_(
                    Notification.expires_at.isnot(None),
                    Notification.expires_at <= datetime.utcnow()
                )
            ).delete(synchronize_session=False)
            
            self.db.commit()
            
            if deleted_count > 0:
                logger.info(f"Cleaned up {deleted_count} expired notifications")
            
            return deleted_count
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to cleanup expired notifications: {str(e)}")
            raise
    
    async def _send_sse_notification(self, notification: Notification):
        """Send real-time notification via SSE."""
        try:
            # Publish typed notification event (user-scoped)
            await sse_manager.publish_event_to_user(
                user_id=notification.user_id,
                event_type=SSEEventType.NOTIFICATION_NEW,
                data={
                    "id": notification.id,
                    "notification_type": notification.type,
                    "title": notification.title,
                    "content": notification.content,
                    "priority": notification.priority,
                    "link_url": notification.link_url,
                    "expires_at": notification.expires_at.isoformat() if notification.expires_at else None,
                    "project_id": notification.project_id,
                },
            )
            
        except Exception as e:
            logger.error(f"Failed to send SSE notification: {str(e)}")
    
    async def _send_unread_count_update(self, user_id: int):
        """Send updated unread count via SSE."""
        try:
            unread_count = self.get_unread_count(user_id)
            await sse_manager.publish_event_to_user(
                user_id=user_id,
                event_type=SSEEventType.NOTIFICATION_READ,
                data={"unread_count": unread_count},
            )
            
        except Exception as e:
            logger.error(f"Failed to send unread count update: {str(e)}")


# Convenience functions for common notification types
async def notify_scan_complete(
    user_id: int,
    project_id: int,
    scan_id: str,
    dcs_score: float,
    db: Session = None
):
    """Create a scan completion notification."""
    service = NotificationService(db)
    
    await service.create_notification(
        user_id=user_id,
        project_id=project_id,
        notification_type="scan_complete",
        title="Site Audit Complete",
        content=f"Your site audit is complete with a DCS score of {dcs_score:.1f}",
        link_url=f"/app/{project_id}/seo/site-audit",
        metadata={"scan_id": scan_id, "dcs_score": dcs_score}
    )


async def notify_credit_low(
    user_id: int,
    current_balance: int,
    threshold: int = 100,
    db: Session = None
):
    """Create a low credit balance notification."""
    service = NotificationService(db)
    
    priority = "urgent" if current_balance < 10 else "high"
    
    await service.create_notification(
        user_id=user_id,
        notification_type="credit_low",
        title="Credit Balance Low",
        content=f"You have {current_balance} credits remaining. Top up to continue using premium features.",
        link_url="/settings/billing",
        priority=priority,
        metadata={"current_balance": current_balance, "threshold": threshold}
    )


async def notify_rank_change(
    user_id: int,
    project_id: int,
    keyword: str,
    old_position: int,
    new_position: int,
    db: Session = None
):
    """Create a ranking change notification."""
    service = NotificationService(db)
    
    change = new_position - old_position
    direction = "improved" if change < 0 else "dropped"
    
    await service.create_notification(
        user_id=user_id,
        project_id=project_id,
        notification_type="rank_change",
        title=f"Ranking Update: {keyword}",
        content=f"'{keyword}' {direction} from position {old_position} to {new_position}",
        link_url=f"/app/{project_id}/seo/rank-tracking",
        metadata={
            "keyword": keyword,
            "old_position": old_position,
            "new_position": new_position,
            "change": change
        }
    )




