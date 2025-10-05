"""
Content Repurpose CRUD Operations

CRUD operations for content repurposing following established patterns.
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from app.models.content_repurpose import ContentRepurposingJob, RepurposeOutput, RepurposeTemplate, RepurposeJobStatus
from app.schemas.content_repurpose import ContentRepurposingJobCreate, ContentRepurposingJobUpdate, RepurposeTemplateCreate


class ContentRepurposeCRUD:
    """CRUD operations for content repurposing."""
    
    def __init__(self, db: Session):
        self.db = db
    
    # Job operations
    def create_job(self, job_in: ContentRepurposingJobCreate, user_id: int, project_id: int) -> ContentRepurposingJob:
        """Create a new content repurposing job."""
        job_data = job_in.dict()
        job_data.update({
            "user_id": user_id,
            "project_id": project_id,
            "total_outputs": len(job_in.target_outputs),
            "status": RepurposeJobStatus.QUEUED.value
        })
        
        db_job = ContentRepurposingJob(**job_data)
        self.db.add(db_job)
        self.db.commit()
        self.db.refresh(db_job)
        return db_job
    
    def get_job(self, job_id: int) -> Optional[ContentRepurposingJob]:
        """Get a repurposing job by ID."""
        return self.db.query(ContentRepurposingJob).filter(ContentRepurposingJob.id == job_id).first()
    
    def get_job_with_outputs(self, job_id: int) -> Optional[ContentRepurposingJob]:
        """Get a repurposing job with its outputs."""
        return self.db.query(ContentRepurposingJob).filter(
            ContentRepurposingJob.id == job_id
        ).first()
    
    def list_jobs_for_project(self, project_id: int, user_id: int, limit: int = 50, offset: int = 0) -> List[ContentRepurposingJob]:
        """List repurposing jobs for a project."""
        return self.db.query(ContentRepurposingJob).filter(
            and_(
                ContentRepurposingJob.project_id == project_id,
                ContentRepurposingJob.user_id == user_id
            )
        ).order_by(ContentRepurposingJob.created_at.desc()).offset(offset).limit(limit).all()
    
    def list_jobs_for_user(self, user_id: int, limit: int = 50, offset: int = 0) -> List[ContentRepurposingJob]:
        """List all repurposing jobs for a user."""
        return self.db.query(ContentRepurposingJob).filter(
            ContentRepurposingJob.user_id == user_id
        ).order_by(ContentRepurposingJob.created_at.desc()).offset(offset).limit(limit).all()
    
    def update_job(self, job_id: int, job_update: ContentRepurposingJobUpdate) -> Optional[ContentRepurposingJob]:
        """Update a repurposing job."""
        db_job = self.get_job(job_id)
        if not db_job:
            return None
        
        update_data = job_update.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_job, field, value)
        
        self.db.commit()
        self.db.refresh(db_job)
        return db_job
    
    def update_job_status(self, job_id: int, status: RepurposeJobStatus, **kwargs) -> Optional[ContentRepurposingJob]:
        """Update job status and optional fields."""
        db_job = self.get_job(job_id)
        if not db_job:
            return None
        
        db_job.status = status.value
        
        # Update additional fields
        for field, value in kwargs.items():
            if hasattr(db_job, field):
                setattr(db_job, field, value)
        
        self.db.commit()
        self.db.refresh(db_job)
        return db_job
    
    def delete_job(self, job_id: int) -> bool:
        """Delete a repurposing job."""
        db_job = self.get_job(job_id)
        if not db_job:
            return False
        
        self.db.delete(db_job)
        self.db.commit()
        return True
    
    # Output operations
    def create_output(self, job_id: int, output_data: Dict[str, Any]) -> RepurposeOutput:
        """Create a repurpose output."""
        output_data["job_id"] = job_id
        db_output = RepurposeOutput(**output_data)
        self.db.add(db_output)
        self.db.commit()
        self.db.refresh(db_output)
        return db_output
    
    def get_output(self, output_id: int) -> Optional[RepurposeOutput]:
        """Get a repurpose output by ID."""
        return self.db.query(RepurposeOutput).filter(RepurposeOutput.id == output_id).first()
    
    def list_outputs_for_job(self, job_id: int) -> List[RepurposeOutput]:
        """List all outputs for a job."""
        return self.db.query(RepurposeOutput).filter(
            RepurposeOutput.job_id == job_id
        ).order_by(RepurposeOutput.generated_at.desc()).all()
    
    def update_output(self, output_id: int, update_data: Dict[str, Any]) -> Optional[RepurposeOutput]:
        """Update a repurpose output."""
        db_output = self.get_output(output_id)
        if not db_output:
            return None
        
        for field, value in update_data.items():
            if hasattr(db_output, field):
                setattr(db_output, field, value)
        
        self.db.commit()
        self.db.refresh(db_output)
        return db_output
    
    # Template operations
    def create_template(self, template_in: RepurposeTemplateCreate, user_id: int) -> RepurposeTemplate:
        """Create a repurpose template."""
        template_data = template_in.dict()
        template_data["user_id"] = user_id
        
        db_template = RepurposeTemplate(**template_data)
        self.db.add(db_template)
        self.db.commit()
        self.db.refresh(db_template)
        return db_template
    
    def get_template(self, template_id: int) -> Optional[RepurposeTemplate]:
        """Get a repurpose template by ID."""
        return self.db.query(RepurposeTemplate).filter(RepurposeTemplate.id == template_id).first()
    
    def list_templates_for_user(self, user_id: int, include_public: bool = True) -> List[RepurposeTemplate]:
        """List templates for a user."""
        query = self.db.query(RepurposeTemplate)
        
        if include_public:
            query = query.filter(
                or_(
                    RepurposeTemplate.user_id == user_id,
                    RepurposeTemplate.is_public == True
                )
            )
        else:
            query = query.filter(RepurposeTemplate.user_id == user_id)
        
        return query.order_by(RepurposeTemplate.created_at.desc()).all()
    
    def list_public_templates(self) -> List[RepurposeTemplate]:
        """List public templates."""
        return self.db.query(RepurposeTemplate).filter(
            RepurposeTemplate.is_public == True
        ).order_by(RepurposeTemplate.usage_count.desc()).all()
    
    def increment_template_usage(self, template_id: int) -> Optional[RepurposeTemplate]:
        """Increment template usage count."""
        db_template = self.get_template(template_id)
        if not db_template:
            return None
        
        db_template.usage_count += 1
        self.db.commit()
        self.db.refresh(db_template)
        return db_template
    
    def delete_template(self, template_id: int, user_id: int) -> bool:
        """Delete a template (only by owner)."""
        db_template = self.db.query(RepurposeTemplate).filter(
            and_(
                RepurposeTemplate.id == template_id,
                RepurposeTemplate.user_id == user_id
            )
        ).first()
        
        if not db_template:
            return False
        
        self.db.delete(db_template)
        self.db.commit()
        return True
