"""
Crawled Pages API

Provides access to crawled page data for a project.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, get_current_user
from app.models.user import User
from app.crud import project as project_crud
from app.models.crawled_page import CrawledPage
from pydantic import BaseModel
from datetime import datetime

router = APIRouter()
alias_router = APIRouter()  # DCS-ACS namespace aliases


class CrawledPageResponse(BaseModel):
    id: int
    url: str
    title: Optional[str] = None
    status_code: Optional[int] = None
    word_count: Optional[int] = None
    crawled_at: Optional[datetime] = None
    depth: Optional[int] = None
    
    model_config = {"from_attributes": True}


class CrawledPagesListResponse(BaseModel):
    pages: List[CrawledPageResponse]
    total: int
    limit: int
    offset: int


@router.get(
    "/projects/{project_id}/crawled-pages",
    response_model=CrawledPagesListResponse,
    summary="Get crawled pages for a project"
)
def get_crawled_pages(
    *,
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    search: Optional[str] = Query(None, description="Search by URL"),
    status_code: Optional[int] = Query(None, description="Filter by status code"),
) -> CrawledPagesListResponse:
    """
    Get crawled pages for a project with pagination and filtering.
    
    Args:
        project_id: Project ID
        limit: Maximum number of results (1-500)
        offset: Number of results to skip
        search: Optional URL search filter
        status_code: Optional status code filter
        
    Returns:
        List of crawled pages with pagination metadata
    """
    # Verify project ownership
    project = project_crud.get_owned_project(
        db=db,
        project_id=project_id,
        user_id=current_user.id
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Build query
    query = db.query(CrawledPage).filter(CrawledPage.project_id == project_id)
    
    # Apply filters
    if search:
        query = query.filter(CrawledPage.url.ilike(f"%{search}%"))
    if status_code is not None:
        # Map API param 'status_code' to model field 'http_status'
        query = query.filter(CrawledPage.http_status == status_code)
    
    # Get total count
    total = query.count()
    
    # Apply pagination and ordering
    pages = query.order_by(CrawledPage.last_crawled_at.desc()).offset(offset).limit(limit).all()
    
    # Explicit mapping from model fields to response fields
    mapped_pages: List[CrawledPageResponse] = []
    for p in pages:
        mapped_pages.append(
            CrawledPageResponse(
                id=p.id,
                url=p.url,
                title=None,
                status_code=getattr(p, "http_status", None),
                word_count=None,
                crawled_at=getattr(p, "last_crawled_at", None),
                depth=None,
            )
        )
    
    return CrawledPagesListResponse(
        pages=mapped_pages,
        total=total,
        limit=limit,
        offset=offset
    )


@router.get(
    "/projects/{project_id}/crawled-pages/{page_id}",
    response_model=CrawledPageResponse,
    summary="Get a specific crawled page"
)
def get_crawled_page(
    *,
    project_id: int,
    page_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CrawledPageResponse:
    """Get details for a specific crawled page."""
    # Verify project ownership
    project = project_crud.get_owned_project(
        db=db,
        project_id=project_id,
        user_id=current_user.id
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Get page
    page = db.query(CrawledPage).filter(
        CrawledPage.id == page_id,
        CrawledPage.project_id == project_id
    ).first()
    
    if not page:
        raise HTTPException(status_code=404, detail="Crawled page not found")
    
    return CrawledPageResponse(
        id=page.id,
        url=page.url,
        title=None,
        status_code=getattr(page, "http_status", None),
        word_count=None,
        crawled_at=getattr(page, "last_crawled_at", None),
        depth=None,
    )


# DCS-ACS namespace aliases
@alias_router.get(
    "/dcs-acs/projects/{project_id}/crawled-pages",
    response_model=CrawledPagesListResponse,
    summary="Get crawled pages for a project (DCS-ACS alias)"
)
def dcs_acs_get_crawled_pages(
    *,
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    search: Optional[str] = Query(None, description="Search by URL"),
    status_code: Optional[int] = Query(None, description="Filter by status code"),
) -> CrawledPagesListResponse:
    """DCS-ACS alias for get_crawled_pages."""
    return get_crawled_pages(
        project_id=project_id,
        db=db,
        current_user=current_user,
        limit=limit,
        offset=offset,
        search=search,
        status_code=status_code
    )


@alias_router.get(
    "/dcs-acs/projects/{project_id}/crawled-pages/{page_id}",
    response_model=CrawledPageResponse,
    summary="Get a specific crawled page (DCS-ACS alias)"
)
def dcs_acs_get_crawled_page(
    *,
    project_id: int,
    page_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CrawledPageResponse:
    """DCS-ACS alias for get_crawled_page."""
    return get_crawled_page(
        project_id=project_id,
        page_id=page_id,
        db=db,
        current_user=current_user
    )
