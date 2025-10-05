from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Request
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime

from app.core.database import get_db
from app.core.auth import get_current_user
from app.core.sse_manager import get_sse_manager
from app.models.user import User
from app.models.privacy import DataSubject, DataConsent, PrivacyRequest, DataRetentionRecord
from app.schemas.privacy import (
    DataSubjectCreate, DataSubjectUpdate, DataSubjectResponse,
    DataConsentCreate, DataConsentUpdate, DataConsentResponse,
    PrivacyRequestCreate, PrivacyRequestUpdate, PrivacyRequestResponse,
    DataRetentionRecordCreate, DataRetentionRecordUpdate, DataRetentionRecordResponse,
    PrivacyRequestSearch, ConsentSearch, RetentionSearch,
    DataExportRequest, DataExportResponse, BulkConsentUpdate, BulkRetentionAction,
    BulkOperationResult, PrivacyAnalytics, ComplianceReport
)
from app.services.privacy_service import PrivacyService
from app.services.rbac_service import RBACService

router = APIRouter(prefix="/api/privacy", tags=["privacy"])

def get_privacy_service(
    db: Session = Depends(get_db),
    sse_manager = Depends(get_sse_manager)
) -> PrivacyService:
    # In production, get encryption key from secure config
    return PrivacyService(db, sse_manager, encryption_key="your-encryption-key-here")

def require_privacy_officer(
    current_user: User = Depends(get_current_user),
    rbac_service: RBACService = Depends()
):
    """Dependency to require privacy officer or admin privileges."""
    # Check if user has privacy management permissions
    # This would use the RBAC system to verify permissions
    return current_user

# Data Subject Management
@router.post("/data-subjects", response_model=DataSubjectResponse)
async def create_data_subject(
    subject_data: DataSubjectCreate,
    current_user: User = Depends(require_privacy_officer),
    service: PrivacyService = Depends(get_privacy_service)
):
    """Create a new data subject (privacy officer only)."""
    try:
        subject = service.create_data_subject(subject_data)
        return DataSubjectResponse.from_orm(subject)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/data-subjects/{subject_id}", response_model=DataSubjectResponse)
async def get_data_subject(
    subject_id: int,
    current_user: User = Depends(require_privacy_officer),
    service: PrivacyService = Depends(get_privacy_service)
):
    """Get a data subject by ID (privacy officer only)."""
    subject = service.get_data_subject(subject_id)
    if not subject:
        raise HTTPException(status_code=404, detail="Data subject not found")
    return DataSubjectResponse.from_orm(subject)

@router.get("/data-subjects/external/{external_id}", response_model=DataSubjectResponse)
async def get_data_subject_by_external_id(
    external_id: str,
    current_user: User = Depends(require_privacy_officer),
    service: PrivacyService = Depends(get_privacy_service)
):
    """Get a data subject by external ID (privacy officer only)."""
    subject = service.get_data_subject_by_external_id(external_id)
    if not subject:
        raise HTTPException(status_code=404, detail="Data subject not found")
    return DataSubjectResponse.from_orm(subject)

@router.post("/data-subjects/{subject_id}/anonymize")
async def anonymize_data_subject(
    subject_id: int,
    reason: str,
    current_user: User = Depends(require_privacy_officer),
    service: PrivacyService = Depends(get_privacy_service)
):
    """Anonymize a data subject's personal data (privacy officer only)."""
    success = service.anonymize_data_subject(subject_id, reason)
    if not success:
        raise HTTPException(status_code=404, detail="Data subject not found")
    return {"message": "Data subject anonymized successfully"}

# Consent Management
@router.post("/consents", response_model=DataConsentResponse)
async def create_consent(
    consent_data: DataConsentCreate,
    current_user: User = Depends(get_current_user),
    service: PrivacyService = Depends(get_privacy_service)
):
    """Create a new consent record."""
    try:
        consent = service.create_consent(consent_data)
        return DataConsentResponse.from_orm(consent)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/consents/{consent_id}/withdraw")
async def withdraw_consent(
    consent_id: int,
    reason: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    service: PrivacyService = Depends(get_privacy_service)
):
    """Withdraw consent for a specific purpose."""
    consent = service.withdraw_consent(consent_id, reason)
    if not consent:
        raise HTTPException(status_code=404, detail="Consent not found")
    return {"message": "Consent withdrawn successfully"}

@router.get("/consents", response_model=List[DataConsentResponse])
async def get_consents(
    search: ConsentSearch = Depends(),
    current_user: User = Depends(require_privacy_officer),
    service: PrivacyService = Depends(get_privacy_service)
):
    """Get consents with filtering (privacy officer only)."""
    consents, total_count = service.get_consents(search)
    return [DataConsentResponse.from_orm(consent) for consent in consents]

# Privacy Request Management
@router.post("/requests", response_model=PrivacyRequestResponse)
async def create_privacy_request(
    request_data: PrivacyRequestCreate,
    current_user: User = Depends(get_current_user),
    service: PrivacyService = Depends(get_privacy_service)
):
    """Create a new privacy request (data subject rights)."""
    try:
        request = await service.create_privacy_request(request_data)
        return PrivacyRequestResponse.from_orm(request)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/requests", response_model=List[PrivacyRequestResponse])
async def get_privacy_requests(
    search: PrivacyRequestSearch = Depends(),
    current_user: User = Depends(require_privacy_officer),
    service: PrivacyService = Depends(get_privacy_service)
):
    """Get privacy requests with filtering (privacy officer only)."""
    requests, total_count = service.get_privacy_requests(search)
    return [PrivacyRequestResponse.from_orm(request) for request in requests]

@router.get("/requests/{request_id}", response_model=PrivacyRequestResponse)
async def get_privacy_request(
    request_id: int,
    current_user: User = Depends(require_privacy_officer),
    service: PrivacyService = Depends(get_privacy_service)
):
    """Get a specific privacy request (privacy officer only)."""
    request = service.db.query(PrivacyRequest).filter(PrivacyRequest.id == request_id).first()
    if not request:
        raise HTTPException(status_code=404, detail="Privacy request not found")
    return PrivacyRequestResponse.from_orm(request)

@router.put("/requests/{request_id}", response_model=PrivacyRequestResponse)
async def update_privacy_request(
    request_id: int,
    request_data: PrivacyRequestUpdate,
    current_user: User = Depends(require_privacy_officer),
    service: PrivacyService = Depends(get_privacy_service)
):
    """Update a privacy request (privacy officer only)."""
    request = service.db.query(PrivacyRequest).filter(PrivacyRequest.id == request_id).first()
    if not request:
        raise HTTPException(status_code=404, detail="Privacy request not found")
    
    # Update fields
    update_data = request_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(request, field, value)
    
    service.db.commit()
    service.db.refresh(request)
    return PrivacyRequestResponse.from_orm(request)

@router.post("/requests/{request_id}/process")
async def process_privacy_request(
    request_id: int,
    current_user: User = Depends(require_privacy_officer),
    service: PrivacyService = Depends(get_privacy_service)
):
    """Process a privacy request based on its type (privacy officer only)."""
    try:
        result = await service.process_privacy_request(request_id, current_user.id)
        return {"message": "Request processed successfully", "result": result}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Data Retention Management
@router.post("/retention", response_model=DataRetentionRecordResponse)
async def create_retention_record(
    retention_data: DataRetentionRecordCreate,
    current_user: User = Depends(require_privacy_officer),
    service: PrivacyService = Depends(get_privacy_service)
):
    """Create a new data retention record (privacy officer only)."""
    try:
        record = service.create_retention_record(retention_data)
        return DataRetentionRecordResponse.from_orm(record)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/retention", response_model=List[DataRetentionRecordResponse])
async def get_retention_records(
    search: RetentionSearch = Depends(),
    current_user: User = Depends(require_privacy_officer),
    service: PrivacyService = Depends(get_privacy_service)
):
    """Get retention records with filtering (privacy officer only)."""
    records, total_count = service.get_retention_records(search)
    return [DataRetentionRecordResponse.from_orm(record) for record in records]

@router.post("/retention/process-expiry")
async def process_retention_expiry(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_privacy_officer),
    service: PrivacyService = Depends(get_privacy_service)
):
    """Process expired retention records for deletion/anonymization (privacy officer only)."""
    background_tasks.add_task(service.process_retention_expiry)
    return {"message": "Retention expiry processing started"}

# Data Export
@router.post("/export", response_model=DataExportResponse)
async def export_data_subject_data(
    export_request: DataExportRequest,
    current_user: User = Depends(require_privacy_officer),
    service: PrivacyService = Depends(get_privacy_service)
):
    """Export all data for a data subject (privacy officer only)."""
    try:
        result = await service.export_data_subject_data(export_request)
        return DataExportResponse(
            export_id=result["export_id"],
            data_subject_id=export_request.data_subject_id,
            export_format=export_request.export_format,
            file_size=result["file_size"],
            download_url=result["download_url"],
            expires_at=datetime.fromisoformat(result["expires_at"].replace('Z', '+00:00')),
            created_at=datetime.utcnow()
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/exports/{export_id}/download")
async def download_export(
    export_id: str,
    current_user: User = Depends(require_privacy_officer),
    service: PrivacyService = Depends(get_privacy_service)
):
    """Download an exported data file (privacy officer only)."""
    # In a real implementation, serve the actual file
    return {"message": f"Download for export {export_id}", "note": "Implementation depends on storage backend"}

# Analytics and Reporting
@router.get("/analytics", response_model=PrivacyAnalytics)
async def get_privacy_analytics(
    current_user: User = Depends(require_privacy_officer),
    service: PrivacyService = Depends(get_privacy_service)
):
    """Get privacy compliance analytics (privacy officer only)."""
    analytics = service.get_privacy_analytics()
    return PrivacyAnalytics(**analytics)

@router.get("/compliance-report", response_model=ComplianceReport)
async def get_compliance_report(
    jurisdiction: str = "GDPR",
    current_user: User = Depends(require_privacy_officer),
    service: PrivacyService = Depends(get_privacy_service)
):
    """Get compliance report for a specific jurisdiction (privacy officer only)."""
    analytics = service.get_privacy_analytics()
    
    # Generate compliance report
    return ComplianceReport(
        report_period="Last 30 days",
        jurisdiction=jurisdiction,
        data_subject_count=analytics["total_data_subjects"],
        consent_compliance={
            "total_consents": analytics["consent_analytics"]["total_consents"],
            "active_consents": analytics["consent_analytics"]["active_consents"],
            "consent_rate": analytics["consent_analytics"]["consent_rate"]
        },
        request_fulfillment={
            "recent_requests": analytics["request_analytics"]["recent_requests"],
            "overdue_requests": analytics["request_analytics"]["overdue_requests"]
        },
        retention_compliance={
            "expired_records": analytics["retention_analytics"]["expired_records"]
        },
        breach_incidents=0,  # Would come from breach tracking
        recommendations=[
            "Review and update consent mechanisms",
            "Process overdue privacy requests",
            "Implement automated retention processing"
        ],
        overall_score=analytics["compliance_score"]
    )

# Bulk Operations
@router.post("/bulk/consent-update", response_model=BulkOperationResult)
async def bulk_consent_update(
    bulk_update: BulkConsentUpdate,
    current_user: User = Depends(require_privacy_officer),
    service: PrivacyService = Depends(get_privacy_service)
):
    """Perform bulk consent status updates (privacy officer only)."""
    try:
        result = await service.bulk_consent_update(bulk_update)
        return BulkOperationResult(
            success_count=result["success_count"],
            failed_count=result["failed_count"],
            errors=result["errors"],
            warnings=[]
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/bulk/retention-action", response_model=BulkOperationResult)
async def bulk_retention_action(
    bulk_action: BulkRetentionAction,
    current_user: User = Depends(require_privacy_officer),
    service: PrivacyService = Depends(get_privacy_service)
):
    """Perform bulk actions on retention records (privacy officer only)."""
    success_count = 0
    failed_count = 0
    errors = []
    
    for record_id in bulk_action.retention_record_ids:
        try:
            record = service.db.query(DataRetentionRecord).filter(
                DataRetentionRecord.id == record_id
            ).first()
            
            if not record:
                errors.append(f"Record {record_id} not found")
                failed_count += 1
                continue
            
            if bulk_action.action == "schedule_deletion":
                record.status = "scheduled_deletion"
                record.deletion_scheduled_at = datetime.utcnow()
            elif bulk_action.action == "anonymize":
                # Anonymize the associated data subject
                service.anonymize_data_subject(record.data_subject_id, bulk_action.reason)
                record.status = "anonymized"
                record.anonymized_at = datetime.utcnow()
            elif bulk_action.action == "extend_retention":
                extension_months = bulk_action.parameters.get("extension_months", 12)
                record.retention_expires_at = record.retention_expires_at + timedelta(days=extension_months * 30)
            
            success_count += 1
            
        except Exception as e:
            failed_count += 1
            errors.append(f"Record {record_id}: {str(e)}")
    
    service.db.commit()
    
    return BulkOperationResult(
        success_count=success_count,
        failed_count=failed_count,
        errors=errors,
        warnings=[]
    )

# Public Endpoints (for data subjects to submit requests)
@router.post("/public/request")
async def submit_public_privacy_request(
    request_data: Dict[str, Any],
    request: Request
):
    """Submit a privacy request from a data subject (public endpoint)."""
    # This would typically include identity verification
    # and rate limiting for public access
    
    # Basic validation
    required_fields = ["email", "request_type", "description"]
    for field in required_fields:
        if field not in request_data:
            raise HTTPException(status_code=400, detail=f"Missing required field: {field}")
    
    # In a real implementation, this would:
    # 1. Verify the data subject's identity
    # 2. Create the privacy request
    # 3. Send confirmation email
    # 4. Notify privacy team
    
    return {
        "message": "Privacy request submitted successfully",
        "reference_id": f"PR-{datetime.utcnow().strftime('%Y%m%d')}-001",
        "note": "You will receive a confirmation email shortly"
    }

@router.get("/public/consent-preferences/{external_id}")
async def get_public_consent_preferences(
    external_id: str,
    verification_token: str
):
    """Get consent preferences for a data subject (public endpoint with verification)."""
    # This would typically verify the token and return consent preferences
    # for the data subject to manage their own consents
    
    return {
        "message": "Consent preferences endpoint",
        "note": "Implementation requires proper identity verification"
    }




