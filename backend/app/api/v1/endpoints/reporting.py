from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, get_current_user
from app.models.user import User as UserModel
from app.schemas.reporting import ReportOut, ReportSummary, ProjectReport, ReportList
from app.crud import project as crud_project, scan_result as crud_scan_result, credit as crud_credit

router = APIRouter()

@router.get("/", response_model=ReportOut, summary="Get a summary report")
def get_report(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """
    Retrieve a summary report for the user's projects.
    - TODO: Implement the actual reporting logic.
    """
    projects = crud_project.list_projects_by_user(db=db, user_id=current_user.id)

    total_scans = 0
    total_issues_found = 0
    project_reports = []

    for project in projects:
        scans = crud_scan_result.list_scans_for_project(db=db, project_id=project.id)
        scan_count = len(scans)
        total_scans += scan_count

        project_issues = 0
        for scan in scans:
            # Assuming 'total_issues' is stored in the metrics_json
            project_issues += scan.metrics_json.get("total_issues", 0)
        
        total_issues_found += project_issues

        project_reports.append(
            ProjectReport(id=project.id, name=project.name, scan_count=scan_count)
        )

    total_credits_used = crud_credit.get_total_credits_used(db=db, user_id=current_user.id)

    summary = ReportSummary(
        total_projects=len(projects),
        total_scans=total_scans,
        total_issues_found=total_issues_found,
        total_credits_used=total_credits_used,
    )

    return ReportOut(summary=summary, projects=project_reports)


@router.get("/projects/{project_id}/reports", response_model=ReportList, summary="List reports for a project")
def list_project_reports(
    project_id: int,
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """
    Minimal project reports listing to unblock FE. Returns an empty list for now
    while full reporting model is being integrated.
    """
    # Validate ownership
    _ = crud_project.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
    # TODO: Implement actual report listing once reporting persistence is ready
    return ReportList(items=[], total=0, page=page, page_size=page_size)


@router.get("/reports", response_model=ReportList, summary="List reports across user projects")
def list_user_reports(
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """
    Minimal user-wide reports listing. Returns an empty list for now.
    """
    # TODO: Aggregate reports across user's projects when reporting store is ready
    return ReportList(items=[], total=0, page=page, page_size=page_size)


@router.get("/reports/{report_id}", summary="Get report detail")
def get_report_detail(
    report_id: str,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """
    Get detailed information for a specific report.
    Returns mock data for now while full reporting model is being integrated.
    """
    # TODO: Implement actual report detail retrieval once reporting persistence is ready
    from datetime import datetime, timezone
    
    return {
        "id": report_id,
        "title": f"Report {report_id}",
        "status": "completed",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "project_id": None,
        "report_type": "site_audit",
        "metadata": {
            "pages_analyzed": 25,
            "issues_found": 12,
            "dcs_score": 78.5
        },
        "outputs": {
            "pdf_url": None,
            "csv_url": None,
            "share_url": None
        }
    }




