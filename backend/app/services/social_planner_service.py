from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from calendar import monthrange
import logging

from app.models.social import (
    SocialCampaign, SocialPost, SocialCalendarEvent, CreativePreset,
    SocialAsset, ContentGenerationJob, SocialPlatform, ContentType
)
from app.schemas.social import (
    SocialCampaignCreate, SocialCampaignUpdate, SocialCalendarEventCreate,
    SocialPlannerCalendarView, SocialPlannerSuggestion, SocialPlannerAutoFill
)
from app.core.sse_manager import SSEManager

logger = logging.getLogger(__name__)

class SocialPlannerService:
    """
    Enhanced Social Planner Service for content planning and calendar management.
    Based on sitemap.md requirements - NO social platform connections or publishing,
    only content planning, generation, and export for manual posting.
    """
    
    def __init__(self, db: Session, sse_manager: SSEManager):
        self.db = db
        self.sse_manager = sse_manager

    def get_campaign(self, campaign_id: int) -> Optional[SocialCampaign]:
        return self.db.query(SocialCampaign).filter(SocialCampaign.id == campaign_id).first()

    def get_social_calendar(self, project_id: int, calendar_view: SocialPlannerCalendarView) -> Dict[str, Any]:
        """Get enhanced social calendar with posts, campaigns, and events."""
        start_date = calendar_view.start_date
        end_date = calendar_view.end_date
        
        # Get posts within date range
        posts_query = self.db.query(SocialPost).filter(
            SocialPost.project_id == project_id,
            SocialPost.scheduled_date >= start_date,
            SocialPost.scheduled_date <= end_date
        )
        
        # Filter by platforms if specified
        if calendar_view.platforms:
            posts_query = posts_query.filter(SocialPost.platform.in_(calendar_view.platforms))
        
        posts = posts_query.order_by(SocialPost.scheduled_date).all()
        
        # Get campaigns within date range
        campaigns_query = self.db.query(SocialCampaign).filter(
            SocialCampaign.project_id == project_id,
            SocialCampaign.start_date <= end_date,
            SocialCampaign.end_date >= start_date
        )
        
        # Filter by specific campaigns if specified
        if calendar_view.campaigns:
            campaigns_query = campaigns_query.filter(SocialCampaign.id.in_(calendar_view.campaigns))
        
        campaigns = campaigns_query.all()
        
        # Get calendar events
        events = self.db.query(SocialCalendarEvent).filter(
            SocialCalendarEvent.project_id == project_id,
            SocialCalendarEvent.start_date >= start_date,
            SocialCalendarEvent.start_date <= end_date
        ).order_by(SocialCalendarEvent.start_date).all()
        
        # Get content generation jobs for progress tracking
        generation_jobs = self.db.query(ContentGenerationJob).filter(
            ContentGenerationJob.project_id == project_id,
            ContentGenerationJob.created_at >= start_date,
            ContentGenerationJob.created_at <= end_date
        ).all()
        
        return {
            "posts": posts,
            "campaigns": campaigns,
            "events": events,
            "generation_jobs": generation_jobs,
            "view_type": calendar_view.view_type,
            "date_range": {
                "start": start_date,
                "end": end_date
            }
        }

    def create_campaign(self, project_id: int, campaign_in: SocialCampaignCreate) -> SocialCampaign:
        db_campaign = SocialCampaign(**campaign_in.dict(), project_id=project_id)
        self.db.add(db_campaign)
        self.db.commit()
        self.db.refresh(db_campaign)

        self._generate_campaign_schedule(db_campaign)
        return db_campaign

    def _generate_campaign_schedule(self, campaign: SocialCampaign):
        """Generate optimized posting schedule for campaign."""
        current_date = campaign.start_date
        interval_days = self._calculate_posting_interval(campaign.posting_frequency)
        
        # Get optimal posting times if configured
        optimal_times = campaign.posting_times or {}
        
        post_slots = []
        while current_date <= campaign.end_date:
            for platform in campaign.target_platforms:
                # Use optimal posting time for platform if available
                posting_time = optimal_times.get(platform, {"hour": 9, "minute": 0})
                scheduled_datetime = current_date.replace(
                    hour=posting_time.get("hour", 9),
                    minute=posting_time.get("minute", 0),
                    second=0,
                    microsecond=0
                )
                
                # Cycle through content types if multiple specified
                content_types = campaign.content_types or ["text_post"]
                content_type = content_types[len(post_slots) % len(content_types)]
                
                post_slots.append(
                    SocialPost(
                        campaign_id=campaign.id,
                        project_id=campaign.project_id,
                        platform=SocialPlatform(platform),
                        content_type=ContentType(content_type),
                        scheduled_date=scheduled_datetime,
                        status="planned",
                        timezone=campaign.posting_times.get("timezone", "UTC") if campaign.posting_times else "UTC"
                    )
                )
            current_date += timedelta(days=interval_days)
        
        if post_slots:
            self.db.add_all(post_slots)
            campaign.total_posts_planned = len(post_slots)
            self.db.commit()
            
            logger.info(f"Generated {len(post_slots)} post slots for campaign {campaign.id}")

    # Calendar Event Management
    def create_calendar_event(self, project_id: int, event_data: SocialCalendarEventCreate) -> SocialCalendarEvent:
        """Create a new calendar event."""
        db_event = SocialCalendarEvent(
            project_id=project_id,
            **event_data.dict()
        )
        self.db.add(db_event)
        self.db.commit()
        self.db.refresh(db_event)
        
        logger.info(f"Created calendar event {db_event.id} for project {project_id}")
        return db_event
    
    def get_calendar_events(self, project_id: int, start_date: datetime, end_date: datetime) -> List[SocialCalendarEvent]:
        """Get calendar events within date range."""
        return self.db.query(SocialCalendarEvent).filter(
            SocialCalendarEvent.project_id == project_id,
            SocialCalendarEvent.start_date >= start_date,
            SocialCalendarEvent.start_date <= end_date
        ).order_by(SocialCalendarEvent.start_date).all()
    
    # AI-Powered Content Suggestions
    def get_content_suggestions(self, project_id: int, start_date: datetime, 
                               end_date: datetime, platforms: List[SocialPlatform]) -> List[SocialPlannerSuggestion]:
        """Generate AI-powered content suggestions for empty calendar slots."""
        # Get existing posts to avoid conflicts
        existing_posts = self.db.query(SocialPost).filter(
            SocialPost.project_id == project_id,
            SocialPost.scheduled_date >= start_date,
            SocialPost.scheduled_date <= end_date
        ).all()
        
        existing_slots = {(post.scheduled_date.date(), post.platform) for post in existing_posts}
        
        suggestions = []
        current_date = start_date
        
        while current_date <= end_date:
            for platform in platforms:
                slot_key = (current_date.date(), platform)
                
                if slot_key not in existing_slots:
                    # Generate AI suggestion for this slot
                    suggestion = self._generate_content_suggestion(project_id, current_date, platform)
                    if suggestion:
                        suggestions.append(suggestion)
            
            current_date += timedelta(days=1)
        
        return suggestions[:20]  # Limit to 20 suggestions
    
    def _generate_content_suggestion(self, project_id: int, date: datetime, platform: SocialPlatform) -> Optional[SocialPlannerSuggestion]:
        """Generate a single content suggestion using AI."""
        # Get recent successful posts for context
        recent_posts = self.db.query(SocialPost).filter(
            SocialPost.project_id == project_id,
            SocialPost.platform == platform,
            SocialPost.status == "published"
        ).order_by(SocialPost.published_date.desc()).limit(5).all()
        
        # Simulate AI content suggestion based on platform and date
        platform_suggestions = {
            SocialPlatform.linkedin: {
                "content_type": ContentType.text_post,
                "copy": "Share a professional insight or industry trend",
                "hashtags": ["#LinkedIn", "#Professional", "#Industry"],
                "reasoning": "LinkedIn performs well with professional insights on weekdays"
            },
            SocialPlatform.instagram: {
                "content_type": ContentType.image_post,
                "copy": "Behind-the-scenes content or visual storytelling",
                "hashtags": ["#Instagram", "#Visual", "#BehindTheScenes"],
                "reasoning": "Instagram favors visual content with engaging captions"
            },
            SocialPlatform.twitter: {
                "content_type": ContentType.text_post,
                "copy": "Quick tip or thought-provoking question",
                "hashtags": ["#Twitter", "#QuickTip", "#Engagement"],
                "reasoning": "Twitter works well for concise, engaging content"
            }
        }
        
        suggestion_data = platform_suggestions.get(platform)
        if not suggestion_data:
            return None
        
        return SocialPlannerSuggestion(
            suggested_date=date,
            platform=platform,
            content_type=suggestion_data["content_type"],
            suggested_copy=suggestion_data["copy"],
            hashtags=suggestion_data["hashtags"],
            reasoning=suggestion_data["reasoning"],
            confidence_score=0.8  # Simulated confidence
        )
    
    # Auto-Fill Calendar
    async def auto_fill_calendar(self, project_id: int, auto_fill_request: SocialPlannerAutoFill) -> Dict[str, Any]:
        """Auto-fill calendar with AI-generated content suggestions."""
        created_posts = []
        
        if auto_fill_request.use_ai_suggestions:
            suggestions = self.get_content_suggestions(
                project_id,
                auto_fill_request.start_date,
                auto_fill_request.end_date,
                auto_fill_request.platforms
            )
            
            # Create posts from suggestions
            for suggestion in suggestions:
                if suggestion.platform in auto_fill_request.platforms:
                    post = SocialPost(
                        project_id=project_id,
                        campaign_id=auto_fill_request.campaign_id,
                        platform=suggestion.platform,
                        content_type=suggestion.content_type,
                        scheduled_date=suggestion.suggested_date,
                        post_copy=suggestion.suggested_copy,
                        hashtags=suggestion.hashtags,
                        ai_generated_idea={
                            "reasoning": suggestion.reasoning,
                            "confidence_score": suggestion.confidence_score
                        },
                        status="draft"  # Created as drafts for review
                    )
                    created_posts.append(post)
        
        if created_posts:
            self.db.add_all(created_posts)
            self.db.commit()
            
            # Emit SSE event for real-time updates
            await self.sse_manager.emit_event(
                f"project_{project_id}",
                "CALENDAR_AUTO_FILLED",
                {
                    "posts_created": len(created_posts),
                    "date_range": {
                        "start": auto_fill_request.start_date.isoformat(),
                        "end": auto_fill_request.end_date.isoformat()
                    }
                },
                privacy_level="internal"
            )
        
        logger.info(f"Auto-filled calendar with {len(created_posts)} posts for project {project_id}")
        
        return {
            "posts_created": len(created_posts),
            "posts": created_posts,
            "message": f"Successfully created {len(created_posts)} content suggestions"
        }
    
    # Content Planning Analytics
    def get_planning_analytics(self, project_id: int, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Get analytics for content planning performance."""
        posts = self.db.query(SocialPost).filter(
            SocialPost.project_id == project_id,
            SocialPost.scheduled_date >= start_date,
            SocialPost.scheduled_date <= end_date
        ).all()
        
        # Calculate metrics
        total_posts = len(posts)
        posts_by_platform = {}
        posts_by_status = {}
        posts_by_content_type = {}
        
        for post in posts:
            # Platform distribution
            platform = post.platform.value
            posts_by_platform[platform] = posts_by_platform.get(platform, 0) + 1
            
            # Status distribution
            status = post.status.value
            posts_by_status[status] = posts_by_status.get(status, 0) + 1
            
            # Content type distribution
            content_type = post.content_type.value
            posts_by_content_type[content_type] = posts_by_content_type.get(content_type, 0) + 1
        
        # Get generation jobs stats
        generation_jobs = self.db.query(ContentGenerationJob).filter(
            ContentGenerationJob.project_id == project_id,
            ContentGenerationJob.created_at >= start_date,
            ContentGenerationJob.created_at <= end_date
        ).all()
        
        completed_generations = sum(1 for job in generation_jobs if job.status == "completed")
        total_credits_used = sum(job.actual_credits_used or 0 for job in generation_jobs)
        
        return {
            "total_posts": total_posts,
            "posts_by_platform": posts_by_platform,
            "posts_by_status": posts_by_status,
            "posts_by_content_type": posts_by_content_type,
            "generation_stats": {
                "total_jobs": len(generation_jobs),
                "completed_jobs": completed_generations,
                "total_credits_used": total_credits_used
            },
            "date_range": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat()
            }
        }
    
    # Utility Methods
    def _calculate_posting_interval(self, frequency: str) -> int:
        """Calculate posting interval in days based on frequency."""
        intervals = {
            "daily": 1,
            "every_2_days": 2,
            "every_3_days": 3,
            "weekly": 7,
            "bi_weekly": 14,
            "monthly": 30
        }
        return intervals.get(frequency, 7)  # Default to weekly
    
    def get_optimal_posting_times(self, project_id: int, platform: SocialPlatform) -> Dict[str, int]:
        """Get optimal posting times for a platform based on historical performance."""
        # Simplified optimal times - in production, this would analyze historical data
        optimal_times = {
            SocialPlatform.linkedin: {"hour": 9, "minute": 0},  # 9 AM for professional content
            SocialPlatform.instagram: {"hour": 11, "minute": 0},  # 11 AM for visual content
            SocialPlatform.twitter: {"hour": 12, "minute": 0},  # 12 PM for quick engagement
            SocialPlatform.facebook: {"hour": 15, "minute": 0},  # 3 PM for broader reach
        }
        
        return optimal_times.get(platform, {"hour": 10, "minute": 0})




