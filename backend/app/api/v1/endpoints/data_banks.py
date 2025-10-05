"""
Data Banks API Endpoints

Comprehensive API for multi-tier storage management, cost optimization,
and data lifecycle management.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.orm import Session
import asyncio

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.project import Project
from app.models.data_banks import DataBank, DataArtifact, DataManifest, StorageQuota, TierMigrationJob
from app.schemas.data_banks import (
    DataBankCreate, DataBankUpdate, DataBank as DataBankSchema,
    DataArtifactCreate, DataArtifact as DataArtifactSchema,
    DataManifestCreate, DataManifest as DataManifestSchema,
    StorageQuotaCreate, StorageQuota as StorageQuotaSchema,
    TierMigrationJobCreate, TierMigrationJob as TierMigrationJobSchema,
    StorageStats, CostOptimizationRecommendation, BulkUploadRequest, BulkUploadResponse,
    StorageAnalyticsRequest, StorageAnalyticsResponse
)
from app.services.data_banks_service import DataBanksService
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


def get_project_or_404(db: Session, project_id: int, user: User) -> Project:
    """Get project and verify user access."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    if project.user_id != user.id:
        raise HTTPException(status_code=403, detail="Access denied to project")
    
    return project


# Data Bank Management Endpoints

@router.post("/projects/{project_id}/data-banks", response_model=DataBankSchema)
def create_data_bank(
    project_id: int,
    bank_create: DataBankCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new data bank."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    service = DataBanksService(db)
    
    try:
        bank = service.create_data_bank(
            name=bank_create.name,
            bank_type=bank_create.bank_type,
            project_id=project_id,
            user_id=current_user.id,
            storage_tier=bank_create.storage_tier,
            ttl_days=bank_create.ttl_days,
            max_size_bytes=bank_create.max_size_bytes,
            description=bank_create.description,
            access_pattern=bank_create.access_pattern,
            license_type=bank_create.license_type,
            compliance_tags=bank_create.compliance_tags,
            data_classification=bank_create.data_classification,
            storage_config=bank_create.storage_config,
            access_rules=bank_create.access_rules,
            retention_policy=bank_create.retention_policy
        )
        
        logger.info(f"Created data bank {bank.bank_id} for project {project_id}")
        return bank
        
    except Exception as e:
        logger.error(f"Failed to create data bank: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create data bank: {str(e)}")


@router.get("/projects/{project_id}/data-banks", response_model=List[DataBankSchema])
def list_data_banks(
    project_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    bank_type: Optional[str] = Query(None),
    storage_tier: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List data banks for a project."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    # Build query
    query = db.query(DataBank).filter(DataBank.project_id == project_id)
    
    # Apply filters
    if bank_type:
        query = query.filter(DataBank.bank_type == bank_type)
    if storage_tier:
        query = query.filter(DataBank.storage_tier == storage_tier)
    if is_active is not None:
        query = query.filter(DataBank.is_active == is_active)
    
    # Apply pagination and ordering
    banks = query.order_by(DataBank.created_at.desc()).offset(skip).limit(limit).all()
    
    return banks


@router.get("/projects/{project_id}/data-banks/{bank_id}", response_model=DataBankSchema)
def get_data_bank(
    project_id: int,
    bank_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific data bank."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    bank = db.query(DataBank).filter(
        DataBank.bank_id == bank_id,
        DataBank.project_id == project_id
    ).first()
    
    if not bank:
        raise HTTPException(status_code=404, detail="Data bank not found")
    
    return bank


@router.put("/projects/{project_id}/data-banks/{bank_id}", response_model=DataBankSchema)
def update_data_bank(
    project_id: int,
    bank_id: str,
    bank_update: DataBankUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a data bank."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    bank = db.query(DataBank).filter(
        DataBank.bank_id == bank_id,
        DataBank.project_id == project_id
    ).first()
    
    if not bank:
        raise HTTPException(status_code=404, detail="Data bank not found")
    
    # Update fields
    for field, value in bank_update.dict(exclude_unset=True).items():
        setattr(bank, field, value)
    
    db.commit()
    db.refresh(bank)
    
    logger.info(f"Updated data bank {bank_id} for project {project_id}")
    return bank


@router.delete("/projects/{project_id}/data-banks/{bank_id}")
def delete_data_bank(
    project_id: int,
    bank_id: str,
    force: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a data bank."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    bank = db.query(DataBank).filter(
        DataBank.bank_id == bank_id,
        DataBank.project_id == project_id
    ).first()
    
    if not bank:
        raise HTTPException(status_code=404, detail="Data bank not found")
    
    # Check if bank has artifacts
    if bank.artifacts and not force:
        raise HTTPException(
            status_code=400, 
            detail="Data bank contains artifacts. Use force=true to delete anyway."
        )
    
    # Soft delete by marking inactive
    bank.is_active = False
    db.commit()
    
    logger.info(f"Deleted data bank {bank_id} for project {project_id}")
    return {"message": "Data bank deleted successfully"}


# Artifact Management Endpoints

@router.post("/projects/{project_id}/data-banks/{bank_id}/artifacts", response_model=DataArtifactSchema)
async def upload_artifact(
    project_id: int,
    bank_id: str,
    file: UploadFile = File(...),
    artifact_type: str = Query(...),
    description: Optional[str] = Query(None),
    source_url: Optional[str] = Query(None),
    scan_id: Optional[str] = Query(None),
    metadata: Optional[str] = Query(None),  # JSON string
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Upload an artifact to a data bank."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    bank = db.query(DataBank).filter(
        DataBank.bank_id == bank_id,
        DataBank.project_id == project_id
    ).first()
    
    if not bank:
        raise HTTPException(status_code=404, detail="Data bank not found")
    
    if bank.is_readonly:
        raise HTTPException(status_code=400, detail="Data bank is read-only")
    
    # Read file data
    file_data = await file.read()
    
    # Parse metadata if provided
    parsed_metadata = {}
    if metadata:
        try:
            import json
            parsed_metadata = json.loads(metadata)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid metadata JSON")
    
    service = DataBanksService(db)
    
    try:
        artifact = service.store_artifact(
            data_bank_id=bank.id,
            name=file.filename,
            data=file_data,
            artifact_type=artifact_type,
            metadata=parsed_metadata,
            source_url=source_url,
            scan_id=scan_id
        )
        
        logger.info(f"Uploaded artifact {artifact.artifact_id} to bank {bank_id}")
        return artifact
        
    except Exception as e:
        logger.error(f"Failed to upload artifact: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to upload artifact: {str(e)}")


@router.get("/projects/{project_id}/data-banks/{bank_id}/artifacts", response_model=List[DataArtifactSchema])
def list_artifacts(
    project_id: int,
    bank_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    artifact_type: Optional[str] = Query(None),
    scan_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List artifacts in a data bank."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    bank = db.query(DataBank).filter(
        DataBank.bank_id == bank_id,
        DataBank.project_id == project_id
    ).first()
    
    if not bank:
        raise HTTPException(status_code=404, detail="Data bank not found")
    
    # Build query
    query = db.query(DataArtifact).filter(DataArtifact.data_bank_id == bank.id)
    
    # Apply filters
    if artifact_type:
        query = query.filter(DataArtifact.artifact_type == artifact_type)
    if scan_id:
        query = query.filter(DataArtifact.scan_id == scan_id)
    
    # Apply pagination and ordering
    artifacts = query.order_by(DataArtifact.created_at.desc()).offset(skip).limit(limit).all()
    
    return artifacts


@router.get("/projects/{project_id}/data-banks/{bank_id}/artifacts/{artifact_id}")
async def download_artifact(
    project_id: int,
    bank_id: str,
    artifact_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Download an artifact."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    bank = db.query(DataBank).filter(
        DataBank.bank_id == bank_id,
        DataBank.project_id == project_id
    ).first()
    
    if not bank:
        raise HTTPException(status_code=404, detail="Data bank not found")
    
    artifact = db.query(DataArtifact).filter(
        DataArtifact.artifact_id == artifact_id,
        DataArtifact.data_bank_id == bank.id
    ).first()
    
    if not artifact:
        raise HTTPException(status_code=404, detail="Artifact not found")
    
    service = DataBanksService(db)
    
    try:
        artifact_obj, data = service.retrieve_artifact(artifact.id, current_user.id)
        
        from fastapi.responses import Response
        return Response(
            content=data,
            media_type=artifact.content_type or "application/octet-stream",
            headers={"Content-Disposition": f"attachment; filename={artifact.name}"}
        )
        
    except Exception as e:
        logger.error(f"Failed to download artifact: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to download artifact: {str(e)}")


# Manifest Management Endpoints

@router.post("/projects/{project_id}/data-banks/{bank_id}/manifests", response_model=DataManifestSchema)
def create_manifest(
    project_id: int,
    bank_id: str,
    manifest_create: DataManifestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a manifest for a collection of artifacts."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    bank = db.query(DataBank).filter(
        DataBank.bank_id == bank_id,
        DataBank.project_id == project_id
    ).first()
    
    if not bank:
        raise HTTPException(status_code=404, detail="Data bank not found")
    
    service = DataBanksService(db)
    
    try:
        manifest = service.create_manifest(
            data_bank_id=bank.id,
            name=manifest_create.name,
            artifact_ids=manifest_create.artifact_ids,
            manifest_type=manifest_create.manifest_type,
            scan_id=manifest_create.scan_id,
            project_id=project_id,
            user_id=current_user.id
        )
        
        logger.info(f"Created manifest {manifest.manifest_id} in bank {bank_id}")
        return manifest
        
    except Exception as e:
        logger.error(f"Failed to create manifest: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create manifest: {str(e)}")


@router.get("/projects/{project_id}/data-banks/{bank_id}/manifests", response_model=List[DataManifestSchema])
def list_manifests(
    project_id: int,
    bank_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    manifest_type: Optional[str] = Query(None),
    scan_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List manifests in a data bank."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    bank = db.query(DataBank).filter(
        DataBank.bank_id == bank_id,
        DataBank.project_id == project_id
    ).first()
    
    if not bank:
        raise HTTPException(status_code=404, detail="Data bank not found")
    
    # Build query
    query = db.query(DataManifest).filter(DataManifest.data_bank_id == bank.id)
    
    # Apply filters
    if manifest_type:
        query = query.filter(DataManifest.manifest_type == manifest_type)
    if scan_id:
        query = query.filter(DataManifest.scan_id == scan_id)
    
    # Apply pagination and ordering
    manifests = query.order_by(DataManifest.created_at.desc()).offset(skip).limit(limit).all()
    
    return manifests


@router.post("/projects/{project_id}/data-banks/{bank_id}/manifests/{manifest_id}/verify")
def verify_manifest(
    project_id: int,
    bank_id: str,
    manifest_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Verify manifest integrity."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    bank = db.query(DataBank).filter(
        DataBank.bank_id == bank_id,
        DataBank.project_id == project_id
    ).first()
    
    if not bank:
        raise HTTPException(status_code=404, detail="Data bank not found")
    
    manifest = db.query(DataManifest).filter(
        DataManifest.manifest_id == manifest_id,
        DataManifest.data_bank_id == bank.id
    ).first()
    
    if not manifest:
        raise HTTPException(status_code=404, detail="Manifest not found")
    
    service = DataBanksService(db)
    
    try:
        is_valid = service.verify_manifest(manifest.id)
        
        return {
            "manifest_id": manifest_id,
            "is_valid": is_valid,
            "verification_status": manifest.verification_status,
            "last_verified_at": manifest.last_verified_at
        }
        
    except Exception as e:
        logger.error(f"Failed to verify manifest: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to verify manifest: {str(e)}")


# Storage Management Endpoints

@router.get("/projects/{project_id}/storage/quota", response_model=StorageQuotaSchema)
def get_storage_quota(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get storage quota for a project."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    service = DataBanksService(db)
    quota = service.get_project_quota(project_id)
    
    if not quota:
        raise HTTPException(status_code=404, detail="Storage quota not found")
    
    return quota


@router.post("/projects/{project_id}/storage/quota/refresh")
def refresh_quota_usage(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Refresh storage quota usage calculations."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    service = DataBanksService(db)
    service.update_quota_usage(project_id=project_id)
    
    return {"message": "Quota usage refreshed successfully"}


@router.get("/projects/{project_id}/storage/stats", response_model=StorageStats)
def get_storage_stats(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get storage statistics for a project."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    # Calculate statistics
    banks = db.query(DataBank).filter(
        DataBank.project_id == project_id,
        DataBank.is_active == True
    ).all()
    
    total_artifacts = sum(len(bank.artifacts) for bank in banks)
    total_size = sum(bank.current_size_bytes for bank in banks)
    total_cost = sum(bank.estimated_monthly_cost for bank in banks)
    
    # Storage by tier
    storage_by_tier = {}
    cost_by_tier = {}
    for tier in ["hot", "warm", "cold", "archive"]:
        tier_banks = [b for b in banks if b.storage_tier == tier]
        storage_by_tier[tier] = sum(b.current_size_bytes for b in tier_banks)
        cost_by_tier[tier] = sum(b.estimated_monthly_cost for b in tier_banks)
    
    # Banks by type
    banks_by_type = {}
    for bank_type in ["global_raw", "project_specific", "scan_artifacts", "user_uploads", "system_cache"]:
        banks_by_type[bank_type] = len([b for b in banks if b.bank_type == bank_type])
    
    # Quota usage
    quota = db.query(StorageQuota).filter(StorageQuota.project_id == project_id).first()
    quota_usage_percentage = None
    if quota:
        quota_usage_percentage = (total_size / quota.max_storage_bytes) * 100
    
    return StorageStats(
        total_banks=len(banks),
        total_artifacts=total_artifacts,
        total_size_bytes=total_size,
        total_monthly_cost=total_cost,
        storage_by_tier=storage_by_tier,
        cost_by_tier=cost_by_tier,
        banks_by_type=banks_by_type,
        quota_usage_percentage=quota_usage_percentage
    )


# Cost Optimization Endpoints

@router.get("/projects/{project_id}/storage/optimize", response_model=List[CostOptimizationRecommendation])
def get_cost_optimization_recommendations(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get cost optimization recommendations."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    service = DataBanksService(db)
    recommendations = service.optimize_storage_costs(project_id=project_id)
    
    return [CostOptimizationRecommendation(**rec) for rec in recommendations]


@router.post("/projects/{project_id}/data-banks/{bank_id}/migrate", response_model=TierMigrationJobSchema)
async def migrate_data_bank_tier(
    project_id: int,
    bank_id: str,
    migration_request: TierMigrationJobCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Migrate a data bank to a different storage tier."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    bank = db.query(DataBank).filter(
        DataBank.bank_id == bank_id,
        DataBank.project_id == project_id
    ).first()
    
    if not bank:
        raise HTTPException(status_code=404, detail="Data bank not found")
    
    service = DataBanksService(db)
    
    try:
        job = await service.migrate_to_tier(
            data_bank_id=bank.id,
            target_tier=migration_request.target_tier,
            reason=migration_request.reason,
            user_id=current_user.id
        )
        
        logger.info(f"Started tier migration for bank {bank_id} to {migration_request.target_tier}")
        return job
        
    except Exception as e:
        logger.error(f"Failed to start tier migration: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to start tier migration: {str(e)}")


@router.get("/projects/{project_id}/storage/migrations", response_model=List[TierMigrationJobSchema])
def list_migration_jobs(
    project_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List tier migration jobs for a project."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    # Build query
    query = db.query(TierMigrationJob).join(DataBank).filter(
        DataBank.project_id == project_id
    )
    
    if status:
        query = query.filter(TierMigrationJob.status == status)
    
    # Apply pagination and ordering
    jobs = query.order_by(TierMigrationJob.created_at.desc()).offset(skip).limit(limit).all()
    
    return jobs


# Maintenance Endpoints

@router.post("/projects/{project_id}/storage/cleanup")
async def cleanup_expired_data(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Clean up expired data banks and artifacts."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    service = DataBanksService(db)
    
    try:
        cleaned_count = await service.cleanup_expired_banks()
        
        return {
            "message": f"Cleanup completed successfully",
            "cleaned_banks": cleaned_count
        }
        
    except Exception as e:
        logger.error(f"Failed to cleanup expired data: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to cleanup expired data: {str(e)}")




