"""
CRUD operations for Asset Library functionality.
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_, or_
from datetime import datetime
import uuid

from app.models.asset_library import (
    Asset, AssetFolder, AssetCollection, AssetTag, AssetCollectionItem,
    AssetUsage, AssetType, AssetStatus
)


def create_asset(
    db: Session,
    user_id: int,
    filename: str,
    original_filename: str,
    file_path: str,
    file_size: int,
    mime_type: str,
    file_hash: str,
    asset_type: str,
    project_id: Optional[int] = None,
    folder_id: Optional[uuid.UUID] = None,
    title: Optional[str] = None,
    description: Optional[str] = None,
    alt_text: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> Asset:
    """Create a new asset."""
    asset = Asset(
        user_id=user_id,
        project_id=project_id,
        filename=filename,
        original_filename=original_filename,
        file_path=file_path,
        file_size=file_size,
        mime_type=mime_type,
        file_hash=file_hash,
        asset_type=asset_type,
        folder_id=folder_id,
        title=title,
        description=description,
        alt_text=alt_text,
        metadata_json=metadata,
        status=AssetStatus.PROCESSING
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return asset


def get_asset(
    db: Session,
    asset_id: uuid.UUID,
    user_id: int
) -> Optional[Asset]:
    """Get an asset by ID, ensuring user ownership."""
    return db.query(Asset).filter(
        Asset.id == asset_id,
        Asset.user_id == user_id
    ).first()


def get_user_assets(
    db: Session,
    user_id: int,
    project_id: Optional[int] = None,
    folder_id: Optional[uuid.UUID] = None,
    asset_type: Optional[AssetType] = None,
    status: Optional[AssetStatus] = None,
    search: Optional[str] = None,
    tags: Optional[List[str]] = None,
    favorites_only: bool = False,
    limit: int = 50,
    offset: int = 0
) -> List[Asset]:
    """Get assets for a user with filtering."""
    query = db.query(Asset).filter(Asset.user_id == user_id)
    
    if project_id:
        query = query.filter(Asset.project_id == project_id)
    
    if folder_id:
        query = query.filter(Asset.folder_id == folder_id)
    
    if asset_type:
        query = query.filter(Asset.asset_type == asset_type)
    
    if status:
        query = query.filter(Asset.status == status)
    
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            or_(
                Asset.filename.ilike(search_term),
                Asset.title.ilike(search_term),
                Asset.description.ilike(search_term)
            )
        )
    
    if tags:
        # Join with tags and filter
        query = query.join(AssetTag).filter(AssetTag.tag_name.in_(tags))
    
    if favorites_only:
        query = query.filter(Asset.is_favorite == True)
    
    return query.order_by(desc(Asset.created_at)).offset(offset).limit(limit).all()


def update_asset(
    db: Session,
    asset_id: uuid.UUID,
    update_data: Dict[str, Any]
) -> Asset:
    """Update asset metadata."""
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    
    if not asset:
        return None
    
    # Handle tags separately
    if 'tags' in update_data:
        tags = update_data.pop('tags')
        # Remove existing tags
        db.query(AssetTag).filter(AssetTag.asset_id == asset_id).delete()
        # Add new tags
        for tag_name in tags:
            tag = AssetTag(asset_id=asset_id, tag_name=tag_name, tag_type="user")
            db.add(tag)
    
    # Update other fields
    for field, value in update_data.items():
        # Map legacy 'metadata' field to 'metadata_json'
        if field == 'metadata':
            setattr(asset, 'metadata_json', value)
            continue
        if hasattr(asset, field):
            setattr(asset, field, value)
    
    db.commit()
    db.refresh(asset)
    return asset


def delete_asset(db: Session, asset_id: uuid.UUID):
    """Delete an asset and its related records."""
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if asset:
        db.delete(asset)
        db.commit()


def increment_view_count(db: Session, asset_id: uuid.UUID):
    """Increment the view count for an asset."""
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if asset:
        asset.view_count += 1
        asset.last_accessed_at = datetime.utcnow()
        db.commit()


def increment_download_count(db: Session, asset_id: uuid.UUID):
    """Increment the download count for an asset."""
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if asset:
        asset.download_count += 1
        asset.last_accessed_at = datetime.utcnow()
        db.commit()


def create_folder(
    db: Session,
    user_id: int,
    name: str,
    project_id: Optional[int] = None,
    parent_id: Optional[uuid.UUID] = None,
    description: Optional[str] = None,
    color: Optional[str] = None
) -> AssetFolder:
    """Create a new asset folder."""
    # Build path
    path = name
    if parent_id:
        parent = db.query(AssetFolder).filter(AssetFolder.id == parent_id).first()
        if parent:
            path = f"{parent.path}/{name}"
    
    folder = AssetFolder(
        user_id=user_id,
        project_id=project_id,
        name=name,
        description=description,
        color=color,
        parent_id=parent_id,
        path=path
    )
    db.add(folder)
    db.commit()
    db.refresh(folder)
    return folder


def get_user_folders(
    db: Session,
    user_id: int,
    project_id: Optional[int] = None,
    parent_id: Optional[uuid.UUID] = None
) -> List[AssetFolder]:
    """Get folders for a user."""
    query = db.query(AssetFolder).filter(AssetFolder.user_id == user_id)
    
    if project_id:
        query = query.filter(AssetFolder.project_id == project_id)
    
    if parent_id:
        query = query.filter(AssetFolder.parent_id == parent_id)
    
    return query.order_by(AssetFolder.name).all()


def create_collection(
    db: Session,
    user_id: int,
    name: str,
    project_id: Optional[int] = None,
    description: Optional[str] = None,
    is_public: bool = False
) -> AssetCollection:
    """Create a new asset collection."""
    collection = AssetCollection(
        user_id=user_id,
        project_id=project_id,
        name=name,
        description=description,
        is_public=is_public
    )
    db.add(collection)
    db.commit()
    db.refresh(collection)
    return collection


def get_user_collections(
    db: Session,
    user_id: int,
    project_id: Optional[int] = None
) -> List[AssetCollection]:
    """Get collections for a user."""
    query = db.query(AssetCollection).filter(AssetCollection.user_id == user_id)
    
    if project_id:
        query = query.filter(AssetCollection.project_id == project_id)
    
    return query.order_by(desc(AssetCollection.created_at)).all()


def add_asset_to_collection(
    db: Session,
    collection_id: uuid.UUID,
    asset_id: uuid.UUID,
    sort_order: int = 0
) -> AssetCollectionItem:
    """Add an asset to a collection."""
    item = AssetCollectionItem(
        collection_id=collection_id,
        asset_id=asset_id,
        sort_order=sort_order
    )
    db.add(item)
    
    # Update collection asset count
    collection = db.query(AssetCollection).filter(AssetCollection.id == collection_id).first()
    if collection:
        collection.asset_count += 1
    
    db.commit()
    db.refresh(item)
    return item


def create_asset_tag(
    db: Session,
    asset_id: uuid.UUID,
    tag_name: str,
    tag_type: str = "user",
    confidence: Optional[float] = None
) -> AssetTag:
    """Create a new asset tag."""
    tag = AssetTag(
        asset_id=asset_id,
        tag_name=tag_name,
        tag_type=tag_type,
        confidence=confidence
    )
    db.add(tag)
    db.commit()
    db.refresh(tag)
    return tag


def track_asset_usage(
    db: Session,
    asset_id: uuid.UUID,
    usage_type: str,
    usage_context: Optional[str] = None,
    reference_id: Optional[str] = None,
    usage_data: Optional[Dict[str, Any]] = None
) -> AssetUsage:
    """Track asset usage."""
    usage = AssetUsage(
        asset_id=asset_id,
        usage_type=usage_type,
        usage_context=usage_context,
        reference_id=reference_id,
        usage_data=usage_data
    )
    db.add(usage)
    db.commit()
    db.refresh(usage)
    return usage




