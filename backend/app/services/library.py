from __future__ import annotations

from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.library_item import LibraryItem
from app.models.library_version import LibraryVersion
from app.models.user import User


def create_library_item(
    db: Session,
    *,
    project_id: int,
    type: str,
    title: str,
    description: Optional[str] = None,
    tags: Optional[List[str]] = None,
    created_by: Optional[int] = None
) -> LibraryItem:
    """Create a new library item."""
    item = LibraryItem(
        project_id=project_id,
        type=type,
        title=title,
        description=description,
        tags=tags or [],
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def get_library_item(db: Session, *, item_id: int, project_id: int) -> Optional[LibraryItem]:
    """Get a library item by ID and project."""
    return db.query(LibraryItem).filter(
        LibraryItem.id == item_id,
        LibraryItem.project_id == project_id
    ).first()


def list_library_items(
    db: Session,
    *,
    project_id: int,
    type: Optional[str] = None,
    skip: int = 0,
    limit: int = 100
) -> List[LibraryItem]:
    """List library items for a project."""
    query = db.query(LibraryItem).filter(LibraryItem.project_id == project_id)

    if type:
        query = query.filter(LibraryItem.type == type)

    return query.offset(skip).limit(limit).all()


def update_library_item(
    db: Session,
    *,
    item_id: int,
    project_id: int,
    title: Optional[str] = None,
    description: Optional[str] = None,
    tags: Optional[List[str]] = None
) -> Optional[LibraryItem]:
    """Update a library item."""
    item = get_library_item(db, item_id=item_id, project_id=project_id)
    if not item:
        return None

    if title is not None:
        item.title = title
    if description is not None:
        item.description = description
    if tags is not None:
        item.tags = tags

    db.commit()
    db.refresh(item)
    return item


def delete_library_item(db: Session, *, item_id: int, project_id: int) -> bool:
    """Delete a library item."""
    item = get_library_item(db, item_id=item_id, project_id=project_id)
    if not item:
        return False

    db.delete(item)
    db.commit()
    return True


def create_library_version(
    db: Session,
    *,
    library_item_id: int,
    schema_id: str,
    content: Dict[str, Any],
    created_by: Optional[int] = None
) -> LibraryVersion:
    """Create a new version for a library item."""
    # Get the latest version number
    latest_version = db.query(LibraryVersion).filter(
        LibraryVersion.library_item_id == library_item_id
    ).order_by(desc(LibraryVersion.version)).first()

    new_version_number = (latest_version.version + 1) if latest_version else 1

    version = LibraryVersion(
        library_item_id=library_item_id,
        version=new_version_number,
        schema_id=schema_id,
        content=content,
        created_by=created_by,
    )
    db.add(version)
    db.commit()
    db.refresh(version)
    return version


def get_library_versions(
    db: Session,
    *,
    library_item_id: int,
    skip: int = 0,
    limit: int = 50
) -> List[LibraryVersion]:
    """Get versions for a library item."""
    return db.query(LibraryVersion).filter(
        LibraryVersion.library_item_id == library_item_id
    ).order_by(desc(LibraryVersion.version)).offset(skip).limit(limit).all()


def get_library_version(
    db: Session,
    *,
    version_id: int
) -> Optional[LibraryVersion]:
    """Get a specific version."""
    return db.query(LibraryVersion).filter(LibraryVersion.id == version_id).first()


def get_latest_version(
    db: Session,
    *,
    library_item_id: int
) -> Optional[LibraryVersion]:
    """Get the latest version for a library item."""
    return db.query(LibraryVersion).filter(
        LibraryVersion.library_item_id == library_item_id
    ).order_by(desc(LibraryVersion.version)).first()




