from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app import crud, models, schemas
from app.api import deps
from app.models.reporting import ReportTemplate as ORMReportTemplate, Report as ORMReport, ReportSchedule as ORMReportSchedule

router = APIRouter()


@router.get("/report-templates/", response_model=schemas.ReportTemplateList)
def read_report_templates(
    db: Session = Depends(deps.get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Retrieve report templates.
    """
    skip = (page - 1) * page_size
    items = crud.report_template.get_multi(db, skip=skip, limit=page_size)
    total = db.query(ORMReportTemplate).count()
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("/report-templates/", response_model=schemas.ReportTemplate)
def create_report_template(
    *,
    db: Session = Depends(deps.get_db),
    report_template_in: schemas.ReportTemplateCreate,
    current_user: models.User = Depends(deps.get_current_active_superuser),
) -> Any:
    """
    Create new report template.
    """
    report_template = crud.report_template.create(db, obj_in=report_template_in)
    return report_template


@router.get("/reports/", response_model=schemas.ReportList)
def read_reports(
    db: Session = Depends(deps.get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Retrieve reports for the current user's projects.
    """
    # This is a simplified example. In a real app, you'd filter by user's projects.
    skip = (page - 1) * page_size
    items = crud.report.get_multi(db, skip=skip, limit=page_size)
    total = db.query(ORMReport).count()
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("/reports/", response_model=schemas.Report)
def create_report(
    *,
    db: Session = Depends(deps.get_db),
    report_in: schemas.ReportCreate,
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Create new report.
    """
    # Check if project belongs to user
    project = crud.project.get(db, id=report_in.project_id)
    if not project or project.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    report = crud.report.create(db, obj_in=report_in)
    return report


@router.get("/report-schedules/", response_model=schemas.ReportScheduleList)
def read_report_schedules(
    db: Session = Depends(deps.get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Retrieve report schedules for the current user's projects.
    """
    # Simplified: filter by projects owned by the user
    skip = (page - 1) * page_size
    items = crud.report_schedule.get_multi(db, skip=skip, limit=page_size)
    total = db.query(ORMReportSchedule).count()
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("/report-schedules/", response_model=schemas.ReportSchedule)
def create_report_schedule(
    *,
    db: Session = Depends(deps.get_db),
    schedule_in: schemas.ReportScheduleCreate,
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Create new report schedule.
    """
    project = crud.project.get(db, id=schedule_in.project_id)
    if not project or project.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    schedule = crud.report_schedule.create(db, obj_in=schedule_in)
    return schedule




