from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import logging
import asyncio

from app.models.reporting import (
    ReportSchedule, Report, ReportTemplate, ReportGenerationJob,
    ScheduleFrequency, ReportStatus
)
from app.schemas.reporting import (
    ReportScheduleCreate, ReportScheduleUpdate, ReportGenerationRequest
)
from app.services.report_template_service import ReportTemplateService
from app.core.sse_manager import SSEManager

logger = logging.getLogger(__name__)

class ReportSchedulerService:
    """
    Report Scheduler Service for automated report generation.
    Based on sitemap.md requirements - NO email scheduling, only frequency 
    configuration and stakeholder versions with automated delivery.
    """
    
    def __init__(self, db: Session, sse_manager: SSEManager, 
                 report_template_service: ReportTemplateService):
        self.db = db
        self.sse_manager = sse_manager
        self.report_template_service = report_template_service

    # Schedule Management
    def create_schedule(self, project_id: int, schedule_data: ReportScheduleCreate) -> ReportSchedule:
        """Create a new report schedule."""
        # Validate template exists
        template = self.db.query(ReportTemplate).filter(
            ReportTemplate.id == schedule_data.template_id,
            (ReportTemplate.project_id == project_id) | (ReportTemplate.is_global == True)
        ).first()
        
        if not template:
            raise ValueError(f"Template {schedule_data.template_id} not found")
        
        # Calculate next run time
        next_run = self._calculate_next_run_time(
            schedule_data.frequency,
            schedule_data.day_of_week,
            schedule_data.day_of_month,
            schedule_data.hour,
            schedule_data.minute,
            schedule_data.timezone
        )
        
        db_schedule = ReportSchedule(
            project_id=project_id,
            next_run_at=next_run,
            **schedule_data.dict()
        )
        
        self.db.add(db_schedule)
        self.db.commit()
        self.db.refresh(db_schedule)
        
        logger.info(f"Created report schedule {db_schedule.id} for project {project_id}")
        return db_schedule

    def get_schedules(self, project_id: int, is_active: Optional[bool] = None) -> List[ReportSchedule]:
        """Get report schedules for a project."""
        query = self.db.query(ReportSchedule).filter(ReportSchedule.project_id == project_id)
        
        if is_active is not None:
            query = query.filter(ReportSchedule.is_active == is_active)
        
        return query.order_by(ReportSchedule.next_run_at).all()

    def update_schedule(self, schedule_id: int, project_id: int, 
                       schedule_data: ReportScheduleUpdate) -> Optional[ReportSchedule]:
        """Update an existing report schedule."""
        db_schedule = self.db.query(ReportSchedule).filter(
            ReportSchedule.id == schedule_id,
            ReportSchedule.project_id == project_id
        ).first()
        
        if not db_schedule:
            return None
        
        # Update fields
        update_data = schedule_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_schedule, field, value)
        
        # Recalculate next run time if timing fields changed
        timing_fields = ['frequency', 'day_of_week', 'day_of_month', 'hour', 'minute', 'timezone']
        if any(field in update_data for field in timing_fields):
            db_schedule.next_run_at = self._calculate_next_run_time(
                db_schedule.frequency,
                db_schedule.day_of_week,
                db_schedule.day_of_month,
                db_schedule.hour,
                db_schedule.minute,
                db_schedule.timezone
            )
        
        self.db.commit()
        self.db.refresh(db_schedule)
        return db_schedule

    def delete_schedule(self, schedule_id: int, project_id: int) -> bool:
        """Delete a report schedule."""
        db_schedule = self.db.query(ReportSchedule).filter(
            ReportSchedule.id == schedule_id,
            ReportSchedule.project_id == project_id
        ).first()
        
        if not db_schedule:
            return False
        
        self.db.delete(db_schedule)
        self.db.commit()
        
        logger.info(f"Deleted report schedule {schedule_id}")
        return True

    # Schedule Execution
    async def check_and_run_scheduled_reports(self):
        """Check for scheduled reports that need to run and execute them."""
        now = datetime.utcnow()
        
        # Get schedules that are due to run
        due_schedules = self.db.query(ReportSchedule).filter(
            ReportSchedule.is_active == True,
            ReportSchedule.next_run_at <= now
        ).all()
        
        for schedule in due_schedules:
            try:
                await self._execute_scheduled_report(schedule)
            except Exception as e:
                logger.error(f"Failed to execute scheduled report {schedule.id}: {str(e)}")
                schedule.failure_count += 1
                self.db.commit()

    async def _execute_scheduled_report(self, schedule: ReportSchedule):
        """Execute a single scheduled report."""
        logger.info(f"Executing scheduled report {schedule.id}: {schedule.name}")
        
        # Calculate date range for the report
        date_range = self._calculate_auto_date_range(schedule.frequency)
        
        # Create report generation request
        request = ReportGenerationRequest(
            template_id=schedule.template_id,
            name=f"{schedule.name} - {datetime.now().strftime('%Y-%m-%d')}",
            description=f"Automatically generated report from schedule: {schedule.name}",
            date_range_start=date_range["start"],
            date_range_end=date_range["end"],
            parameters=schedule.parameters or {},
            output_formats=schedule.output_formats,
            generate_stakeholder_version=schedule.generate_stakeholder_version,
            evidence_artifacts=[],
            include_blog_evidence=False
        )
        
        try:
            # Generate the report
            response = await self.report_template_service.generate_report(
                schedule.project_id, 
                request
            )
            
            # Update schedule tracking
            schedule.last_run_at = datetime.utcnow()
            schedule.run_count += 1
            schedule.next_run_at = self._calculate_next_run_time(
                schedule.frequency,
                schedule.day_of_week,
                schedule.day_of_month,
                schedule.hour,
                schedule.minute,
                schedule.timezone
            )
            
            self.db.commit()
            
            # Emit SSE event
            await self.sse_manager.emit_event(
                f"project_{schedule.project_id}",
                "SCHEDULED_REPORT_STARTED",
                {
                    "schedule_id": schedule.id,
                    "schedule_name": schedule.name,
                    "report_id": response.report_id,
                    "job_id": response.job_id
                },
                privacy_level="internal"
            )
            
            logger.info(f"Successfully started scheduled report {schedule.id}, report ID: {response.report_id}")
            
        except Exception as e:
            logger.error(f"Failed to generate scheduled report {schedule.id}: {str(e)}")
            schedule.failure_count += 1
            
            # Still update next run time to prevent getting stuck
            schedule.next_run_at = self._calculate_next_run_time(
                schedule.frequency,
                schedule.day_of_week,
                schedule.day_of_month,
                schedule.hour,
                schedule.minute,
                schedule.timezone
            )
            
            self.db.commit()
            
            # Emit failure event
            await self.sse_manager.emit_event(
                f"project_{schedule.project_id}",
                "SCHEDULED_REPORT_FAILED",
                {
                    "schedule_id": schedule.id,
                    "schedule_name": schedule.name,
                    "error": str(e)
                },
                privacy_level="internal"
            )

    def _calculate_next_run_time(self, frequency: ScheduleFrequency, 
                                day_of_week: Optional[int], day_of_month: Optional[int],
                                hour: int, minute: int, timezone: str) -> datetime:
        """Calculate the next run time for a schedule."""
        now = datetime.utcnow()
        
        if frequency == ScheduleFrequency.daily:
            # Daily: run every day at specified time
            next_run = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if next_run <= now:
                next_run += timedelta(days=1)
        
        elif frequency == ScheduleFrequency.weekly:
            # Weekly: run on specified day of week
            if day_of_week is None:
                day_of_week = 1  # Default to Monday
            
            days_ahead = day_of_week - now.weekday()
            if days_ahead <= 0:  # Target day already happened this week
                days_ahead += 7
            
            next_run = now + timedelta(days=days_ahead)
            next_run = next_run.replace(hour=hour, minute=minute, second=0, microsecond=0)
        
        elif frequency == ScheduleFrequency.monthly:
            # Monthly: run on specified day of month
            if day_of_month is None:
                day_of_month = 1  # Default to 1st of month
            
            # Start with current month
            next_run = now.replace(day=day_of_month, hour=hour, minute=minute, second=0, microsecond=0)
            
            # If the day has already passed this month, move to next month
            if next_run <= now:
                if now.month == 12:
                    next_run = next_run.replace(year=now.year + 1, month=1)
                else:
                    next_run = next_run.replace(month=now.month + 1)
        
        elif frequency == ScheduleFrequency.quarterly:
            # Quarterly: run every 3 months on specified day
            if day_of_month is None:
                day_of_month = 1
            
            # Find next quarter
            current_quarter = (now.month - 1) // 3
            next_quarter_month = (current_quarter + 1) * 3 + 1
            
            if next_quarter_month > 12:
                next_quarter_month = 1
                next_year = now.year + 1
            else:
                next_year = now.year
            
            next_run = datetime(next_year, next_quarter_month, day_of_month, hour, minute)
        
        else:
            # Default to daily
            next_run = now + timedelta(days=1)
            next_run = next_run.replace(hour=hour, minute=minute, second=0, microsecond=0)
        
        return next_run

    def _calculate_auto_date_range(self, frequency: ScheduleFrequency) -> Dict[str, datetime]:
        """Calculate automatic date range based on schedule frequency."""
        now = datetime.utcnow()
        
        if frequency == ScheduleFrequency.daily:
            # Yesterday's data
            start = now - timedelta(days=1)
            end = now
        
        elif frequency == ScheduleFrequency.weekly:
            # Last week's data
            start = now - timedelta(weeks=1)
            end = now
        
        elif frequency == ScheduleFrequency.monthly:
            # Last month's data
            if now.month == 1:
                start = now.replace(year=now.year - 1, month=12, day=1)
                end = now.replace(day=1) - timedelta(days=1)
            else:
                start = now.replace(month=now.month - 1, day=1)
                # Last day of previous month
                end = now.replace(day=1) - timedelta(days=1)
        
        elif frequency == ScheduleFrequency.quarterly:
            # Last quarter's data
            current_quarter = (now.month - 1) // 3
            if current_quarter == 0:
                # Previous year Q4
                start = datetime(now.year - 1, 10, 1)
                end = datetime(now.year - 1, 12, 31)
            else:
                quarter_start_month = (current_quarter - 1) * 3 + 1
                start = now.replace(month=quarter_start_month, day=1)
                end = now.replace(month=current_quarter * 3, day=1) - timedelta(days=1)
        
        else:
            # Default to last 30 days
            start = now - timedelta(days=30)
            end = now
        
        return {
            "start": start.replace(hour=0, minute=0, second=0, microsecond=0),
            "end": end.replace(hour=23, minute=59, second=59, microsecond=999999)
        }

    # Report Cleanup
    async def cleanup_old_reports(self):
        """Clean up old reports based on schedule auto_cleanup_days setting."""
        schedules_with_cleanup = self.db.query(ReportSchedule).filter(
            ReportSchedule.auto_cleanup_days > 0
        ).all()
        
        for schedule in schedules_with_cleanup:
            cutoff_date = datetime.utcnow() - timedelta(days=schedule.auto_cleanup_days)
            
            # Find old reports from this schedule
            old_reports = self.db.query(Report).join(ReportGenerationJob).filter(
                ReportGenerationJob.schedule_id == schedule.id,
                Report.created_at < cutoff_date,
                Report.status == ReportStatus.completed
            ).all()
            
            for report in old_reports:
                try:
                    # In a real implementation, delete actual files here
                    logger.info(f"Cleaning up old report {report.id}")
                    
                    # Delete report record
                    self.db.delete(report)
                    
                except Exception as e:
                    logger.error(f"Failed to cleanup report {report.id}: {str(e)}")
            
            if old_reports:
                self.db.commit()
                logger.info(f"Cleaned up {len(old_reports)} old reports for schedule {schedule.id}")

    # Schedule Analytics
    def get_schedule_analytics(self, project_id: int) -> Dict[str, Any]:
        """Get analytics for report schedules."""
        schedules = self.db.query(ReportSchedule).filter(
            ReportSchedule.project_id == project_id
        ).all()
        
        total_schedules = len(schedules)
        active_schedules = sum(1 for s in schedules if s.is_active)
        
        # Calculate success rates
        total_runs = sum(s.run_count for s in schedules)
        total_failures = sum(s.failure_count for s in schedules)
        success_rate = ((total_runs - total_failures) / total_runs * 100) if total_runs > 0 else 0
        
        # Frequency distribution
        frequency_distribution = {}
        for schedule in schedules:
            freq = schedule.frequency.value
            frequency_distribution[freq] = frequency_distribution.get(freq, 0) + 1
        
        # Next runs
        next_runs = []
        for schedule in schedules:
            if schedule.is_active and schedule.next_run_at:
                next_runs.append({
                    "schedule_id": schedule.id,
                    "name": schedule.name,
                    "next_run": schedule.next_run_at,
                    "frequency": schedule.frequency.value
                })
        
        next_runs.sort(key=lambda x: x["next_run"])
        
        return {
            "total_schedules": total_schedules,
            "active_schedules": active_schedules,
            "total_runs": total_runs,
            "success_rate": round(success_rate, 2),
            "frequency_distribution": frequency_distribution,
            "upcoming_runs": next_runs[:10]  # Next 10 scheduled runs
        }

    # Manual Schedule Execution
    async def run_schedule_now(self, schedule_id: int, project_id: int) -> Dict[str, Any]:
        """Manually trigger a scheduled report to run now."""
        schedule = self.db.query(ReportSchedule).filter(
            ReportSchedule.id == schedule_id,
            ReportSchedule.project_id == project_id
        ).first()
        
        if not schedule:
            raise ValueError(f"Schedule {schedule_id} not found")
        
        # Execute the schedule
        await self._execute_scheduled_report(schedule)
        
        return {
            "message": f"Schedule '{schedule.name}' executed successfully",
            "schedule_id": schedule.id,
            "last_run_at": schedule.last_run_at,
            "next_run_at": schedule.next_run_at
        }

    # Utility Methods
    def get_schedule_status(self, schedule_id: int, project_id: int) -> Optional[Dict[str, Any]]:
        """Get detailed status information for a schedule."""
        schedule = self.db.query(ReportSchedule).filter(
            ReportSchedule.id == schedule_id,
            ReportSchedule.project_id == project_id
        ).first()
        
        if not schedule:
            return None
        
        # Get recent reports from this schedule
        recent_reports = self.db.query(Report).join(ReportGenerationJob).filter(
            ReportGenerationJob.schedule_id == schedule.id
        ).order_by(Report.created_at.desc()).limit(5).all()
        
        return {
            "schedule": {
                "id": schedule.id,
                "name": schedule.name,
                "frequency": schedule.frequency.value,
                "is_active": schedule.is_active,
                "last_run_at": schedule.last_run_at,
                "next_run_at": schedule.next_run_at,
                "run_count": schedule.run_count,
                "failure_count": schedule.failure_count
            },
            "recent_reports": [
                {
                    "id": report.id,
                    "name": report.name,
                    "status": report.status.value,
                    "created_at": report.created_at,
                    "completed_at": report.completed_at
                }
                for report in recent_reports
            ]
        }




