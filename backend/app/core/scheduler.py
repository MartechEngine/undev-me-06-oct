import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, Any
from sqlalchemy.orm import Session

from app.core.database import get_db_session
from app.core.sse_manager import SSEManager
from app.services.report_scheduler_service import ReportSchedulerService
from app.services.report_template_service import ReportTemplateService

logger = logging.getLogger(__name__)

class BackgroundScheduler:
    """
    Background scheduler for automated report generation and maintenance tasks.
    Runs scheduled reports and cleanup operations without email scheduling.
    """
    
    def __init__(self, sse_manager: SSEManager):
        self.sse_manager = sse_manager
        self.running = False
        self.tasks = {}
        
    async def start(self):
        """Start the background scheduler."""
        if self.running:
            logger.warning("Scheduler is already running")
            return
            
        self.running = True
        logger.info("Starting background scheduler")
        
        # Start periodic tasks
        self.tasks['report_scheduler'] = asyncio.create_task(self._run_report_scheduler())
        self.tasks['cleanup_task'] = asyncio.create_task(self._run_cleanup_task())
        
        logger.info("Background scheduler started successfully")
    
    async def stop(self):
        """Stop the background scheduler."""
        if not self.running:
            return
            
        self.running = False
        logger.info("Stopping background scheduler")
        
        # Cancel all running tasks
        for task_name, task in self.tasks.items():
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    logger.info(f"Cancelled task: {task_name}")
        
        self.tasks.clear()
        logger.info("Background scheduler stopped")
    
    async def _run_report_scheduler(self):
        """Run the report scheduler periodically."""
        while self.running:
            try:
                # Check every 5 minutes for scheduled reports
                await asyncio.sleep(300)  # 5 minutes
                
                if not self.running:
                    break
                
                logger.debug("Checking for scheduled reports")
                
                # Get database session
                db = next(get_db_session())
                try:
                    # Create services
                    report_template_service = ReportTemplateService(db, self.sse_manager)
                    scheduler_service = ReportSchedulerService(
                        db, self.sse_manager, report_template_service
                    )
                    
                    # Check and run scheduled reports
                    await scheduler_service.check_and_run_scheduled_reports()
                    
                except Exception as e:
                    logger.error(f"Error in report scheduler: {str(e)}")
                finally:
                    db.close()
                    
            except asyncio.CancelledError:
                logger.info("Report scheduler task cancelled")
                break
            except Exception as e:
                logger.error(f"Unexpected error in report scheduler: {str(e)}")
                # Continue running even if there's an error
                await asyncio.sleep(60)  # Wait 1 minute before retrying
    
    async def _run_cleanup_task(self):
        """Run cleanup tasks periodically."""
        while self.running:
            try:
                # Run cleanup every 6 hours
                await asyncio.sleep(21600)  # 6 hours
                
                if not self.running:
                    break
                
                logger.info("Running scheduled cleanup tasks")
                
                # Get database session
                db = next(get_db_session())
                try:
                    # Create services
                    report_template_service = ReportTemplateService(db, self.sse_manager)
                    scheduler_service = ReportSchedulerService(
                        db, self.sse_manager, report_template_service
                    )
                    
                    # Run cleanup
                    await scheduler_service.cleanup_old_reports()
                    
                    logger.info("Cleanup tasks completed")
                    
                except Exception as e:
                    logger.error(f"Error in cleanup task: {str(e)}")
                finally:
                    db.close()
                    
            except asyncio.CancelledError:
                logger.info("Cleanup task cancelled")
                break
            except Exception as e:
                logger.error(f"Unexpected error in cleanup task: {str(e)}")
                # Continue running even if there's an error
                await asyncio.sleep(3600)  # Wait 1 hour before retrying
    
    async def trigger_manual_check(self):
        """Manually trigger a check for scheduled reports."""
        if not self.running:
            logger.warning("Scheduler is not running")
            return
        
        logger.info("Manual trigger for scheduled reports")
        
        db = next(get_db_session())
        try:
            report_template_service = ReportTemplateService(db, self.sse_manager)
            scheduler_service = ReportSchedulerService(
                db, self.sse_manager, report_template_service
            )
            
            await scheduler_service.check_and_run_scheduled_reports()
            
        except Exception as e:
            logger.error(f"Error in manual schedule check: {str(e)}")
            raise
        finally:
            db.close()
    
    async def trigger_manual_cleanup(self):
        """Manually trigger cleanup tasks."""
        if not self.running:
            logger.warning("Scheduler is not running")
            return
        
        logger.info("Manual trigger for cleanup tasks")
        
        db = next(get_db_session())
        try:
            report_template_service = ReportTemplateService(db, self.sse_manager)
            scheduler_service = ReportSchedulerService(
                db, self.sse_manager, report_template_service
            )
            
            await scheduler_service.cleanup_old_reports()
            
        except Exception as e:
            logger.error(f"Error in manual cleanup: {str(e)}")
            raise
        finally:
            db.close()
    
    def get_status(self) -> Dict[str, Any]:
        """Get the current status of the scheduler."""
        return {
            "running": self.running,
            "active_tasks": len([t for t in self.tasks.values() if not t.done()]),
            "task_status": {
                name: "running" if not task.done() else "completed"
                for name, task in self.tasks.items()
            }
        }

# Global scheduler instance
_scheduler_instance = None

def get_scheduler(sse_manager: SSEManager = None) -> BackgroundScheduler:
    """Get or create the global scheduler instance."""
    global _scheduler_instance
    
    if _scheduler_instance is None:
        if sse_manager is None:
            raise ValueError("SSEManager required for first scheduler initialization")
        _scheduler_instance = BackgroundScheduler(sse_manager)
    
    return _scheduler_instance

async def start_scheduler(sse_manager: SSEManager):
    """Start the global scheduler."""
    scheduler = get_scheduler(sse_manager)
    await scheduler.start()

async def stop_scheduler():
    """Stop the global scheduler."""
    global _scheduler_instance
    if _scheduler_instance:
        await _scheduler_instance.stop()
        _scheduler_instance = None




