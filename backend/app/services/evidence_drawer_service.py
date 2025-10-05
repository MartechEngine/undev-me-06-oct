from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime, timedelta
import logging
import hashlib
import os
from pathlib import Path

from app.models.evidence import (
    EvidenceItem, EvidenceAnnotation, EvidenceCollection, EvidenceCollectionItem,
    EvidenceTemplate, EvidenceType, EvidenceStatus, EvidenceSource
)
from app.schemas.evidence import (
    EvidenceItemCreate, EvidenceItemUpdate, EvidenceSearchRequest,
    EvidenceAnnotationCreate, EvidenceCollectionCreate, EvidenceTemplateCreate,
    EvidenceReviewRequest, EvidenceBulkAction, EvidenceCaptureRequest
)
from app.core.sse_manager import SSEManager

logger = logging.getLogger(__name__)

class EvidenceDrawerService:
    """
    Evidence Drawer Service for managing evidence items, collections, and workflows.
    Supports file uploads, annotations, approval workflows, and integration with reports.
    """
    
    def __init__(self, db: Session, sse_manager: SSEManager):
        self.db = db
        self.sse_manager = sse_manager

    # Evidence Item Management
    def create_evidence_item(self, project_id: int, item_data: EvidenceItemCreate) -> EvidenceItem:
        """Create a new evidence item."""
        data = item_data.dict()
        # Map API field 'metadata' to ORM attribute 'metadata_json'
        if 'metadata' in data:
            data['metadata_json'] = data.pop('metadata')
        db_item = EvidenceItem(project_id=project_id, **data)
        
        self.db.add(db_item)
        self.db.commit()
        self.db.refresh(db_item)
        
        logger.info(f"Created evidence item {db_item.id} for project {project_id}")
        return db_item

    def get_evidence_items(self, project_id: int, search_request: Optional[EvidenceSearchRequest] = None) -> Tuple[List[EvidenceItem], int]:
        """Get evidence items with optional search and filtering."""
        query = self.db.query(EvidenceItem).filter(EvidenceItem.project_id == project_id)
        
        if search_request:
            # Apply filters
            if search_request.query:
                query = query.filter(
                    EvidenceItem.name.ilike(f"%{search_request.query}%") |
                    EvidenceItem.description.ilike(f"%{search_request.query}%") |
                    EvidenceItem.content_text.ilike(f"%{search_request.query}%")
                )
            
            if search_request.types:
                query = query.filter(EvidenceItem.type.in_(search_request.types))
            
            if search_request.sources:
                query = query.filter(EvidenceItem.source.in_(search_request.sources))
            
            if search_request.statuses:
                query = query.filter(EvidenceItem.status.in_(search_request.statuses))
            
            if search_request.folder_path:
                query = query.filter(EvidenceItem.folder_path.like(f"{search_request.folder_path}%"))
            
            if search_request.date_from:
                query = query.filter(EvidenceItem.created_at >= search_request.date_from)
            
            if search_request.date_to:
                query = query.filter(EvidenceItem.created_at <= search_request.date_to)
            
            if search_request.is_favorite is not None:
                query = query.filter(EvidenceItem.is_favorite == search_request.is_favorite)
            
            if search_request.is_confidential is not None:
                query = query.filter(EvidenceItem.is_confidential == search_request.is_confidential)
            
            # Tag filtering
            if search_request.tags:
                for tag in search_request.tags:
                    query = query.filter(EvidenceItem.tags.contains([tag]))
        
        # Get total count
        total_count = query.count()
        
        # Apply pagination
        if search_request:
            query = query.offset(search_request.offset).limit(search_request.limit)
        
        # Order by creation date (newest first)
        items = query.order_by(EvidenceItem.created_at.desc()).all()
        
        return items, total_count

    def get_evidence_item(self, item_id: int, project_id: int) -> Optional[EvidenceItem]:
        """Get a specific evidence item."""
        item = self.db.query(EvidenceItem).filter(
            EvidenceItem.id == item_id,
            EvidenceItem.project_id == project_id
        ).first()
        
        if item:
            # Update usage tracking
            item.usage_count += 1
            item.last_used_at = datetime.utcnow()
            self.db.commit()
        
        return item

    def update_evidence_item(self, item_id: int, project_id: int, item_data: EvidenceItemUpdate) -> Optional[EvidenceItem]:
        """Update an evidence item."""
        db_item = self.db.query(EvidenceItem).filter(
            EvidenceItem.id == item_id,
            EvidenceItem.project_id == project_id
        ).first()
        
        if not db_item:
            return None
        
        # Update fields
        update_data = item_data.dict(exclude_unset=True)
        # Map API field 'metadata' to ORM attribute 'metadata_json'
        if 'metadata' in update_data:
            update_data['metadata_json'] = update_data.pop('metadata')
        for field, value in update_data.items():
            setattr(db_item, field, value)
        
        self.db.commit()
        self.db.refresh(db_item)
        return db_item

    def delete_evidence_item(self, item_id: int, project_id: int) -> bool:
        """Delete an evidence item."""
        db_item = self.db.query(EvidenceItem).filter(
            EvidenceItem.id == item_id,
            EvidenceItem.project_id == project_id
        ).first()
        
        if not db_item:
            return False
        
        # In a real implementation, delete associated files here
        self.db.delete(db_item)
        self.db.commit()
        
        logger.info(f"Deleted evidence item {item_id}")
        return True

    # File Upload Management
    async def initiate_file_upload(self, item_id: int, project_id: int, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Initiate file upload for an evidence item."""
        item = self.db.query(EvidenceItem).filter(
            EvidenceItem.id == item_id,
            EvidenceItem.project_id == project_id
        ).first()
        
        if not item:
            raise ValueError(f"Evidence item {item_id} not found")
        
        # Generate upload ID and secure path
        upload_id = hashlib.sha256(f"{item_id}_{datetime.utcnow().isoformat()}".encode()).hexdigest()[:16]
        
        # Update item with file information
        item.file_name = file_info.get("file_name")
        item.file_size = file_info.get("file_size")
        item.mime_type = file_info.get("mime_type")
        item.file_hash = file_info.get("file_hash")
        
        # Generate secure upload URL (in real implementation, use cloud storage)
        upload_url = f"/api/evidence/upload/{upload_id}"
        
        self.db.commit()
        
        # Emit SSE event
        await self.sse_manager.emit_event(
            f"project_{project_id}",
            "EVIDENCE_UPLOAD_INITIATED",
            {
                "evidence_item_id": item_id,
                "upload_id": upload_id,
                "file_name": item.file_name
            },
            privacy_level="internal"
        )
        
        return {
            "upload_id": upload_id,
            "upload_url": upload_url,
            "evidence_item_id": item_id
        }

    async def complete_file_upload(self, upload_id: str, file_path: str) -> Dict[str, Any]:
        """Complete file upload and process the evidence item."""
        # In a real implementation, move file to permanent storage
        # Extract text content, generate thumbnails, etc.
        
        # Emit completion event
        await self.sse_manager.emit_event(
            "global",
            "EVIDENCE_UPLOAD_COMPLETED",
            {
                "upload_id": upload_id,
                "file_path": file_path
            },
            privacy_level="internal"
        )
        
        return {"status": "completed", "file_path": file_path}

    # Annotation Management
    def create_annotation(self, item_id: int, project_id: int, user_id: int, annotation_data: EvidenceAnnotationCreate) -> EvidenceAnnotation:
        """Create an annotation on an evidence item."""
        # Verify evidence item exists and belongs to project
        item = self.db.query(EvidenceItem).filter(
            EvidenceItem.id == item_id,
            EvidenceItem.project_id == project_id
        ).first()
        
        if not item:
            raise ValueError(f"Evidence item {item_id} not found")
        
        db_annotation = EvidenceAnnotation(
            evidence_item_id=item_id,
            user_id=user_id,
            **annotation_data.dict()
        )
        
        self.db.add(db_annotation)
        self.db.commit()
        self.db.refresh(db_annotation)
        
        return db_annotation

    def get_annotations(self, item_id: int, project_id: int) -> List[EvidenceAnnotation]:
        """Get annotations for an evidence item."""
        # Verify evidence item exists and belongs to project
        item = self.db.query(EvidenceItem).filter(
            EvidenceItem.id == item_id,
            EvidenceItem.project_id == project_id
        ).first()
        
        if not item:
            return []
        
        return self.db.query(EvidenceAnnotation).filter(
            EvidenceAnnotation.evidence_item_id == item_id
        ).order_by(EvidenceAnnotation.created_at).all()

    # Collection Management
    def create_collection(self, project_id: int, collection_data: EvidenceCollectionCreate) -> EvidenceCollection:
        """Create a new evidence collection."""
        db_collection = EvidenceCollection(
            project_id=project_id,
            **collection_data.dict()
        )
        
        self.db.add(db_collection)
        self.db.commit()
        self.db.refresh(db_collection)
        
        return db_collection

    def get_collections(self, project_id: int) -> List[EvidenceCollection]:
        """Get evidence collections for a project."""
        return self.db.query(EvidenceCollection).filter(
            EvidenceCollection.project_id == project_id
        ).order_by(EvidenceCollection.name).all()

    def add_item_to_collection(self, collection_id: int, item_id: int, project_id: int, notes: Optional[str] = None) -> bool:
        """Add an evidence item to a collection."""
        # Verify collection and item belong to project
        collection = self.db.query(EvidenceCollection).filter(
            EvidenceCollection.id == collection_id,
            EvidenceCollection.project_id == project_id
        ).first()
        
        item = self.db.query(EvidenceItem).filter(
            EvidenceItem.id == item_id,
            EvidenceItem.project_id == project_id
        ).first()
        
        if not collection or not item:
            return False
        
        # Check if already in collection
        existing = self.db.query(EvidenceCollectionItem).filter(
            EvidenceCollectionItem.collection_id == collection_id,
            EvidenceCollectionItem.evidence_item_id == item_id
        ).first()
        
        if existing:
            return False
        
        # Add to collection
        collection_item = EvidenceCollectionItem(
            collection_id=collection_id,
            evidence_item_id=item_id,
            notes=notes
        )
        
        self.db.add(collection_item)
        self.db.commit()
        
        return True

    # Template Management
    def create_template(self, project_id: Optional[int], template_data: EvidenceTemplateCreate) -> EvidenceTemplate:
        """Create a new evidence template."""
        db_template = EvidenceTemplate(
            project_id=project_id,
            is_global=(project_id is None),
            **template_data.dict()
        )
        
        self.db.add(db_template)
        self.db.commit()
        self.db.refresh(db_template)
        
        return db_template

    def get_templates(self, project_id: int, include_global: bool = True) -> List[EvidenceTemplate]:
        """Get evidence templates for a project."""
        query = self.db.query(EvidenceTemplate).filter(
            EvidenceTemplate.is_active == True
        )
        
        if include_global:
            query = query.filter(
                (EvidenceTemplate.project_id == project_id) |
                (EvidenceTemplate.is_global == True)
            )
        else:
            query = query.filter(EvidenceTemplate.project_id == project_id)
        
        return query.order_by(EvidenceTemplate.name).all()

    # Approval Workflow
    async def review_evidence_item(self, item_id: int, project_id: int, user_id: int, review_data: EvidenceReviewRequest) -> EvidenceItem:
        """Review and approve/reject an evidence item."""
        db_item = self.db.query(EvidenceItem).filter(
            EvidenceItem.id == item_id,
            EvidenceItem.project_id == project_id
        ).first()
        
        if not db_item:
            raise ValueError(f"Evidence item {item_id} not found")
        
        # Update review status
        db_item.status = review_data.status
        db_item.reviewed_by = user_id
        db_item.reviewed_at = datetime.utcnow()
        db_item.review_notes = review_data.review_notes
        
        self.db.commit()
        self.db.refresh(db_item)
        
        # Emit SSE event
        await self.sse_manager.emit_event(
            f"project_{project_id}",
            "EVIDENCE_REVIEWED",
            {
                "evidence_item_id": item_id,
                "status": review_data.status.value,
                "reviewed_by": user_id
            },
            privacy_level="internal"
        )
        
        return db_item

    # Bulk Operations
    async def bulk_action(self, project_id: int, action_data: EvidenceBulkAction) -> Dict[str, Any]:
        """Perform bulk actions on evidence items."""
        success_count = 0
        failed_count = 0
        errors = []
        
        for item_id in action_data.evidence_item_ids:
            try:
                item = self.db.query(EvidenceItem).filter(
                    EvidenceItem.id == item_id,
                    EvidenceItem.project_id == project_id
                ).first()
                
                if not item:
                    errors.append(f"Item {item_id} not found")
                    failed_count += 1
                    continue
                
                if action_data.action == "move":
                    folder_path = action_data.parameters.get("folder_path")
                    item.folder_path = folder_path
                
                elif action_data.action == "tag":
                    tags = action_data.parameters.get("tags", [])
                    existing_tags = item.tags or []
                    item.tags = list(set(existing_tags + tags))
                
                elif action_data.action == "approve":
                    item.status = EvidenceStatus.approved
                    item.reviewed_at = datetime.utcnow()
                
                elif action_data.action == "delete":
                    self.db.delete(item)
                
                success_count += 1
                
            except Exception as e:
                errors.append(f"Item {item_id}: {str(e)}")
                failed_count += 1
        
        self.db.commit()
        
        # Emit bulk action event
        await self.sse_manager.emit_event(
            f"project_{project_id}",
            "EVIDENCE_BULK_ACTION",
            {
                "action": action_data.action,
                "success_count": success_count,
                "failed_count": failed_count
            },
            privacy_level="internal"
        )
        
        return {
            "success_count": success_count,
            "failed_count": failed_count,
            "errors": errors
        }

    # Analytics and Insights
    def get_evidence_analytics(self, project_id: int) -> Dict[str, Any]:
        """Get analytics for evidence items in a project."""
        items = self.db.query(EvidenceItem).filter(EvidenceItem.project_id == project_id).all()
        
        total_items = len(items)
        
        # Count by type
        items_by_type = {}
        for item in items:
            type_name = item.type.value
            items_by_type[type_name] = items_by_type.get(type_name, 0) + 1
        
        # Count by status
        items_by_status = {}
        for item in items:
            status_name = item.status.value
            items_by_status[status_name] = items_by_status.get(status_name, 0) + 1
        
        # Count by source
        items_by_source = {}
        for item in items:
            source_name = item.source.value
            items_by_source[source_name] = items_by_source.get(source_name, 0) + 1
        
        # Storage usage
        total_size = sum(item.file_size or 0 for item in items)
        storage_usage = {
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "average_size_bytes": round(total_size / total_items, 2) if total_items > 0 else 0
        }
        
        # Recent activity (last 30 days)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_items = [item for item in items if item.created_at >= thirty_days_ago]
        recent_activity = [
            {
                "date": item.created_at.date().isoformat(),
                "name": item.name,
                "type": item.type.value,
                "action": "created"
            }
            for item in recent_items[-10:]  # Last 10 items
        ]
        
        # Top tags
        all_tags = []
        for item in items:
            if item.tags:
                all_tags.extend(item.tags)
        
        tag_counts = {}
        for tag in all_tags:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1
        
        top_tags = [
            {"tag": tag, "count": count}
            for tag, count in sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:10]
        ]
        
        return {
            "total_items": total_items,
            "items_by_type": items_by_type,
            "items_by_status": items_by_status,
            "items_by_source": items_by_source,
            "storage_usage": storage_usage,
            "recent_activity": recent_activity,
            "top_tags": top_tags
        }

    # Integration with Reports
    def get_items_for_report(self, project_id: int, evidence_item_ids: List[int]) -> List[EvidenceItem]:
        """Get evidence items for inclusion in a report."""
        items = self.db.query(EvidenceItem).filter(
            EvidenceItem.id.in_(evidence_item_ids),
            EvidenceItem.project_id == project_id,
            EvidenceItem.status == EvidenceStatus.approved
        ).all()
        
        # Update usage tracking
        for item in items:
            item.usage_count += 1
            item.last_used_at = datetime.utcnow()
        
        self.db.commit()
        return items

    # Search Facets
    def get_search_facets(self, project_id: int) -> Dict[str, Any]:
        """Get facets for evidence search filtering."""
        items = self.db.query(EvidenceItem).filter(EvidenceItem.project_id == project_id).all()
        
        # Available types
        types = list(set(item.type.value for item in items))
        
        # Available sources
        sources = list(set(item.source.value for item in items))
        
        # Available statuses
        statuses = list(set(item.status.value for item in items))
        
        # Available folders
        folders = list(set(item.folder_path for item in items if item.folder_path))
        
        # Available tags
        all_tags = []
        for item in items:
            if item.tags:
                all_tags.extend(item.tags)
        tags = list(set(all_tags))
        
        return {
            "types": sorted(types),
            "sources": sorted(sources),
            "statuses": sorted(statuses),
            "folders": sorted(folders),
            "tags": sorted(tags)
        }




