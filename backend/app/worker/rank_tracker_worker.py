"""
Rank Tracker Worker

Celery worker for subscription fulfillment and automated rank checking.
Runs daily checks for tracked keywords with credit management and error handling.
"""

from celery import Celery
from celery.schedules import crontab
from datetime import datetime, timezone, timedelta
import logging
from typing import List
import asyncio

from app.db.session import get_db
from app.services.rank_tracker_service import RankTrackerService
from app.services.notification_service import NotificationService
from app.models.rank_tracker import TrackedKeyword
from app.models.project import Project

logger = logging.getLogger(__name__)

# Initialize Celery app (assuming it's configured elsewhere)
celery_app = Celery('rank_tracker_worker')


@celery_app.task(bind=True, max_retries=3)
def subscription_fulfillment_worker(self):
    """
    Subscription fulfillment worker that runs daily rank checks.
    
    Queries for keywords due for checking, groups by user for credit efficiency,
    performs pre-flight credit checks, and executes rank monitoring.
    """
    
    logger.info("Starting subscription fulfillment worker")
    
    try:
        # Get database session
        db = next(get_db())
        
        # Initialize services
        rank_service = RankTrackerService(db)
        notification_service = NotificationService(db)
        
        # Get all keywords due for checking
        keywords_due = asyncio.run(rank_service.get_keywords_due_for_check())
        
        if not keywords_due:
            logger.info("No keywords due for checking")
            return {"message": "No keywords due for checking", "processed": 0}
        
        logger.info(f"Found {len(keywords_due)} keywords due for checking")
        
        # Group keywords by project/user for efficient processing
        keywords_by_project = {}
        for keyword in keywords_due:
            project_id = keyword.project_id
            if project_id not in keywords_by_project:
                keywords_by_project[project_id] = []
            keywords_by_project[project_id].append(keyword)
        
        processed_count = 0
        failed_count = 0
        
        # Process each project's keywords
        for project_id, project_keywords in keywords_by_project.items():
            try:
                # Get project and user info
                project = db.query(Project).filter(Project.id == project_id).first()
                if not project:
                    logger.error(f"Project {project_id} not found")
                    continue
                
                user_id = project.user_id
                
                # Calculate total credits needed for this project
                total_credits_needed = sum(kw.cost_per_check for kw in project_keywords)
                
                # Pre-flight credit check
                credit_service = rank_service.credit_service
                has_credits = asyncio.run(credit_service.check_sufficient_credits(user_id, total_credits_needed))
                
                if not has_credits:
                    # Send notification about insufficient credits
                    asyncio.run(notification_service.create_notification(
                        user_id=user_id,
                        notification_type="warning",
                        title="Rank Tracking Paused - Insufficient Credits",
                        content=f"Rank tracking for {len(project_keywords)} keywords in project '{project.name}' has been paused due to insufficient credits. {total_credits_needed} credits needed.",
                        metadata={
                            "project_id": project_id,
                            "keywords_count": len(project_keywords),
                            "credits_needed": total_credits_needed
                        }
                    ))
                    
                    # Pause all keywords for this project
                    for keyword in project_keywords:
                        keyword.status = "paused"
                        keyword.next_check = None
                    
                    db.commit()
                    logger.warning(f"Paused {len(project_keywords)} keywords for project {project_id} due to insufficient credits")
                    continue
                
                # Process each keyword
                successful_checks = 0
                for keyword in project_keywords:
                    try:
                        result = asyncio.run(rank_service._perform_rank_check(keyword, user_id))
                        
                        if result.get("success"):
                            successful_checks += 1
                            processed_count += 1
                            
                            # Send notification for significant position changes
                            position_change = result.get("position_change")
                            if position_change and abs(position_change) >= 5:
                                change_type = "improved" if position_change > 0 else "declined"
                                asyncio.run(notification_service.create_notification(
                                    user_id=user_id,
                                    notification_type="rank_change",
                                    title=f"Ranking Alert: {keyword.keyword}",
                                    content=f"Keyword '{keyword.keyword}' has {change_type} by {abs(position_change)} positions to #{result.get('position')}",
                                    project_id=project_id,
                                    metadata={
                                        "keyword_id": keyword.id,
                                        "keyword": keyword.keyword,
                                        "position": result.get("position"),
                                        "position_change": position_change,
                                        "project_id": project_id
                                    }
                                ))
                        else:
                            failed_count += 1
                            logger.error(f"Rank check failed for keyword {keyword.keyword}: {result.get('error')}")
                    
                    except Exception as e:
                        failed_count += 1
                        logger.error(f"Error processing keyword {keyword.keyword}: {str(e)}")
                
                logger.info(f"Processed {successful_checks}/{len(project_keywords)} keywords for project {project_id}")
                
            except Exception as e:
                logger.error(f"Error processing project {project_id}: {str(e)}")
                failed_count += len(project_keywords)
        
        # Final summary
        result = {
            "message": "Subscription fulfillment completed",
            "total_keywords": len(keywords_due),
            "processed": processed_count,
            "failed": failed_count,
            "projects_processed": len(keywords_by_project)
        }
        
        logger.info(f"Subscription fulfillment completed: {result}")
        return result
        
    except Exception as e:
        logger.error(f"Subscription fulfillment worker failed: {str(e)}")
        
        # Retry with exponential backoff
        raise self.retry(countdown=60 * (2 ** self.request.retries))


@celery_app.task(bind=True)
def check_single_keyword(self, keyword_id: int, user_id: int):
    """
    Task to check a single keyword on-demand.
    
    Used for manual refresh requests and immediate checks.
    """
    
    logger.info(f"Starting single keyword check for keyword {keyword_id}")
    
    try:
        # Get database session
        db = next(get_db())
        
        # Initialize service
        rank_service = RankTrackerService(db)
        
        # Get the tracked keyword
        keyword = db.query(TrackedKeyword).filter(TrackedKeyword.id == keyword_id).first()
        if not keyword:
            return {"error": "Keyword not found", "keyword_id": keyword_id}
        
        # Perform rank check
        result = asyncio.run(rank_service._perform_rank_check(keyword, user_id))
        
        if result.get("success"):
            logger.info(f"Single keyword check completed for {keyword.keyword}")
            return {
                "message": "Keyword check completed successfully",
                "keyword_id": keyword_id,
                "keyword": keyword.keyword,
                "position": result.get("position"),
                "position_change": result.get("position_change"),
                "cost": result.get("cost")
            }
        else:
            logger.error(f"Single keyword check failed for {keyword.keyword}: {result.get('error')}")
            return {
                "error": "Keyword check failed",
                "keyword_id": keyword_id,
                "details": result.get("error")
            }
    
    except Exception as e:
        logger.error(f"Single keyword check task failed: {str(e)}")
        return {"error": str(e), "keyword_id": keyword_id}


@celery_app.task(bind=True)
def bulk_keyword_check(self, keyword_ids: List[int], user_id: int):
    """
    Task to check multiple keywords in bulk.
    
    More efficient than individual checks for large batches.
    """
    
    logger.info(f"Starting bulk keyword check for {len(keyword_ids)} keywords")
    
    try:
        # Get database session
        db = next(get_db())
        
        # Initialize service
        rank_service = RankTrackerService(db)
        
        results = []
        successful = 0
        failed = 0
        
        for keyword_id in keyword_ids:
            try:
                # Get the tracked keyword
                keyword = db.query(TrackedKeyword).filter(TrackedKeyword.id == keyword_id).first()
                if not keyword:
                    results.append({"keyword_id": keyword_id, "error": "Keyword not found"})
                    failed += 1
                    continue
                
                # Perform rank check
                result = asyncio.run(rank_service._perform_rank_check(keyword, user_id))
                
                if result.get("success"):
                    results.append({
                        "keyword_id": keyword_id,
                        "keyword": keyword.keyword,
                        "position": result.get("position"),
                        "position_change": result.get("position_change"),
                        "success": True
                    })
                    successful += 1
                else:
                    results.append({
                        "keyword_id": keyword_id,
                        "error": result.get("error"),
                        "success": False
                    })
                    failed += 1
            
            except Exception as e:
                results.append({
                    "keyword_id": keyword_id,
                    "error": str(e),
                    "success": False
                })
                failed += 1
        
        summary = {
            "message": "Bulk keyword check completed",
            "total": len(keyword_ids),
            "successful": successful,
            "failed": failed,
            "results": results
        }
        
        logger.info(f"Bulk keyword check completed: {successful}/{len(keyword_ids)} successful")
        return summary
    
    except Exception as e:
        logger.error(f"Bulk keyword check task failed: {str(e)}")
        return {"error": str(e), "keyword_ids": keyword_ids}


@celery_app.task
def cleanup_old_ranking_data():
    """
    Cleanup task to remove old ranking data beyond retention period.
    
    Runs weekly to maintain database performance and comply with data retention policies.
    """
    
    logger.info("Starting ranking data cleanup")
    
    try:
        # Get database session
        db = next(get_db())
        
        # Delete ranking history older than 1 year
        retention_date = datetime.now(timezone.utc) - timedelta(days=365)
        
        from app.models.rank_tracker import RankingHistory
        deleted_count = db.query(RankingHistory).filter(
            RankingHistory.check_date < retention_date
        ).delete()
        
        db.commit()
        
        logger.info(f"Cleaned up {deleted_count} old ranking records")
        return {"message": "Ranking data cleanup completed", "deleted_records": deleted_count}
    
    except Exception as e:
        logger.error(f"Ranking data cleanup failed: {str(e)}")
        return {"error": str(e)}


# Schedule the subscription fulfillment worker to run daily
@celery_app.on_after_configure.connect
def setup_periodic_tasks(sender, **kwargs):
    """Setup periodic tasks for rank tracking."""
    
    # Run subscription fulfillment every day at 2 AM UTC
    sender.add_periodic_task(
        crontab(hour=2, minute=0),
        subscription_fulfillment_worker.s(),
        name='daily-rank-tracking'
    )
    
    # Run cleanup every Sunday at 3 AM UTC
    sender.add_periodic_task(
        crontab(hour=3, minute=0, day_of_week=0),
        cleanup_old_ranking_data.s(),
        name='weekly-ranking-cleanup'
    )




