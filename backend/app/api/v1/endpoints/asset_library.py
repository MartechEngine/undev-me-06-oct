"""
Asset Library API Endpoints

RESTful API endpoints for the Digital Asset Management system.
"""
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, Form
from fastapi.responses import StreamingResponse, Response, JSONResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
import uuid
import os
from pathlib import Path

from app.core.dependencies import get_db, get_current_user
from app.models.user import User
from app.models.asset_library import Asset, AssetFolder, AssetCollection, AssetTag, AssetType, AssetStatus, AssetCollectionItem
from app.crud import asset_library as asset_crud
from app.services.asset_service import AssetService
from app.core.logging import get_logger
from app.core.config import settings
from app.services.signed_urls import generate_signed_upload_url

router = APIRouter()
logger = get_logger(__name__)


# Request/Response Models
class AssetResponse(BaseModel):
    id: str
    filename: str
    original_filename: str
    file_size: int
    mime_type: str
    asset_type: str
    status: str
    title: Optional[str] = None
    description: Optional[str] = None
    alt_text: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    folder_id: Optional[str] = None
    is_public: bool = False
    is_favorite: bool = False
    download_count: int = 0
    view_count: int = 0
    created_at: str
    updated_at: str
    tags: List[str] = []


class FolderResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    color: Optional[str] = None
    parent_id: Optional[str] = None
    path: str
    is_public: bool = False
    asset_count: int = 0
    created_at: str
    updated_at: str


class CollectionResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    cover_asset_id: Optional[str] = None
    is_public: bool = False
    is_shared: bool = False
    asset_count: int = 0
    created_at: str
    updated_at: str


class AssetInCollectionResponse(BaseModel):
    item_id: str
    id: str
    filename: str
    original_filename: str
    file_size: int
    mime_type: str
    asset_type: str
    status: str
    title: Optional[str] = None
    description: Optional[str] = None
    alt_text: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    folder_id: Optional[str] = None
    is_public: bool = False
    is_favorite: bool = False
    download_count: int = 0
    view_count: int = 0
    created_at: str
    updated_at: str
    tags: List[str] = []


class AssetUploadResponse(BaseModel):
    asset_id: str
    filename: str
    status: str
    message: str


class FolderCreate(BaseModel):
    name: str = Field(..., max_length=255)
    description: Optional[str] = None
    color: Optional[str] = None
    parent_id: Optional[str] = None


class CollectionCreate(BaseModel):
    name: str = Field(..., max_length=255)
    description: Optional[str] = None
    is_public: bool = False


class AssetUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    alt_text: Optional[str] = None
    folder_id: Optional[str] = None
    is_favorite: Optional[bool] = None
    tags: Optional[List[str]] = None


class SignedUrlResponse(BaseModel):
    url: str
    expires_at: Optional[str] = None


class SignedUploadURLRequest(BaseModel):
    original_filename: str
    content_type: str
    project_id: Optional[int] = None
    folder_id: Optional[str] = None


class SignedUploadURLResponse(BaseModel):
    upload_url: str
    expires_at: str
    storage_uri: str  # e.g., gs://bucket/key
    key: str


class FinalizeExternalUploadRequest(BaseModel):
    original_filename: str
    storage_uri: str
    file_size: int
    mime_type: str
    checksum_sha256: str
    project_id: Optional[int] = None
    folder_id: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    alt_text: Optional[str] = None
    tags: Optional[List[str]] = None


@router.post("/asset-library/upload", response_model=AssetUploadResponse)
async def upload_asset(
    file: UploadFile = File(...),
    project_id: Optional[int] = Form(None),
    folder_id: Optional[str] = Form(None),
    title: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    alt_text: Optional[str] = Form(None),
    tags: Optional[str] = Form(None),  # Comma-separated tags
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Upload a new asset to the library.
    """
    try:
        asset_service = AssetService(db)
        
        # Parse tags if provided
        tag_list = []
        if tags:
            tag_list = [tag.strip() for tag in tags.split(",") if tag.strip()]
        
        asset = await asset_service.upload_asset(
            file=file,
            user_id=current_user.id,
            project_id=project_id,
            folder_id=uuid.UUID(folder_id) if folder_id else None,
            title=title,
            description=description,
            alt_text=alt_text,
            tags=tag_list
        )
        
        return AssetUploadResponse(
            asset_id=str(asset.id),
            filename=asset.filename,
            status=asset.status,
            message="Asset uploaded successfully"
        )
        
    except Exception as e:
        logger.error(f"Failed to upload asset: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to upload asset")


@router.get("/asset-library/assets", response_model=List[AssetResponse])
async def list_assets(
    project_id: Optional[int] = Query(None, description="Filter by project ID"),
    folder_id: Optional[str] = Query(None, description="Filter by folder ID"),
    asset_type: Optional[AssetType] = Query(None, description="Filter by asset type"),
    status: Optional[AssetStatus] = Query(None, description="Filter by status"),
    search: Optional[str] = Query(None, description="Search in filename, title, description"),
    tags: Optional[str] = Query(None, description="Filter by tags (comma-separated)"),
    favorites_only: bool = Query(False, description="Show only favorite assets"),
    limit: int = Query(50, ge=1, le=200, description="Number of assets to return"),
    offset: int = Query(0, ge=0, description="Number of assets to skip"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List assets with filtering and search capabilities.
    """
    try:
        # Parse tags if provided
        tag_list = []
        if tags:
            tag_list = [tag.strip() for tag in tags.split(",") if tag.strip()]
        
        assets = asset_crud.get_user_assets(
            db=db,
            user_id=current_user.id,
            project_id=project_id,
            folder_id=uuid.UUID(folder_id) if folder_id else None,
            asset_type=asset_type,
            status=status,
            search=search,
            tags=tag_list,
            favorites_only=favorites_only,
            limit=limit,
            offset=offset
        )
        
        return [
            AssetResponse(
                id=str(asset.id),
                filename=asset.filename,
                original_filename=asset.original_filename,
                file_size=asset.file_size,
                mime_type=asset.mime_type,
                asset_type=asset.asset_type,
                status=asset.status,
                title=asset.title,
                description=asset.description,
                alt_text=asset.alt_text,
                metadata=asset.metadata_json,
                folder_id=str(asset.folder_id) if asset.folder_id else None,
                is_public=asset.is_public,
                is_favorite=asset.is_favorite,
                download_count=asset.download_count,
                view_count=asset.view_count,
                created_at=asset.created_at.isoformat(),
                updated_at=asset.updated_at.isoformat(),
                tags=[tag.tag_name for tag in asset.tags]
            )
            for asset in assets
        ]
        
    except Exception as e:
        logger.error(f"Failed to list assets: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to list assets")


@router.get("/asset-library/assets/{asset_id}", response_model=AssetResponse)
async def get_asset(
    asset_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get a specific asset by ID.
    """
    try:
        asset = asset_crud.get_asset(
            db=db,
            asset_id=uuid.UUID(asset_id),
            user_id=current_user.id
        )
        
        if not asset:
            raise HTTPException(status_code=404, detail="Asset not found")
        
        # Increment view count
        asset_crud.increment_view_count(db=db, asset_id=asset.id)
        
        return AssetResponse(
            id=str(asset.id),
            filename=asset.filename,
            original_filename=asset.original_filename,
            file_size=asset.file_size,
            mime_type=asset.mime_type,
            asset_type=asset.asset_type,
            status=asset.status,
            title=asset.title,
            description=asset.description,
            alt_text=asset.alt_text,
            metadata=asset.metadata_json,
            folder_id=str(asset.folder_id) if asset.folder_id else None,
            is_public=asset.is_public,
            is_favorite=asset.is_favorite,
            download_count=asset.download_count,
            view_count=asset.view_count,
            created_at=asset.created_at.isoformat(),
            updated_at=asset.updated_at.isoformat(),
            tags=[tag.tag_name for tag in asset.tags]
        )
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid asset ID")
    except Exception as e:
        logger.error(f"Failed to get asset: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get asset")


@router.get("/asset-library/assets/{asset_id}/signed-url", response_model=SignedUrlResponse)
async def get_asset_signed_url(
    asset_id: str,
    ttl_seconds: int = Query(300, ge=1, le=3600, description="Time-to-live for the signed URL in seconds"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return a short-lived signed URL for asset download/preview when supported.

    - If stored in GCS, returns a signed HTTPS URL with expiry.
    - If stored locally, returns API fallback URL (authenticated stream) without expiry.
    """
    try:
        asset = asset_crud.get_asset(
            db=db,
            asset_id=uuid.UUID(asset_id),
            user_id=current_user.id,
        )
        if not asset:
            raise HTTPException(status_code=404, detail="Asset not found")

        asset_service = AssetService(db)
        url, expires_at = asset_service.get_signed_download_url(asset, ttl_seconds=ttl_seconds)
        return SignedUrlResponse(url=url, expires_at=expires_at)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid asset ID")
    except Exception as e:
        logger.error(f"Failed to get signed URL: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get signed URL")


@router.put("/asset-library/assets/{asset_id}", response_model=AssetResponse)
async def update_asset(
    asset_id: str,
    update_data: AssetUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update asset metadata.
    """
    try:
        asset = asset_crud.get_asset(
            db=db,
            asset_id=uuid.UUID(asset_id),
            user_id=current_user.id
        )
        
        if not asset:
            raise HTTPException(status_code=404, detail="Asset not found")
        
        updated_asset = asset_crud.update_asset(
            db=db,
            asset_id=asset.id,
            update_data=update_data.dict(exclude_unset=True)
        )
        
        return AssetResponse(
            id=str(updated_asset.id),
            filename=updated_asset.filename,
            original_filename=updated_asset.original_filename,
            file_size=updated_asset.file_size,
            mime_type=updated_asset.mime_type,
            asset_type=updated_asset.asset_type,
            status=updated_asset.status,
            title=updated_asset.title,
            description=updated_asset.description,
            alt_text=updated_asset.alt_text,
            metadata=updated_asset.metadata_json,
            folder_id=str(updated_asset.folder_id) if updated_asset.folder_id else None,
            is_public=updated_asset.is_public,
            is_favorite=updated_asset.is_favorite,
            download_count=updated_asset.download_count,
            view_count=updated_asset.view_count,
            created_at=updated_asset.created_at.isoformat(),
            updated_at=updated_asset.updated_at.isoformat(),
            tags=[tag.tag_name for tag in updated_asset.tags]
        )
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid asset ID")
    except Exception as e:
        logger.error(f"Failed to update asset: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to update asset")


@router.delete("/asset-library/assets/{asset_id}")
async def delete_asset(
    asset_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete an asset.
    """
    try:
        asset = asset_crud.get_asset(
            db=db,
            asset_id=uuid.UUID(asset_id),
            user_id=current_user.id
        )
        
        if not asset:
            raise HTTPException(status_code=404, detail="Asset not found")
        
        asset_service = AssetService(db)
        await asset_service.delete_asset(asset_id=asset.id)
        
        return {"message": "Asset deleted successfully"}
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid asset ID")
    except Exception as e:
        logger.error(f"Failed to delete asset: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to delete asset")


@router.get("/asset-library/assets/{asset_id}/download")
async def download_asset(
    asset_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Download an asset file.
    """
    try:
        asset = asset_crud.get_asset(
            db=db,
            asset_id=uuid.UUID(asset_id),
            user_id=current_user.id
        )
        
        if not asset:
            raise HTTPException(status_code=404, detail="Asset not found")
        
        # Increment download count
        asset_crud.increment_download_count(db=db, asset_id=asset.id)
        
        # Return file stream
        asset_service = AssetService(db)
        return await asset_service.stream_asset(asset)
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid asset ID")
    except Exception as e:
        logger.error(f"Failed to download asset: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to download asset")


@router.head("/asset-library/assets/{asset_id}/head")
async def head_asset(
    asset_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return headers (Content-Type, Content-Length, Disposition) without body."""
    try:
        asset = asset_crud.get_asset(
            db=db,
            asset_id=uuid.UUID(asset_id),
            user_id=current_user.id,
        )
        if not asset:
            raise HTTPException(status_code=404, detail="Asset not found")
        headers = {
            "Content-Type": asset.mime_type,
            "Content-Length": str(asset.file_size),
            "Content-Disposition": f"attachment; filename={asset.original_filename}",
        }
        return Response(status_code=200, headers=headers)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid asset ID")
    except Exception as e:
        logger.error(f"Failed to HEAD asset: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to read asset headers")


@router.post("/asset-library/upload-url", response_model=SignedUploadURLResponse)
async def create_signed_upload_url(
    payload: SignedUploadURLRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a signed upload URL for direct browser upload to GCS.

    Only enabled when STORAGE_PROVIDER=gcs and GCS_BUCKET_PROJECT is configured.
    """
    try:
        if getattr(settings, "STORAGE_PROVIDER", "local").lower() != "gcs" or not getattr(settings, "GCS_BUCKET_PROJECT", None):
            raise HTTPException(status_code=400, detail="Signed uploads not supported in this environment")

        bucket = settings.GCS_BUCKET_PROJECT
        # Key scheme: users/{user_id}/projects/{project_id or 0}/assets/{uuid4}-{sanitized}
        safe_name = (payload.original_filename or "upload").replace("/", "_")
        key = f"users/{current_user.id}/projects/{payload.project_id or 0}/assets/{uuid.uuid4()}-{safe_name}"
        upload_url, expires_at = generate_signed_upload_url(
            bucket_name=bucket,
            key=key,
            content_type=payload.content_type,
            ttl_seconds=300,
        )
        storage_uri = f"gs://{bucket}/{key}"
        return SignedUploadURLResponse(upload_url=upload_url, expires_at=expires_at, storage_uri=storage_uri, key=key)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create signed upload URL: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create signed upload URL")


@router.post("/asset-library/finalize-upload", response_model=AssetResponse)
async def finalize_external_upload(
    payload: FinalizeExternalUploadRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Finalize an externally uploaded asset by creating its DB record.

    Expects checksum_sha256 for dedup and integrity purposes.
    """
    try:
        folder_uuid = uuid.UUID(payload.folder_id) if payload.folder_id else None
        svc = AssetService(db)
        asset = svc.create_asset_from_external(
            user_id=current_user.id,
            project_id=payload.project_id,
            folder_id=folder_uuid,
            original_filename=payload.original_filename,
            storage_uri=payload.storage_uri,
            file_size=payload.file_size,
            mime_type=payload.mime_type,
            checksum_sha256=payload.checksum_sha256,
            title=payload.title,
            description=payload.description,
            alt_text=payload.alt_text,
            tags=payload.tags,
        )
        return AssetResponse(
            id=str(asset.id),
            filename=asset.filename,
            original_filename=asset.original_filename,
            file_size=asset.file_size,
            mime_type=asset.mime_type,
            asset_type=asset.asset_type,
            status=asset.status,
            title=asset.title,
            description=asset.description,
            alt_text=asset.alt_text,
            metadata=asset.metadata_json,
            folder_id=str(asset.folder_id) if asset.folder_id else None,
            is_public=asset.is_public,
            is_favorite=asset.is_favorite,
            download_count=asset.download_count,
            view_count=asset.view_count,
            created_at=asset.created_at.isoformat(),
            updated_at=asset.updated_at.isoformat(),
            tags=[t.tag_name for t in asset.tags],
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid payload")
    except Exception as e:
        logger.error(f"Failed to finalize external upload: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to finalize external upload")


# Folder Management Endpoints
@router.post("/asset-library/folders", response_model=FolderResponse)
async def create_folder(
    folder_data: FolderCreate,
    project_id: Optional[int] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new asset folder.
    """
    try:
        folder = asset_crud.create_folder(
            db=db,
            user_id=current_user.id,
            project_id=project_id,
            name=folder_data.name,
            description=folder_data.description,
            color=folder_data.color,
            parent_id=uuid.UUID(folder_data.parent_id) if folder_data.parent_id else None
        )
        
        return FolderResponse(
            id=str(folder.id),
            name=folder.name,
            description=folder.description,
            color=folder.color,
            parent_id=str(folder.parent_id) if folder.parent_id else None,
            path=folder.path,
            is_public=folder.is_public,
            asset_count=folder.asset_count,
            created_at=folder.created_at.isoformat(),
            updated_at=folder.updated_at.isoformat()
        )
        
    except Exception as e:
        logger.error(f"Failed to create folder: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create folder")


@router.get("/asset-library/folders", response_model=List[FolderResponse])
async def list_folders(
    project_id: Optional[int] = Query(None),
    parent_id: Optional[str] = Query(None, description="Filter by parent folder ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List asset folders.
    """
    try:
        folders = asset_crud.get_user_folders(
            db=db,
            user_id=current_user.id,
            project_id=project_id,
            parent_id=uuid.UUID(parent_id) if parent_id else None
        )
        
        return [
            FolderResponse(
                id=str(folder.id),
                name=folder.name,
                description=folder.description,
                color=folder.color,
                parent_id=str(folder.parent_id) if folder.parent_id else None,
                path=folder.path,
                is_public=folder.is_public,
                asset_count=folder.asset_count,
                created_at=folder.created_at.isoformat(),
                updated_at=folder.updated_at.isoformat()
            )
            for folder in folders
        ]
        
    except Exception as e:
        logger.error(f"Failed to list folders: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to list folders")


# Collection Management Endpoints
@router.post("/asset-library/collections", response_model=CollectionResponse)
async def create_collection(
    collection_data: CollectionCreate,
    project_id: Optional[int] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new asset collection.
    """
    try:
        collection = asset_crud.create_collection(
            db=db,
            user_id=current_user.id,
            project_id=project_id,
            name=collection_data.name,
            description=collection_data.description,
            is_public=collection_data.is_public
        )
        
        return CollectionResponse(
            id=str(collection.id),
            name=collection.name,
            description=collection.description,
            cover_asset_id=str(collection.cover_asset_id) if collection.cover_asset_id else None,
            is_public=collection.is_public,
            is_shared=collection.is_shared,
            asset_count=collection.asset_count,
            created_at=collection.created_at.isoformat(),
            updated_at=collection.updated_at.isoformat()
        )
        
    except Exception as e:
        logger.error(f"Failed to create collection: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create collection")


@router.get("/asset-library/collections", response_model=List[CollectionResponse])
async def list_collections(
    project_id: Optional[int] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List asset collections.
    """
    try:
        collections = asset_crud.get_user_collections(
            db=db,
            user_id=current_user.id,
            project_id=project_id
        )
        
        return [
            CollectionResponse(
                id=str(collection.id),
                name=collection.name,
                description=collection.description,
                cover_asset_id=str(collection.cover_asset_id) if collection.cover_asset_id else None,
                is_public=collection.is_public,
                is_shared=collection.is_shared,
                asset_count=collection.asset_count,
                created_at=collection.created_at.isoformat(),
                updated_at=collection.updated_at.isoformat()
            )
            for collection in collections
        ]
        
    except Exception as e:
        logger.error(f"Failed to list collections: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to list collections")


# Collection Items Management
class AddToCollectionRequest(BaseModel):
    asset_id: str


@router.post("/asset-library/collections/{collection_id}/items")
async def add_asset_to_collection(
    collection_id: str,
    payload: AddToCollectionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add an asset to a collection (owner-scoped)."""
    try:
        # ensure collection belongs to user
        collection = db.query(AssetCollection).filter(
            AssetCollection.id == uuid.UUID(collection_id),
            AssetCollection.user_id == current_user.id,
        ).first()
        if not collection:
            raise HTTPException(status_code=404, detail="Collection not found")

        # ensure asset belongs to user
        asset = asset_crud.get_asset(
            db=db,
            asset_id=uuid.UUID(payload.asset_id),
            user_id=current_user.id,
        )
        if not asset:
            raise HTTPException(status_code=404, detail="Asset not found")

        item = asset_crud.add_asset_to_collection(
            db=db,
            collection_id=uuid.UUID(collection_id),
            asset_id=uuid.UUID(payload.asset_id),
            sort_order=0,
        )
        return {"message": "Added to collection", "item_id": str(item.id)}
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid ID")
    except Exception as e:
        logger.error(f"Failed to add asset to collection: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to add asset to collection")


@router.get("/asset-library/collections/{collection_id}/assets", response_model=List[AssetInCollectionResponse])
async def list_assets_in_collection(
    collection_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all assets inside a specific collection (owner-scoped)."""
    try:
        # ensure collection belongs to user
        collection = db.query(AssetCollection).filter(
            AssetCollection.id == uuid.UUID(collection_id),
            AssetCollection.user_id == current_user.id,
        ).first()
        if not collection:
            raise HTTPException(status_code=404, detail="Collection not found")

        items = (
            db.query(AssetCollectionItem, Asset)
            .join(Asset, Asset.id == AssetCollectionItem.asset_id)
            .filter(AssetCollectionItem.collection_id == uuid.UUID(collection_id))
            .order_by(AssetCollectionItem.sort_order)
            .all()
        )

        results: List[AssetInCollectionResponse] = []
        for item, asset in items:
            results.append(
                AssetInCollectionResponse(
                    item_id=str(item.id),
                    id=str(asset.id),
                    filename=asset.filename,
                    original_filename=asset.original_filename,
                    file_size=asset.file_size,
                    mime_type=asset.mime_type,
                    asset_type=asset.asset_type,
                    status=asset.status,
                    title=asset.title,
                    description=asset.description,
                    alt_text=asset.alt_text,
                    metadata=asset.metadata_json,
                    folder_id=str(asset.folder_id) if asset.folder_id else None,
                    is_public=asset.is_public,
                    is_favorite=asset.is_favorite,
                    download_count=asset.download_count,
                    view_count=asset.view_count,
                    created_at=asset.created_at.isoformat(),
                    updated_at=asset.updated_at.isoformat(),
                    tags=[t.tag_name for t in asset.tags],
                )
            )
        return results
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid ID")
    except Exception as e:
        logger.error(f"Failed to list collection assets: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to list collection assets")


@router.delete("/asset-library/collections/{collection_id}/items/{item_id}")
async def remove_asset_from_collection(
    collection_id: str,
    item_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Remove an asset from a collection (owner-scoped)."""
    try:
        # ensure collection belongs to user
        collection = db.query(AssetCollection).filter(
            AssetCollection.id == uuid.UUID(collection_id),
            AssetCollection.user_id == current_user.id,
        ).first()
        if not collection:
            raise HTTPException(status_code=404, detail="Collection not found")

        item = db.query(AssetCollectionItem).filter(
            AssetCollectionItem.id == uuid.UUID(item_id),
            AssetCollectionItem.collection_id == collection.id,
        ).first()
        if not item:
            raise HTTPException(status_code=404, detail="Collection item not found")

        db.delete(item)
        # decrement count
        collection.asset_count = max(0, (collection.asset_count or 0) - 1)
        db.commit()
        return {"message": "Removed from collection"}
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid ID")
    except Exception as e:
        logger.error(f"Failed to remove asset from collection: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to remove asset from collection")




