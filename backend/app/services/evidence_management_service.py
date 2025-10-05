"""
Evidence & Artifact Management Service

Provides evidence and artifact management:
- Thumbnail generation for screenshots
- Evidence metadata extraction
- Rich evidence preview API
- Evidence search and filtering
- Artifact caching strategy
"""
from typing import Dict, List, Optional, Any
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone
from PIL import Image
import io
import hashlib
import json

from app.models.reporting import EvidenceArtifact
from app.core.logging import get_logger

logger = get_logger(__name__)


class EvidenceManagementService:
    """Service for managing evidence and artifacts."""
    
    def __init__(self, db: Session):
        self.db = db
        self.thumbnail_cache = {}  # In-memory cache for thumbnails
    
    def generate_thumbnail(
        self,
        artifact_id: int,
        image_data: bytes,
        max_width: int = 300,
        max_height: int = 200
    ) -> Dict[str, Any]:
        """
        Generate thumbnail for screenshot artifact.
        
        Args:
            artifact_id: Artifact ID
            image_data: Original image bytes
            max_width: Maximum thumbnail width
            max_height: Maximum thumbnail height
            
        Returns:
            Thumbnail metadata and data
        """
        try:
            # Open image
            image = Image.open(io.BytesIO(image_data))
            original_size = image.size
            
            # Calculate thumbnail size maintaining aspect ratio
            image.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)
            thumbnail_size = image.size
            
            # Convert to bytes
            thumbnail_buffer = io.BytesIO()
            image.save(thumbnail_buffer, format='JPEG', quality=85, optimize=True)
            thumbnail_data = thumbnail_buffer.getvalue()
            
            # Generate cache key
            cache_key = hashlib.md5(thumbnail_data).hexdigest()
            
            # Store in cache
            self.thumbnail_cache[cache_key] = {
                "data": thumbnail_data,
                "size": thumbnail_size,
                "created_at": datetime.now(timezone.utc)
            }
            
            return {
                "artifact_id": artifact_id,
                "thumbnail_size": thumbnail_size,
                "original_size": original_size,
                "file_size": len(thumbnail_data),
                "cache_key": cache_key,
                "format": "JPEG",
                "quality": 85
            }
            
        except Exception as e:
            logger.error(f"Failed to generate thumbnail for artifact {artifact_id}: {e}")
            raise
    
    def extract_evidence_metadata(
        self,
        artifact_id: int,
        artifact_type: str,
        artifact_data: Optional[bytes] = None
    ) -> Dict[str, Any]:
        """
        Extract metadata from evidence artifact.
        
        Args:
            artifact_id: Artifact ID
            artifact_type: Type of artifact (screenshot, document, etc.)
            artifact_data: Optional artifact data for analysis
            
        Returns:
            Extracted metadata
        """
        metadata = {
            "artifact_id": artifact_id,
            "artifact_type": artifact_type,
            "extracted_at": datetime.now(timezone.utc).isoformat(),
            "properties": {}
        }
        
        if artifact_type == "screenshot" and artifact_data:
            try:
                image = Image.open(io.BytesIO(artifact_data))
                metadata["properties"] = {
                    "dimensions": {
                        "width": image.size[0],
                        "height": image.size[1]
                    },
                    "format": image.format,
                    "mode": image.mode,
                    "file_size": len(artifact_data),
                    "aspect_ratio": round(image.size[0] / image.size[1], 2) if image.size[1] > 0 else 0
                }
                
                # Extract EXIF data if available
                if hasattr(image, '_getexif') and image._getexif():
                    metadata["properties"]["exif"] = dict(image._getexif())
                    
            except Exception as e:
                logger.error(f"Failed to extract image metadata: {e}")
                metadata["properties"]["error"] = str(e)
        
        elif artifact_type == "document":
            metadata["properties"] = {
                "file_size": len(artifact_data) if artifact_data else 0,
                "encoding": "utf-8"  # Assume UTF-8 for text documents
            }
        
        return metadata
    
    def get_rich_evidence_preview(
        self,
        project_id: int,
        issue_id: str,
        evidence_types: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Get rich evidence preview with thumbnails and metadata.
        
        Args:
            project_id: Project ID
            issue_id: Issue ID
            evidence_types: Optional filter by evidence types
            
        Returns:
            Rich evidence preview data
        """
        # Query evidence artifacts
        query = self.db.query(EvidenceArtifact).filter(
            EvidenceArtifact.project_id == project_id,
            EvidenceArtifact.issue_id == issue_id
        )
        
        if evidence_types:
            query = query.filter(EvidenceArtifact.artifact_type.in_(evidence_types))
        
        artifacts = query.all()
        
        evidence_items = []
        for artifact in artifacts:
            item = {
                "artifact_id": artifact.id,
                "artifact_type": artifact.artifact_type,
                "artifact_name": artifact.artifact_name,
                "created_at": artifact.created_at.isoformat() if artifact.created_at else None,
                "metadata": artifact.artifact_metadata or {},
                "has_thumbnail": False,
                "thumbnail_url": None,
                "preview_available": True
            }
            
            # Check if thumbnail is available in cache
            if artifact.artifact_type == "screenshot":
                cache_key = artifact.artifact_metadata.get("thumbnail_cache_key") if artifact.artifact_metadata else None
                if cache_key and cache_key in self.thumbnail_cache:
                    item["has_thumbnail"] = True
                    item["thumbnail_url"] = f"/api/v1/evidence/{artifact.id}/thumbnail"
            
            evidence_items.append(item)
        
        return {
            "project_id": project_id,
            "issue_id": issue_id,
            "total_evidence": len(evidence_items),
            "evidence_by_type": self._group_by_type(evidence_items),
            "evidence_items": evidence_items
        }
    
    def search_evidence(
        self,
        project_id: int,
        query: str,
        evidence_types: Optional[List[str]] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        limit: int = 50
    ) -> Dict[str, Any]:
        """
        Search evidence artifacts.
        
        Args:
            project_id: Project ID
            query: Search query
            evidence_types: Optional filter by types
            date_from: Optional start date
            date_to: Optional end date
            limit: Maximum results
            
        Returns:
            Search results
        """
        # Build query
        db_query = self.db.query(EvidenceArtifact).filter(
            EvidenceArtifact.project_id == project_id
        )
        
        # Apply filters
        if evidence_types:
            db_query = db_query.filter(EvidenceArtifact.artifact_type.in_(evidence_types))
        
        if date_from:
            db_query = db_query.filter(EvidenceArtifact.created_at >= date_from)
        
        if date_to:
            db_query = db_query.filter(EvidenceArtifact.created_at <= date_to)
        
        # Apply text search (simplified - would use full-text search in production)
        if query:
            db_query = db_query.filter(
                EvidenceArtifact.artifact_name.ilike(f"%{query}%")
            )
        
        # Execute query
        artifacts = db_query.limit(limit).all()
        
        results = []
        for artifact in artifacts:
            results.append({
                "artifact_id": artifact.id,
                "artifact_type": artifact.artifact_type,
                "artifact_name": artifact.artifact_name,
                "issue_id": artifact.issue_id,
                "created_at": artifact.created_at.isoformat() if artifact.created_at else None,
                "relevance_score": self._calculate_relevance(artifact, query)
            })
        
        # Sort by relevance
        results.sort(key=lambda x: x["relevance_score"], reverse=True)
        
        return {
            "project_id": project_id,
            "query": query,
            "total_results": len(results),
            "results": results,
            "filters_applied": {
                "evidence_types": evidence_types,
                "date_from": date_from.isoformat() if date_from else None,
                "date_to": date_to.isoformat() if date_to else None
            }
        }
    
    def get_cached_artifact(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """
        Get artifact from cache.
        
        Args:
            cache_key: Cache key
            
        Returns:
            Cached artifact data or None
        """
        cached = self.thumbnail_cache.get(cache_key)
        
        if cached:
            # Check if cache is still valid (24 hours)
            created_at = cached.get("created_at")
            if created_at and datetime.now(timezone.utc) - created_at < timedelta(hours=24):
                return cached
            else:
                # Remove expired cache
                del self.thumbnail_cache[cache_key]
        
        return None
    
    def cache_artifact(
        self,
        artifact_id: int,
        artifact_data: bytes,
        artifact_type: str,
        ttl_hours: int = 24
    ) -> str:
        """
        Cache artifact data.
        
        Args:
            artifact_id: Artifact ID
            artifact_data: Artifact data
            artifact_type: Artifact type
            ttl_hours: Time to live in hours
            
        Returns:
            Cache key
        """
        cache_key = hashlib.md5(f"{artifact_id}_{artifact_type}".encode()).hexdigest()
        
        self.thumbnail_cache[cache_key] = {
            "artifact_id": artifact_id,
            "data": artifact_data,
            "artifact_type": artifact_type,
            "created_at": datetime.now(timezone.utc),
            "expires_at": datetime.now(timezone.utc) + timedelta(hours=ttl_hours)
        }
        
        return cache_key
    
    def clean_expired_cache(self):
        """Remove expired items from cache."""
        now = datetime.now(timezone.utc)
        expired_keys = [
            key for key, value in self.thumbnail_cache.items()
            if value.get("expires_at") and value["expires_at"] < now
        ]
        
        for key in expired_keys:
            del self.thumbnail_cache[key]
        
        logger.info(f"Cleaned {len(expired_keys)} expired cache items")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        total_items = len(self.thumbnail_cache)
        total_size = sum(len(item.get("data", b"")) for item in self.thumbnail_cache.values())
        
        now = datetime.now(timezone.utc)
        expired_count = sum(
            1 for item in self.thumbnail_cache.values()
            if item.get("expires_at") and item["expires_at"] < now
        )
        
        return {
            "total_items": total_items,
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "expired_items": expired_count,
            "active_items": total_items - expired_count
        }
    
    # Helper methods
    
    def _group_by_type(self, evidence_items: List[Dict]) -> Dict[str, int]:
        """Group evidence items by type."""
        grouped = {}
        for item in evidence_items:
            artifact_type = item.get("artifact_type", "unknown")
            grouped[artifact_type] = grouped.get(artifact_type, 0) + 1
        return grouped
    
    def _calculate_relevance(self, artifact: EvidenceArtifact, query: str) -> float:
        """Calculate relevance score for search result."""
        score = 0.0
        query_lower = query.lower()
        
        # Check artifact name
        if artifact.artifact_name and query_lower in artifact.artifact_name.lower():
            score += 1.0
        
        # Check artifact type
        if artifact.artifact_type and query_lower in artifact.artifact_type.lower():
            score += 0.5
        
        # Check metadata
        if artifact.artifact_metadata:
            metadata_str = json.dumps(artifact.artifact_metadata).lower()
            if query_lower in metadata_str:
                score += 0.3
        
        return score
    
    def filter_evidence(
        self,
        project_id: int,
        filters: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Filter evidence by multiple criteria.
        
        Args:
            project_id: Project ID
            filters: Filter criteria
            
        Returns:
            Filtered evidence list
        """
        query = self.db.query(EvidenceArtifact).filter(
            EvidenceArtifact.project_id == project_id
        )
        
        # Apply filters
        if "artifact_types" in filters:
            query = query.filter(EvidenceArtifact.artifact_type.in_(filters["artifact_types"]))
        
        if "issue_ids" in filters:
            query = query.filter(EvidenceArtifact.issue_id.in_(filters["issue_ids"]))
        
        if "date_from" in filters:
            query = query.filter(EvidenceArtifact.created_at >= filters["date_from"])
        
        if "date_to" in filters:
            query = query.filter(EvidenceArtifact.created_at <= filters["date_to"])
        
        artifacts = query.all()
        
        return [
            {
                "artifact_id": a.id,
                "artifact_type": a.artifact_type,
                "artifact_name": a.artifact_name,
                "issue_id": a.issue_id,
                "created_at": a.created_at.isoformat() if a.created_at else None
            }
            for a in artifacts
        ]
