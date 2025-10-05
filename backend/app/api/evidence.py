from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime

from app.core.database import get_db
from app.core.auth import get_current_user
from app.core.sse_manager import get_sse_manager
from app.models.user import User
from app.models.evidence import EvidenceItem, EvidenceCollection, EvidenceTemplate
from app.schemas.evidence import (
    EvidenceItemCreate, EvidenceItemUpdate, EvidenceItemResponse, EvidenceItemSummary,
    EvidenceSearchRequest, EvidenceSearchResponse, EvidenceUploadRequest, EvidenceUploadResponse,
    EvidenceAnnotationCreate, EvidenceAnnotationResponse, EvidenceCollectionCreate,
    EvidenceCollectionResponse, EvidenceTemplateCreate, EvidenceTemplateResponse,
    EvidenceReviewRequest, EvidenceBulkAction, EvidenceBulkResponse, EvidenceAnalytics,
    EvidenceCaptureRequest, EvidenceCaptureResponse, EvidenceExportRequest, EvidenceExportResponse
)
from app.services.evidence_drawer_service import EvidenceDrawerService

router = APIRouter(prefix="/api/evidence", tags=["evidence"])

def get_evidence_service(
    db: Session = Depends(get_db),
    sse_manager = Depends(get_sse_manager)
) -> EvidenceDrawerService:
    return EvidenceDrawerService(db, sse_manager)

# Evidence Item Management
@router.post("/items", response_model=EvidenceItemResponse)
async def create_evidence_item(
    item_data: EvidenceItemCreate,
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: EvidenceDrawerService = Depends(get_evidence_service)
):
    """Create a new evidence item."""
    try:
        item = service.create_evidence_item(project_id, item_data)
        return EvidenceItemResponse.from_orm(item)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/items/search", response_model=EvidenceSearchResponse)
async def search_evidence_items(
    project_id: int,
    search_request: EvidenceSearchRequest = Depends(),
    current_user: User = Depends(get_current_user),
    service: EvidenceDrawerService = Depends(get_evidence_service)
):
    """Search evidence items with filters and pagination."""
    items, total_count = service.get_evidence_items(project_id, search_request)
    
    # Get search facets
    facets = service.get_search_facets(project_id)
    
    return EvidenceSearchResponse(
        items=[EvidenceItemSummary.from_orm(item) for item in items],
        total_count=total_count,
        has_more=total_count > (search_request.offset + len(items)),
        facets=facets
    )

@router.get("/items", response_model=List[EvidenceItemSummary])
async def get_evidence_items(
    project_id: int,
    limit: int = 50,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    service: EvidenceDrawerService = Depends(get_evidence_service)
):
    """Get evidence items for a project."""
    search_request = EvidenceSearchRequest(limit=limit, offset=offset)
    items, _ = service.get_evidence_items(project_id, search_request)
    return [EvidenceItemSummary.from_orm(item) for item in items]

@router.get("/items/{item_id}", response_model=EvidenceItemResponse)
async def get_evidence_item(
    item_id: int,
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: EvidenceDrawerService = Depends(get_evidence_service)
):
    """Get a specific evidence item."""
    item = service.get_evidence_item(item_id, project_id)
    if not item:
        raise HTTPException(status_code=404, detail="Evidence item not found")
    return EvidenceItemResponse.from_orm(item)

@router.put("/items/{item_id}", response_model=EvidenceItemResponse)
async def update_evidence_item(
    item_id: int,
    item_data: EvidenceItemUpdate,
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: EvidenceDrawerService = Depends(get_evidence_service)
):
    """Update an evidence item."""
    item = service.update_evidence_item(item_id, project_id, item_data)
    if not item:
        raise HTTPException(status_code=404, detail="Evidence item not found")
    return EvidenceItemResponse.from_orm(item)

@router.delete("/items/{item_id}")
async def delete_evidence_item(
    item_id: int,
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: EvidenceDrawerService = Depends(get_evidence_service)
):
    """Delete an evidence item."""
    success = service.delete_evidence_item(item_id, project_id)
    if not success:
        raise HTTPException(status_code=404, detail="Evidence item not found")
    return {"message": "Evidence item deleted successfully"}

# File Upload Management
@router.post("/items/{item_id}/upload/initiate", response_model=EvidenceUploadResponse)
async def initiate_file_upload(
    item_id: int,
    project_id: int,
    file_info: Dict[str, Any],
    current_user: User = Depends(get_current_user),
    service: EvidenceDrawerService = Depends(get_evidence_service)
):
    """Initiate file upload for an evidence item."""
    try:
        result = await service.initiate_file_upload(item_id, project_id, file_info)
        return EvidenceUploadResponse(
            upload_id=result["upload_id"],
            upload_url=result["upload_url"],
            evidence_item_id=result["evidence_item_id"],
            chunk_uploaded=0,
            total_chunks=1,
            upload_complete=False
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/upload/{upload_id}")
async def upload_file_chunk(
    upload_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    service: EvidenceDrawerService = Depends(get_evidence_service)
):
    """Upload file chunk for an evidence item."""
    try:
        # In a real implementation, handle file chunks and storage
        file_path = f"/tmp/evidence/{upload_id}_{file.filename}"
        
        # Save file (simplified for demo)
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # Complete upload
        result = await service.complete_file_upload(upload_id, file_path)
        
        return {
            "upload_id": upload_id,
            "status": result["status"],
            "file_path": result["file_path"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Annotation Management
@router.post("/items/{item_id}/annotations", response_model=EvidenceAnnotationResponse)
async def create_annotation(
    item_id: int,
    annotation_data: EvidenceAnnotationCreate,
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: EvidenceDrawerService = Depends(get_evidence_service)
):
    """Create an annotation on an evidence item."""
    try:
        annotation = service.create_annotation(item_id, project_id, current_user.id, annotation_data)
        return EvidenceAnnotationResponse.from_orm(annotation)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/items/{item_id}/annotations", response_model=List[EvidenceAnnotationResponse])
async def get_annotations(
    item_id: int,
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: EvidenceDrawerService = Depends(get_evidence_service)
):
    """Get annotations for an evidence item."""
    annotations = service.get_annotations(item_id, project_id)
    return [EvidenceAnnotationResponse.from_orm(annotation) for annotation in annotations]

# Collection Management
@router.post("/collections", response_model=EvidenceCollectionResponse)
async def create_collection(
    collection_data: EvidenceCollectionCreate,
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: EvidenceDrawerService = Depends(get_evidence_service)
):
    """Create a new evidence collection."""
    collection = service.create_collection(project_id, collection_data)
    return EvidenceCollectionResponse.from_orm(collection)

@router.get("/collections", response_model=List[EvidenceCollectionResponse])
async def get_collections(
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: EvidenceDrawerService = Depends(get_evidence_service)
):
    """Get evidence collections for a project."""
    collections = service.get_collections(project_id)
    return [EvidenceCollectionResponse.from_orm(collection) for collection in collections]

@router.post("/collections/{collection_id}/items/{item_id}")
async def add_item_to_collection(
    collection_id: int,
    item_id: int,
    project_id: int,
    notes: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    service: EvidenceDrawerService = Depends(get_evidence_service)
):
    """Add an evidence item to a collection."""
    success = service.add_item_to_collection(collection_id, item_id, project_id, notes)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to add item to collection")
    return {"message": "Item added to collection successfully"}

# Template Management
@router.post("/templates", response_model=EvidenceTemplateResponse)
async def create_template(
    template_data: EvidenceTemplateCreate,
    project_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    service: EvidenceDrawerService = Depends(get_evidence_service)
):
    """Create a new evidence template."""
    template = service.create_template(project_id, template_data)
    return EvidenceTemplateResponse.from_orm(template)

@router.get("/templates", response_model=List[EvidenceTemplateResponse])
async def get_templates(
    project_id: int,
    include_global: bool = True,
    current_user: User = Depends(get_current_user),
    service: EvidenceDrawerService = Depends(get_evidence_service)
):
    """Get evidence templates for a project."""
    templates = service.get_templates(project_id, include_global)
    return [EvidenceTemplateResponse.from_orm(template) for template in templates]

# Approval Workflow
@router.post("/items/{item_id}/review", response_model=EvidenceItemResponse)
async def review_evidence_item(
    item_id: int,
    review_data: EvidenceReviewRequest,
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: EvidenceDrawerService = Depends(get_evidence_service)
):
    """Review and approve/reject an evidence item."""
    try:
        item = await service.review_evidence_item(item_id, project_id, current_user.id, review_data)
        return EvidenceItemResponse.from_orm(item)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

# Bulk Operations
@router.post("/bulk-action", response_model=EvidenceBulkResponse)
async def bulk_action(
    action_data: EvidenceBulkAction,
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: EvidenceDrawerService = Depends(get_evidence_service)
):
    """Perform bulk actions on evidence items."""
    result = await service.bulk_action(project_id, action_data)
    return EvidenceBulkResponse(**result)

# Analytics and Insights
@router.get("/analytics", response_model=EvidenceAnalytics)
async def get_evidence_analytics(
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: EvidenceDrawerService = Depends(get_evidence_service)
):
    """Get analytics for evidence items in a project."""
    analytics = service.get_evidence_analytics(project_id)
    return EvidenceAnalytics(**analytics)

@router.get("/facets")
async def get_search_facets(
    project_id: int,
    current_user: User = Depends(get_current_user),
    service: EvidenceDrawerService = Depends(get_evidence_service)
):
    """Get facets for evidence search filtering."""
    return service.get_search_facets(project_id)

# Integration Endpoints
@router.get("/items/for-report")
async def get_items_for_report(
    project_id: int,
    evidence_item_ids: List[int],
    current_user: User = Depends(get_current_user),
    service: EvidenceDrawerService = Depends(get_evidence_service)
):
    """Get evidence items for inclusion in a report."""
    items = service.get_items_for_report(project_id, evidence_item_ids)
    return [EvidenceItemResponse.from_orm(item) for item in items]

# Capture and Import
@router.post("/capture", response_model=EvidenceCaptureResponse)
async def capture_evidence(
    capture_request: EvidenceCaptureRequest,
    project_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    service: EvidenceDrawerService = Depends(get_evidence_service)
):
    """Capture evidence from external sources."""
    # In a real implementation, start background capture job
    job_id = f"capture_{datetime.utcnow().timestamp()}"
    
    # Create evidence item
    item_data = EvidenceItemCreate(
        name=capture_request.name,
        type=capture_request.type,
        source=capture_request.source,
        capture_url=capture_request.capture_url,
        capture_settings=capture_request.capture_settings,
        metadata=capture_request.metadata
    )
    
    item = service.create_evidence_item(project_id, item_data)
    
    return EvidenceCaptureResponse(
        job_id=job_id,
        evidence_item_id=item.id,
        status="started",
        estimated_completion=datetime.utcnow()
    )

# Export
@router.post("/export", response_model=EvidenceExportResponse)
async def export_evidence(
    export_request: EvidenceExportRequest,
    project_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    service: EvidenceDrawerService = Depends(get_evidence_service)
):
    """Export evidence items in various formats."""
    # In a real implementation, start background export job
    export_id = f"export_{datetime.utcnow().timestamp()}"
    
    return EvidenceExportResponse(
        export_id=export_id,
        status="processing",
        file_size=None,
        expires_at=datetime.utcnow()
    )




