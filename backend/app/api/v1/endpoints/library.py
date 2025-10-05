from typing import Any, List, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app import crud
from app.core import dependencies as deps
from app.schemas.library import (
    LibraryItemCreate,
    LibraryItemUpdate,
    LibraryItemResponse,
    LibraryVersionCreate,
    LibraryVersionResponse,
)
from app.core.errors import AppError
from app.services.library import (
    create_library_item,
    get_library_item,
    list_library_items,
    update_library_item,
    delete_library_item,
    create_library_version,
    get_library_versions,
    get_library_version,
    get_latest_version,
)

router = APIRouter()


@router.post("/items", response_model=LibraryItemResponse)
def create_item(
    request: LibraryItemCreate,
    db: Session = Depends(deps.get_db),
    current_user: Dict[str, Any] = Depends(deps.get_current_user),
) -> LibraryItemResponse:
    """Create a new library item."""
    # Verify project ownership
    project = crud.project.get_owned_project(
        db, user_id=current_user["id"], project_id=request.project_id
    )
    if not project:
        raise AppError("PROJECT_NOT_FOUND", 404, "Project not found")

    item = create_library_item(
        db,
        project_id=request.project_id,
        type=request.type,
        title=request.title,
        description=request.description,
        tags=request.tags,
        created_by=current_user["id"]
    )
    return LibraryItemResponse.from_orm(item)


@router.get("/items", response_model=List[LibraryItemResponse])
def list_items(
    project_id: int,
    type: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(deps.get_db),
    current_user: Dict[str, Any] = Depends(deps.get_current_user),
) -> List[LibraryItemResponse]:
    """List library items for a project."""
    # Verify project ownership
    project = crud.project.get_owned_project(
        db, user_id=current_user["id"], project_id=project_id
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found or not owned")

    items = list_library_items(
        db, project_id=project_id, type=type, skip=skip, limit=limit
    )
    return [LibraryItemResponse.from_orm(item) for item in items]


@router.get("/items/{item_id}", response_model=LibraryItemResponse)
def get_item(
    item_id: int,
    project_id: int,
    db: Session = Depends(deps.get_db),
    current_user: Dict[str, Any] = Depends(deps.get_current_user),
) -> LibraryItemResponse:
    """Get a specific library item."""
    # Verify project ownership
    project = crud.project.get_owned_project(
        db, user_id=current_user["id"], project_id=project_id
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found or not owned")

    item = get_library_item(db, item_id=item_id, project_id=project_id)
    if not item:
        raise AppError("LIBRARY_ITEM_NOT_FOUND", 404, "Library item not found")

    return LibraryItemResponse.from_orm(item)


@router.put("/items/{item_id}", response_model=LibraryItemResponse)
def update_item(
    item_id: int,
    project_id: int,
    request: LibraryItemUpdate,
    db: Session = Depends(deps.get_db),
    current_user: Dict[str, Any] = Depends(deps.get_current_user),
) -> LibraryItemResponse:
    """Update a library item."""
    # Verify project ownership
    project = crud.project.get_owned_project(
        db, user_id=current_user["id"], project_id=project_id
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found or not owned")

    item = update_library_item(
        db,
        item_id=item_id,
        project_id=project_id,
        title=request.title,
        description=request.description,
        tags=request.tags
    )
    if not item:
        raise HTTPException(status_code=404, detail="Library item not found")

    return LibraryItemResponse.from_orm(item)


@router.delete("/items/{item_id}")
def delete_item(
    item_id: int,
    project_id: int,
    db: Session = Depends(deps.get_db),
    current_user: Dict[str, Any] = Depends(deps.get_current_user),
):
    """Delete a library item."""
    # Verify project ownership
    project = crud.project.get_owned_project(
        db, user_id=current_user["id"], project_id=project_id
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found or not owned")

    success = delete_library_item(db, item_id=item_id, project_id=project_id)
    if not success:
        raise HTTPException(status_code=404, detail="Library item not found")

    return {"message": "Library item deleted"}


@router.post("/items/{item_id}/versions", response_model=LibraryVersionResponse)
def create_version(
    item_id: int,
    project_id: int,
    request: LibraryVersionCreate,
    db: Session = Depends(deps.get_db),
    current_user: Dict[str, Any] = Depends(deps.get_current_user),
) -> LibraryVersionResponse:
    """Create a new version for a library item."""
    # Verify project ownership
    project = crud.project.get_owned_project(
        db, user_id=current_user["id"], project_id=project_id
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found or not owned")

    # Verify item exists and belongs to project
    item = get_library_item(db, item_id=item_id, project_id=project_id)
    if not item:
        raise HTTPException(status_code=404, detail="Library item not found")

    version = create_library_version(
        db,
        library_item_id=item_id,
        schema_id=request.schema_id,
        content=request.content,
        created_by=current_user["id"]
    )
    return LibraryVersionResponse.from_orm(version)


@router.get("/items/{item_id}/versions", response_model=List[LibraryVersionResponse])
def list_versions(
    item_id: int,
    project_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=1000),
    db: Session = Depends(deps.get_db),
    current_user: Dict[str, Any] = Depends(deps.get_current_user),
) -> List[LibraryVersionResponse]:
    """List versions for a library item."""
    # Verify project ownership
    project = crud.project.get_owned_project(
        db, user_id=current_user["id"], project_id=project_id
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found or not owned")

    # Verify item exists and belongs to project
    item = get_library_item(db, item_id=item_id, project_id=project_id)
    if not item:
        raise HTTPException(status_code=404, detail="Library item not found")

    versions = get_library_versions(
        db, library_item_id=item_id, skip=skip, limit=limit
    )
    return [LibraryVersionResponse.from_orm(v) for v in versions]


@router.get("/versions/{version_id}", response_model=LibraryVersionResponse)
def get_version(
    version_id: int,
    project_id: int,
    db: Session = Depends(deps.get_db),
    current_user: Dict[str, Any] = Depends(deps.get_current_user),
) -> LibraryVersionResponse:
    """Get a specific version."""
    # Verify project ownership
    project = crud.project.get_owned_project(
        db, user_id=current_user["id"], project_id=project_id
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found or not owned")

    version = get_library_version(db, version_id=version_id)
    if not version:
        raise AppError("LIBRARY_VERSION_NOT_FOUND", 404, "Library version not found")

    # Verify the version belongs to an item in the user's project
    item = get_library_item(db, item_id=version.library_item_id, project_id=project_id)
    if not item:
        raise AppError("LIBRARY_VERSION_NOT_FOUND", 404, "Library version not found")

    return LibraryVersionResponse.from_orm(version)




