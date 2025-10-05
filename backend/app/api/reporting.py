from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime

from app.core.database import get_db
from app.core.auth import get_current_user
from app.core.sse_manager import get_sse_manager
from app.models.user import User
from app.models.reporting import ReportSchedule, Report, ReportTemplate
from app.schemas.reporting import (
    ReportScheduleCreate, ReportScheduleUpdate, ReportScheduleResponse,
    ReportGenerationRequest, ReportGenerationResponse, ReportResponse,
    ReportTemplateResponse, ReportTemplateCreate, ReportTemplateUpdate,
    ReportDownloadInfo, ReportTemplateGallery, ReportAnalytics
)
from app.services.report_template_service import ReportTemplateService
from app.services.report_scheduler_service import ReportSchedulerService

router = APIRouter(prefix="/api/reporting", tags=["reporting"])

def get_report_template_service(
    db: Session = Depends(get_db),
    sse_manager = Depends(get_sse_manager)
) -> ReportTemplateService:
    return ReportTemplateService(db, sse_manager)

def get_report_scheduler_service(
    db: Session = Depends(get_db),
    sse_manager = Depends(get_sse_manager),
    report_template_service: ReportTemplateService = Depends(get_report_template_service)
) -> ReportSchedulerService:
    return ReportSchedulerService(db, sse_manager, report_template_service)

# Report Templates
@router.post("/templates", response_model=ReportTemplateResponse)
async def create_report_template(
    template_data: ReportTemplateCreate,
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: ReportTemplateService = Depends(get_report_template_service)
):
    """Create a new report template."""
    try:
        template = service.create_template(project_id, template_data)
        return ReportTemplateResponse.from_orm(template)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/templates", response_model=List[ReportTemplateResponse])
async def get_report_templates(
    project_id: int,
    include_global: bool = True,
    current_user: User = Depends(get_current_user),
    service: ReportTemplateService = Depends(get_report_template_service)
):
    """Get report templates for a project."""
    templates = service.get_templates(project_id, include_global)
    return [ReportTemplateResponse.from_orm(template) for template in templates]

@router.get("/templates/{template_id}", response_model=ReportTemplateResponse)
async def get_report_template(
    template_id: int,
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: ReportTemplateService = Depends(get_report_template_service)
):
    """Get a specific report template."""
    template = service.get_template(template_id, project_id)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    return ReportTemplateResponse.from_orm(template)

@router.put("/templates/{template_id}", response_model=ReportTemplateResponse)
async def update_report_template(
    template_id: int,
    template_data: ReportTemplateUpdate,
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: ReportTemplateService = Depends(get_report_template_service)
):
    """Update a report template."""
    template = service.update_template(template_id, project_id, template_data)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    return ReportTemplateResponse.from_orm(template)

@router.delete("/templates/{template_id}")
async def delete_report_template(
    template_id: int,
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: ReportTemplateService = Depends(get_report_template_service)
):
    """Delete a report template."""
    success = service.delete_template(template_id, project_id)
    if not success:
        raise HTTPException(status_code=404, detail="Template not found")
    return {"message": "Template deleted successfully"}

@router.get("/templates/gallery", response_model=ReportTemplateGallery)
async def get_template_gallery(
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: ReportTemplateService = Depends(get_report_template_service)
):
    """Get template gallery with categories and featured templates."""
    return service.get_template_gallery(project_id)

# Report Generation
@router.post("/generate", response_model=ReportGenerationResponse)
async def generate_report(
    request: ReportGenerationRequest,
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: ReportTemplateService = Depends(get_report_template_service)
):
    """Generate a new report from a template."""
    try:
        response = await service.generate_report(project_id, request)
        return response
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/reports", response_model=List[ReportResponse])
async def get_reports(
    project_id: int,
    status: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    service: ReportTemplateService = Depends(get_report_template_service)
):
    """Get reports for a project."""
    reports = service.get_reports(project_id, status, limit, offset)
    return [ReportResponse.from_orm(report) for report in reports]

@router.get("/reports/{report_id}", response_model=ReportResponse)
async def get_report(
    report_id: int,
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: ReportTemplateService = Depends(get_report_template_service)
):
    """Get a specific report."""
    report = service.get_report(report_id, project_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return ReportResponse.from_orm(report)

@router.get("/reports/{report_id}/download", response_model=ReportDownloadInfo)
async def get_report_download_info(
    report_id: int,
    project_id: int,
    format: str = "pdf",
    stakeholder_version: bool = False,
    current_user: User = Depends(get_current_user),
    service: ReportTemplateService = Depends(get_report_template_service)
):
    """Get download information for a report."""
    try:
        download_info = service.get_report_download_info(
            report_id, project_id, format, stakeholder_version
        )
        return download_info
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/reports/{report_id}")
async def delete_report(
    report_id: int,
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: ReportTemplateService = Depends(get_report_template_service)
):
    """Delete a report."""
    success = service.delete_report(report_id, project_id)
    if not success:
        raise HTTPException(status_code=404, detail="Report not found")
    return {"message": "Report deleted successfully"}

# Report Schedules
@router.post("/schedules", response_model=ReportScheduleResponse)
async def create_report_schedule(
    schedule_data: ReportScheduleCreate,
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: ReportSchedulerService = Depends(get_report_scheduler_service)
):
    """Create a new report schedule."""
    try:
        schedule = service.create_schedule(project_id, schedule_data)
        return ReportScheduleResponse.from_orm(schedule)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/schedules", response_model=List[ReportScheduleResponse])
async def get_report_schedules(
    project_id: int,
    is_active: Optional[bool] = None,
    current_user: User = Depends(get_current_user),
    service: ReportSchedulerService = Depends(get_report_scheduler_service)
):
    """Get report schedules for a project."""
    schedules = service.get_schedules(project_id, is_active)
    return [ReportScheduleResponse.from_orm(schedule) for schedule in schedules]

@router.get("/schedules/{schedule_id}", response_model=ReportScheduleResponse)
async def get_report_schedule(
    schedule_id: int,
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: ReportSchedulerService = Depends(get_report_scheduler_service)
):
    """Get a specific report schedule."""
    schedules = service.get_schedules(project_id)
    schedule = next((s for s in schedules if s.id == schedule_id), None)
    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")
    return ReportScheduleResponse.from_orm(schedule)

@router.put("/schedules/{schedule_id}", response_model=ReportScheduleResponse)
async def update_report_schedule(
    schedule_id: int,
    schedule_data: ReportScheduleUpdate,
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: ReportSchedulerService = Depends(get_report_scheduler_service)
):
    """Update a report schedule."""
    schedule = service.update_schedule(schedule_id, project_id, schedule_data)
    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")
    return ReportScheduleResponse.from_orm(schedule)

@router.delete("/schedules/{schedule_id}")
async def delete_report_schedule(
    schedule_id: int,
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: ReportSchedulerService = Depends(get_report_scheduler_service)
):
    """Delete a report schedule."""
    success = service.delete_schedule(schedule_id, project_id)
    if not success:
        raise HTTPException(status_code=404, detail="Schedule not found")
    return {"message": "Schedule deleted successfully"}

@router.post("/schedules/{schedule_id}/run")
async def run_schedule_now(
    schedule_id: int,
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: ReportSchedulerService = Depends(get_report_scheduler_service)
):
    """Manually trigger a scheduled report to run now."""
    try:
        result = await service.run_schedule_now(schedule_id, project_id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/schedules/{schedule_id}/status")
async def get_schedule_status(
    schedule_id: int,
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: ReportSchedulerService = Depends(get_report_scheduler_service)
):
    """Get detailed status information for a schedule."""
    status = service.get_schedule_status(schedule_id, project_id)
    if not status:
        raise HTTPException(status_code=404, detail="Schedule not found")
    return status

# Analytics and Insights
@router.get("/analytics", response_model=ReportAnalytics)
async def get_report_analytics(
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: ReportTemplateService = Depends(get_report_template_service)
):
    """Get reporting analytics for a project."""
    return service.get_report_analytics(project_id)

@router.get("/schedules/analytics")
async def get_schedule_analytics(
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: ReportSchedulerService = Depends(get_report_scheduler_service)
):
    """Get schedule analytics for a project."""
    return service.get_schedule_analytics(project_id)

# Evidence Management
@router.post("/evidence/artifacts")
async def create_evidence_artifact(
    artifact_data: dict,
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: ReportTemplateService = Depends(get_report_template_service)
):
    """Create a new evidence artifact."""
    try:
        artifact = service.create_evidence_artifact(project_id, artifact_data)
        return {"artifact_id": artifact.id, "message": "Evidence artifact created"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/evidence/artifacts")
async def get_evidence_artifacts(
    project_id: int,
    artifact_type: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    service: ReportTemplateService = Depends(get_report_template_service)
):
    """Get evidence artifacts for a project."""
    artifacts = service.get_evidence_artifacts(project_id, artifact_type)
    return [
        {
            "id": artifact.id,
            "name": artifact.name,
            "type": artifact.type.value,
            "description": artifact.description,
            "created_at": artifact.created_at,
            "metadata": artifact.metadata_json
        }
        for artifact in artifacts
    ]

# Background Tasks
@router.post("/maintenance/cleanup")
async def cleanup_old_reports(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    service: ReportSchedulerService = Depends(get_report_scheduler_service)
):
    """Trigger cleanup of old reports (admin only)."""
    # In a real implementation, add admin role check here
    background_tasks.add_task(service.cleanup_old_reports)
    return {"message": "Cleanup task scheduled"}

@router.post("/maintenance/check-schedules")
async def check_scheduled_reports(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    service: ReportSchedulerService = Depends(get_report_scheduler_service)
):
    """Check and run scheduled reports (admin only)."""
    # In a real implementation, add admin role check here
    background_tasks.add_task(service.check_and_run_scheduled_reports)
    return {"message": "Schedule check task started"}




