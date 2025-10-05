"""
Asset Service

Core service for handling asset upload, processing, and management.
"""
from typing import Optional, Dict, Any, List, Tuple
from fastapi import UploadFile, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import hashlib
import os
import uuid
import mimetypes
from pathlib import Path
import shutil
try:
    import aiofiles  # type: ignore
except Exception:
    aiofiles = None

from app.core.config import settings
from app.core.logging import get_logger
from app.models.asset_library import Asset, AssetType, AssetStatus
from app.services.signed_urls import generate_signed_url
from app.crud import asset_library as asset_crud

logger = get_logger(__name__)


class AssetService:
    """Service for asset management operations."""
    
    def __init__(self, db: Session):
        self.db = db
        self.upload_dir = Path(settings.UPLOAD_DIR if hasattr(settings, 'UPLOAD_DIR') else "uploads/assets")
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        
    async def upload_asset(
        self,
        file: UploadFile,
        user_id: int,
        project_id: Optional[int] = None,
        folder_id: Optional[uuid.UUID] = None,
        title: Optional[str] = None,
        description: Optional[str] = None,
        alt_text: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> Asset:
        """
        Upload and process a new asset.
        """
        try:
            # Validate file
            if not file.filename:
                raise HTTPException(status_code=400, detail="No filename provided")
            
            # Read file content
            content = await file.read()
            file_size = len(content)
            
            # Calculate file hash for deduplication
            file_hash = hashlib.sha256(content).hexdigest()
            
            # Check for duplicate
            existing_asset = self._check_duplicate(user_id, file_hash)
            if existing_asset:
                logger.info(f"Duplicate asset found: {existing_asset.id}")
                return existing_asset
            
            # Determine asset type and validate
            mime_type = file.content_type or mimetypes.guess_type(file.filename)[0] or "application/octet-stream"
            asset_type = self._determine_asset_type(mime_type)
            
            # Validate file size
            max_size = self._get_max_file_size(asset_type)
            if file_size > max_size:
                raise HTTPException(
                    status_code=413, 
                    detail=f"File too large. Maximum size for {asset_type} is {max_size // (1024*1024)}MB"
                )
            
            # Generate unique filename
            file_extension = Path(file.filename).suffix
            unique_filename = f"{uuid.uuid4()}{file_extension}"
            
            # Create user directory
            user_dir = self.upload_dir / str(user_id)
            user_dir.mkdir(exist_ok=True)
            
            # Save file (async if aiofiles available, else sync fallback)
            file_path = user_dir / unique_filename
            if aiofiles is not None:
                async with aiofiles.open(file_path, 'wb') as f:
                    await f.write(content)
            else:
                with open(file_path, 'wb') as f:
                    f.write(content)
            
            # Extract metadata
            metadata = await self._extract_metadata(file_path, mime_type)
            
            # Create asset record
            asset = asset_crud.create_asset(
                db=self.db,
                user_id=user_id,
                project_id=project_id,
                filename=unique_filename,
                original_filename=file.filename,
                file_path=str(file_path),
                file_size=file_size,
                mime_type=mime_type,
                file_hash=file_hash,
                asset_type=asset_type,
                folder_id=folder_id,
                title=title or file.filename,
                description=description,
                alt_text=alt_text,
                metadata=metadata
            )
            
            # Add tags if provided
            if tags:
                for tag_name in tags:
                    asset_crud.create_asset_tag(
                        db=self.db,
                        asset_id=asset.id,
                        tag_name=tag_name.strip(),
                        tag_type="user"
                    )
            
            # Update asset status to ready
            asset_crud.update_asset(
                db=self.db,
                asset_id=asset.id,
                update_data={"status": AssetStatus.READY}
            )
            
            logger.info(f"Asset uploaded successfully: {asset.id}")
            return asset
            
        except Exception as e:
            logger.error(f"Failed to upload asset: {str(e)}")
            # Clean up file if it was created
            if 'file_path' in locals() and Path(file_path).exists():
                os.unlink(file_path)
            raise
    
    async def delete_asset(self, asset_id: uuid.UUID):
        """
        Delete an asset and its file.
        """
        try:
            asset = self.db.query(Asset).filter(Asset.id == asset_id).first()
            if not asset:
                return
            
            # Delete file from storage
            if os.path.exists(asset.file_path):
                os.unlink(asset.file_path)
            
            # Delete database record
            asset_crud.delete_asset(self.db, asset_id)
            
            logger.info(f"Asset deleted successfully: {asset_id}")
            
        except Exception as e:
            logger.error(f"Failed to delete asset: {str(e)}")
            raise
    
    async def stream_asset(self, asset: Asset) -> StreamingResponse:
        """
        Stream an asset file for download.
        """
        try:
            if not os.path.exists(asset.file_path):
                raise HTTPException(status_code=404, detail="Asset file not found")
            
            def file_generator():
                with open(asset.file_path, "rb") as file:
                    while chunk := file.read(8192):
                        yield chunk
            
            return StreamingResponse(
                file_generator(),
                media_type=asset.mime_type,
                headers={
                    "Content-Disposition": f"attachment; filename={asset.original_filename}",
                    "Content-Length": str(asset.file_size)
                }
            )
            
        except Exception as e:
            logger.error(f"Failed to stream asset: {str(e)}")
            raise HTTPException(status_code=500, detail="Failed to stream asset")

    def get_signed_download_url(self, asset: Asset, *, ttl_seconds: int = 300) -> Tuple[str, Optional[str]]:
        """
        Return a URL and optional expiry for downloading the asset.

        Behavior:
        - If the file is stored on GCS (path starts with gs://), return a short‑lived signed URL.
        - Otherwise (local filesystem), return the API streaming endpoint as a fallback.
        """
        try:
            file_uri = asset.file_path
            # Prefer signed URL for GCS
            if file_uri.startswith("gs://"):
                url, expires_at = generate_signed_url(file_uri, ttl_seconds=ttl_seconds)
                return url, expires_at

            # Fallback: use authenticated API streaming route
            return f"/api/v1/asset-library/assets/{asset.id}/download", None
        except Exception as e:
            logger.error(f"Failed to create signed URL for asset {asset.id}: {e}")
            # Safe fallback to streaming endpoint
            return f"/api/v1/asset-library/assets/{asset.id}/download", None
    
    def create_asset_from_external(
        self,
        *,
        user_id: int,
        project_id: Optional[int],
        folder_id: Optional[uuid.UUID],
        original_filename: str,
        storage_uri: str,
        file_size: int,
        mime_type: str,
        checksum_sha256: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        alt_text: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> Asset:
        """Create an asset record for a file uploaded externally (e.g., via signed URL).

        storage_uri can be gs://bucket/key or an absolute local path (file://... or path).
        checksum_sha256 must be the hex SHA-256 of file contents for deduplication.
        """
        try:
            asset_type = self._determine_asset_type(mime_type)
            # Determine file path string to store
            if storage_uri.startswith("file://"):
                file_path_str = storage_uri[7:]
            else:
                file_path_str = storage_uri

            # Dedup check (by user and sha)
            existing = self._check_duplicate(user_id, checksum_sha256)
            if existing:
                return existing

            metadata = {"type": asset_type}
            asset = asset_crud.create_asset(
                db=self.db,
                user_id=user_id,
                project_id=project_id,
                filename=Path(original_filename).name,
                original_filename=original_filename,
                file_path=file_path_str,
                file_size=file_size,
                mime_type=mime_type,
                file_hash=checksum_sha256,
                asset_type=asset_type,
                folder_id=folder_id,
                title=title or original_filename,
                description=description,
                alt_text=alt_text,
                metadata=metadata,
            )
            if tags:
                for tag_name in tags:
                    asset_crud.create_asset_tag(
                        db=self.db,
                        asset_id=asset.id,
                        tag_name=tag_name.strip(),
                        tag_type="user",
                    )
            asset_crud.update_asset(
                db=self.db,
                asset_id=asset.id,
                update_data={"status": AssetStatus.READY},
            )
            return asset
        except Exception as e:
            logger.error(f"Failed to create asset from external upload: {e}")
            raise
    
    def _check_duplicate(self, user_id: int, file_hash: str) -> Optional[Asset]:
        """Check if an asset with the same hash already exists for the user."""
        return self.db.query(Asset).filter(
            Asset.user_id == user_id,
            Asset.file_hash == file_hash,
            Asset.status != AssetStatus.FAILED
        ).first()
    
    def _determine_asset_type(self, mime_type: str) -> str:
        """Determine asset type from MIME type."""
        if mime_type.startswith("image/"):
            return AssetType.IMAGE
        elif mime_type.startswith("video/"):
            return AssetType.VIDEO
        elif mime_type.startswith("audio/"):
            return AssetType.AUDIO
        elif mime_type in [
            "application/pdf",
            "application/msword",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "application/vnd.ms-excel",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "application/vnd.ms-powerpoint",
            "application/vnd.openxmlformats-officedocument.presentationml.presentation",
            "text/plain",
            "text/csv"
        ]:
            return AssetType.DOCUMENT
        elif mime_type in [
            "application/zip",
            "application/x-rar-compressed",
            "application/x-7z-compressed",
            "application/gzip"
        ]:
            return AssetType.ARCHIVE
        else:
            return AssetType.OTHER
    
    def _get_max_file_size(self, asset_type: str) -> int:
        """Get maximum file size for asset type in bytes."""
        size_limits = {
            AssetType.IMAGE: 50 * 1024 * 1024,      # 50MB
            AssetType.VIDEO: 500 * 1024 * 1024,     # 500MB
            AssetType.AUDIO: 100 * 1024 * 1024,     # 100MB
            AssetType.DOCUMENT: 100 * 1024 * 1024,  # 100MB
            AssetType.ARCHIVE: 200 * 1024 * 1024,   # 200MB
            AssetType.OTHER: 50 * 1024 * 1024       # 50MB
        }
        return size_limits.get(asset_type, 50 * 1024 * 1024)
    
    async def _extract_metadata(self, file_path: Path, mime_type: str) -> Dict[str, Any]:
        """Extract metadata from the uploaded file."""
        metadata = {}
        
        try:
            if mime_type.startswith("image/"):
                # For images, we could use PIL to extract dimensions
                # For now, return basic metadata
                metadata["type"] = "image"
                # In production, add PIL/Pillow integration:
                # from PIL import Image
                # with Image.open(file_path) as img:
                #     metadata["width"] = img.width
                #     metadata["height"] = img.height
                #     metadata["format"] = img.format
                
            elif mime_type.startswith("video/"):
                metadata["type"] = "video"
                # In production, add ffmpeg integration for video metadata
                
            elif mime_type.startswith("audio/"):
                metadata["type"] = "audio"
                # In production, add audio metadata extraction
                
            else:
                metadata["type"] = "document"
            
            # Add file stats
            stat = file_path.stat()
            metadata["file_modified"] = stat.st_mtime
            
        except Exception as e:
            logger.warning(f"Failed to extract metadata: {str(e)}")
        
        return metadata




