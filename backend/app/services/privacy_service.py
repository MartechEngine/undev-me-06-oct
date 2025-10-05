from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime, timedelta
import logging
import hashlib
import json
from cryptography.fernet import Fernet

from app.models.privacy import (
    DataSubject, DataConsent, PrivacyRequest, DataRetentionRecord, 
    DataProcessingActivity, DataBreach, PrivacyImpactAssessment,
    ConsentStatus, RequestStatus, RequestType, RetentionStatus
)
from app.schemas.privacy import (
    DataSubjectCreate, DataConsentCreate, PrivacyRequestCreate, 
    DataRetentionRecordCreate, PrivacyRequestSearch, ConsentSearch,
    RetentionSearch, DataExportRequest, BulkConsentUpdate, BulkRetentionAction
)
from app.core.sse_manager import SSEManager

logger = logging.getLogger(__name__)

class PrivacyService:
    """
    Privacy and Data Protection Service for GDPR/CCPA compliance.
    Handles data subject rights, consent management, retention policies, and privacy requests.
    """
    
    def __init__(self, db: Session, sse_manager: SSEManager, encryption_key: Optional[str] = None):
        self.db = db
        self.sse_manager = sse_manager
        # In production, use proper key management
        self.cipher = Fernet(encryption_key.encode() if encryption_key else Fernet.generate_key())

    # Data Subject Management
    def create_data_subject(self, subject_data: DataSubjectCreate) -> DataSubject:
        """Create a new data subject with encrypted personal data."""
        # Encrypt sensitive fields
        encrypted_data = {
            'first_name_encrypted': self._encrypt_data(subject_data.first_name_encrypted),
            'last_name_encrypted': self._encrypt_data(subject_data.last_name_encrypted),
            'email_encrypted': self._encrypt_data(subject_data.email_encrypted),
            'phone_encrypted': self._encrypt_data(subject_data.phone_encrypted) if subject_data.phone_encrypted else None
        }
        
        db_subject = DataSubject(
            external_id=subject_data.external_id,
            email_hash=subject_data.email_hash,
            data_categories=[cat.value for cat in subject_data.data_categories],
            processing_purposes=[purpose.value for purpose in subject_data.processing_purposes],
            country_code=subject_data.country_code,
            jurisdiction=subject_data.jurisdiction,
            **encrypted_data
        )
        
        self.db.add(db_subject)
        self.db.commit()
        self.db.refresh(db_subject)
        
        logger.info(f"Created data subject {db_subject.id} for jurisdiction {db_subject.jurisdiction}")
        return db_subject

    def get_data_subject(self, subject_id: int) -> Optional[DataSubject]:
        """Get a data subject by ID."""
        return self.db.query(DataSubject).filter(
            DataSubject.id == subject_id,
            DataSubject.is_active == True
        ).first()

    def get_data_subject_by_external_id(self, external_id: str) -> Optional[DataSubject]:
        """Get a data subject by external ID."""
        return self.db.query(DataSubject).filter(
            DataSubject.external_id == external_id,
            DataSubject.is_active == True
        ).first()

    def anonymize_data_subject(self, subject_id: int, reason: str) -> bool:
        """Anonymize a data subject's personal data."""
        subject = self.get_data_subject(subject_id)
        if not subject:
            return False
        
        # Replace encrypted data with anonymized placeholders
        subject.first_name_encrypted = self._encrypt_data("ANONYMIZED")
        subject.last_name_encrypted = self._encrypt_data("ANONYMIZED")
        subject.email_encrypted = self._encrypt_data("anonymized@example.com")
        subject.phone_encrypted = None
        subject.is_anonymized = True
        
        self.db.commit()
        
        logger.info(f"Anonymized data subject {subject_id}: {reason}")
        return True

    # Consent Management
    def create_consent(self, consent_data: DataConsentCreate) -> DataConsent:
        """Create a new consent record."""
        db_consent = DataConsent(
            data_categories=[cat.value for cat in consent_data.data_categories],
            granted_at=datetime.utcnow() if consent_data.status == ConsentStatus.granted else None,
            **consent_data.dict(exclude={'data_categories'})
        )
        
        self.db.add(db_consent)
        self.db.commit()
        self.db.refresh(db_consent)
        
        logger.info(f"Created consent {db_consent.id} for subject {consent_data.data_subject_id}")
        return db_consent

    def withdraw_consent(self, consent_id: int, reason: Optional[str] = None) -> Optional[DataConsent]:
        """Withdraw consent for a specific purpose."""
        consent = self.db.query(DataConsent).filter(DataConsent.id == consent_id).first()
        if not consent:
            return None
        
        consent.status = ConsentStatus.withdrawn
        consent.withdrawn_at = datetime.utcnow()
        
        self.db.commit()
        
        logger.info(f"Withdrew consent {consent_id}: {reason}")
        return consent

    def get_consents(self, search: ConsentSearch) -> Tuple[List[DataConsent], int]:
        """Get consents with filtering."""
        query = self.db.query(DataConsent)
        
        if search.data_subject_id:
            query = query.filter(DataConsent.data_subject_id == search.data_subject_id)
        if search.purpose:
            query = query.filter(DataConsent.purpose == search.purpose)
        if search.status:
            query = query.filter(DataConsent.status == search.status)
        if search.expires_soon:
            thirty_days = datetime.utcnow() + timedelta(days=30)
            query = query.filter(
                DataConsent.expires_at.isnot(None),
                DataConsent.expires_at <= thirty_days
            )
        
        total_count = query.count()
        consents = query.order_by(DataConsent.created_at.desc()).offset(search.offset).limit(search.limit).all()
        
        return consents, total_count

    # Privacy Request Management
    async def create_privacy_request(self, request_data: PrivacyRequestCreate) -> PrivacyRequest:
        """Create a new privacy request (data subject rights)."""
        # Calculate legal deadline based on jurisdiction and request type
        legal_deadline = self._calculate_legal_deadline(request_data.request_type)
        internal_deadline = legal_deadline - timedelta(days=2)  # Internal buffer
        
        db_request = PrivacyRequest(
            legal_deadline=legal_deadline,
            internal_deadline=internal_deadline,
            **request_data.dict()
        )
        
        self.db.add(db_request)
        self.db.commit()
        self.db.refresh(db_request)
        
        # Emit SSE event for real-time notifications
        await self.sse_manager.emit_event(
            "privacy_team",
            "PRIVACY_REQUEST_CREATED",
            {
                "request_id": db_request.id,
                "request_type": request_data.request_type.value,
                "data_subject_id": request_data.data_subject_id,
                "legal_deadline": legal_deadline.isoformat()
            },
            privacy_level="internal"
        )
        
        logger.info(f"Created privacy request {db_request.id} of type {request_data.request_type}")
        return db_request

    async def process_privacy_request(self, request_id: int, user_id: int) -> Dict[str, Any]:
        """Process a privacy request based on its type."""
        request = self.db.query(PrivacyRequest).filter(PrivacyRequest.id == request_id).first()
        if not request:
            raise ValueError("Privacy request not found")
        
        request.status = RequestStatus.in_progress
        request.assigned_to = user_id
        request.acknowledged_at = datetime.utcnow()
        
        try:
            if request.request_type == RequestType.access:
                result = await self._process_access_request(request)
            elif request.request_type == RequestType.erasure:
                result = await self._process_erasure_request(request)
            elif request.request_type == RequestType.portability:
                result = await self._process_portability_request(request)
            elif request.request_type == RequestType.rectification:
                result = await self._process_rectification_request(request)
            elif request.request_type == RequestType.restriction:
                result = await self._process_restriction_request(request)
            else:
                result = {"message": "Request type not yet implemented"}
            
            request.status = RequestStatus.completed
            request.completed_at = datetime.utcnow()
            request.response_data = result
            
            self.db.commit()
            
            # Emit completion event
            await self.sse_manager.emit_event(
                "privacy_team",
                "PRIVACY_REQUEST_COMPLETED",
                {
                    "request_id": request_id,
                    "request_type": request.request_type.value,
                    "completed_by": user_id
                },
                privacy_level="internal"
            )
            
            return result
            
        except Exception as e:
            request.status = RequestStatus.rejected
            request.completion_notes = f"Processing failed: {str(e)}"
            self.db.commit()
            raise

    async def _process_access_request(self, request: PrivacyRequest) -> Dict[str, Any]:
        """Process a data access request (GDPR Article 15)."""
        subject = self.get_data_subject(request.data_subject_id)
        if not subject:
            raise ValueError("Data subject not found")
        
        # Collect all personal data
        personal_data = {
            "basic_info": {
                "external_id": subject.external_id,
                "data_categories": subject.data_categories,
                "processing_purposes": subject.processing_purposes,
                "jurisdiction": subject.jurisdiction,
                "created_at": subject.created_at.isoformat()
            },
            "consents": [],
            "privacy_requests": [],
            "retention_records": []
        }
        
        # Add consent history
        consents = self.db.query(DataConsent).filter(
            DataConsent.data_subject_id == request.data_subject_id
        ).all()
        
        for consent in consents:
            personal_data["consents"].append({
                "purpose": consent.purpose.value,
                "status": consent.status.value,
                "granted_at": consent.granted_at.isoformat() if consent.granted_at else None,
                "withdrawn_at": consent.withdrawn_at.isoformat() if consent.withdrawn_at else None
            })
        
        return {
            "data_export": personal_data,
            "export_format": "json",
            "generated_at": datetime.utcnow().isoformat()
        }

    async def _process_erasure_request(self, request: PrivacyRequest) -> Dict[str, Any]:
        """Process a data erasure request (GDPR Article 17 - Right to be forgotten)."""
        subject = self.get_data_subject(request.data_subject_id)
        if not subject:
            raise ValueError("Data subject not found")
        
        # Check if erasure is legally possible
        legal_holds = self.db.query(DataRetentionRecord).filter(
            DataRetentionRecord.data_subject_id == request.data_subject_id,
            DataRetentionRecord.legal_hold == True
        ).count()
        
        if legal_holds > 0:
            return {
                "action": "erasure_denied",
                "reason": "Data subject to legal hold",
                "legal_holds_count": legal_holds
            }
        
        # Anonymize the data subject
        success = self.anonymize_data_subject(request.data_subject_id, "GDPR Article 17 - Right to erasure")
        
        if success:
            # Update retention records
            retention_records = self.db.query(DataRetentionRecord).filter(
                DataRetentionRecord.data_subject_id == request.data_subject_id
            ).all()
            
            for record in retention_records:
                record.status = RetentionStatus.anonymized
                record.anonymized_at = datetime.utcnow()
            
            self.db.commit()
            
            return {
                "action": "erasure_completed",
                "anonymized_at": datetime.utcnow().isoformat(),
                "records_affected": len(retention_records)
            }
        
        return {"action": "erasure_failed", "reason": "Technical error"}

    async def _process_portability_request(self, request: PrivacyRequest) -> Dict[str, Any]:
        """Process a data portability request (GDPR Article 20)."""
        # Generate structured export
        export_request = DataExportRequest(
            data_subject_id=request.data_subject_id,
            export_format="json",
            include_metadata=True,
            include_consent_history=True
        )
        
        export_result = await self.export_data_subject_data(export_request)
        
        return {
            "action": "portability_export_generated",
            "export_id": export_result["export_id"],
            "download_url": export_result["download_url"],
            "expires_at": export_result["expires_at"]
        }

    async def _process_rectification_request(self, request: PrivacyRequest) -> Dict[str, Any]:
        """Process a data rectification request (GDPR Article 16)."""
        # This would typically involve manual review and data updates
        return {
            "action": "rectification_review_required",
            "message": "Request requires manual review for data accuracy updates",
            "specific_data": request.specific_data_requested
        }

    async def _process_restriction_request(self, request: PrivacyRequest) -> Dict[str, Any]:
        """Process a processing restriction request (GDPR Article 18)."""
        # Mark data for restricted processing
        retention_records = self.db.query(DataRetentionRecord).filter(
            DataRetentionRecord.data_subject_id == request.data_subject_id,
            DataRetentionRecord.status == RetentionStatus.active
        ).all()
        
        restricted_count = 0
        for record in retention_records:
            record.legal_hold = True
            record.legal_hold_reason = f"Processing restriction requested - Request ID: {request.id}"
            restricted_count += 1
        
        self.db.commit()
        
        return {
            "action": "processing_restricted",
            "restricted_records": restricted_count,
            "restriction_date": datetime.utcnow().isoformat()
        }

    def get_privacy_requests(self, search: PrivacyRequestSearch) -> Tuple[List[PrivacyRequest], int]:
        """Get privacy requests with filtering."""
        query = self.db.query(PrivacyRequest)
        
        if search.data_subject_id:
            query = query.filter(PrivacyRequest.data_subject_id == search.data_subject_id)
        if search.request_type:
            query = query.filter(PrivacyRequest.request_type == search.request_type)
        if search.status:
            query = query.filter(PrivacyRequest.status == search.status)
        if search.assigned_to:
            query = query.filter(PrivacyRequest.assigned_to == search.assigned_to)
        if search.priority:
            query = query.filter(PrivacyRequest.priority == search.priority)
        if search.date_from:
            query = query.filter(PrivacyRequest.submitted_at >= search.date_from)
        if search.date_to:
            query = query.filter(PrivacyRequest.submitted_at <= search.date_to)
        if search.overdue_only:
            query = query.filter(
                PrivacyRequest.legal_deadline < datetime.utcnow(),
                PrivacyRequest.status.in_([RequestStatus.submitted, RequestStatus.in_progress])
            )
        
        total_count = query.count()
        requests = query.order_by(PrivacyRequest.legal_deadline.asc()).offset(search.offset).limit(search.limit).all()
        
        return requests, total_count

    # Data Retention Management
    def create_retention_record(self, retention_data: DataRetentionRecordCreate) -> DataRetentionRecord:
        """Create a new data retention record."""
        # Calculate retention expiry
        retention_expires_at = retention_data.data_collected_at + timedelta(
            days=retention_data.retention_period_months * 30
        )
        
        db_record = DataRetentionRecord(
            retention_expires_at=retention_expires_at,
            **retention_data.dict()
        )
        
        self.db.add(db_record)
        self.db.commit()
        self.db.refresh(db_record)
        
        return db_record

    def get_retention_records(self, search: RetentionSearch) -> Tuple[List[DataRetentionRecord], int]:
        """Get retention records with filtering."""
        query = self.db.query(DataRetentionRecord)
        
        if search.data_subject_id:
            query = query.filter(DataRetentionRecord.data_subject_id == search.data_subject_id)
        if search.data_category:
            query = query.filter(DataRetentionRecord.data_category == search.data_category)
        if search.status:
            query = query.filter(DataRetentionRecord.status == search.status)
        if search.expires_soon:
            thirty_days = datetime.utcnow() + timedelta(days=30)
            query = query.filter(DataRetentionRecord.retention_expires_at <= thirty_days)
        if search.overdue_only:
            query = query.filter(
                DataRetentionRecord.retention_expires_at < datetime.utcnow(),
                DataRetentionRecord.status == RetentionStatus.active,
                DataRetentionRecord.legal_hold == False
            )
        
        total_count = query.count()
        records = query.order_by(DataRetentionRecord.retention_expires_at.asc()).offset(search.offset).limit(search.limit).all()
        
        return records, total_count

    async def process_retention_expiry(self):
        """Process expired retention records for deletion/anonymization."""
        expired_records = self.db.query(DataRetentionRecord).filter(
            DataRetentionRecord.retention_expires_at < datetime.utcnow(),
            DataRetentionRecord.status == RetentionStatus.active,
            DataRetentionRecord.legal_hold == False
        ).all()
        
        processed_count = 0
        for record in expired_records:
            try:
                if record.deletion_method == "anonymize":
                    # Anonymize the data subject
                    success = self.anonymize_data_subject(
                        record.data_subject_id, 
                        f"Retention period expired - Record ID: {record.id}"
                    )
                    if success:
                        record.status = RetentionStatus.anonymized
                        record.anonymized_at = datetime.utcnow()
                else:
                    # Schedule for deletion
                    record.status = RetentionStatus.scheduled_deletion
                    record.deletion_scheduled_at = datetime.utcnow()
                
                processed_count += 1
                
            except Exception as e:
                logger.error(f"Failed to process retention record {record.id}: {str(e)}")
        
        self.db.commit()
        
        if processed_count > 0:
            await self.sse_manager.emit_event(
                "privacy_team",
                "RETENTION_PROCESSING_COMPLETED",
                {
                    "processed_count": processed_count,
                    "processed_at": datetime.utcnow().isoformat()
                },
                privacy_level="internal"
            )
        
        logger.info(f"Processed {processed_count} expired retention records")

    # Data Export
    async def export_data_subject_data(self, export_request: DataExportRequest) -> Dict[str, Any]:
        """Export all data for a data subject."""
        subject = self.get_data_subject(export_request.data_subject_id)
        if not subject:
            raise ValueError("Data subject not found")
        
        # Generate export ID
        export_id = hashlib.sha256(f"{export_request.data_subject_id}_{datetime.utcnow().isoformat()}".encode()).hexdigest()[:16]
        
        # Collect data based on request parameters
        export_data = {
            "data_subject_id": subject.id,
            "external_id": subject.external_id,
            "export_generated_at": datetime.utcnow().isoformat(),
            "export_format": export_request.export_format
        }
        
        if export_request.include_metadata:
            export_data["metadata"] = {
                "data_categories": subject.data_categories,
                "processing_purposes": subject.processing_purposes,
                "jurisdiction": subject.jurisdiction,
                "created_at": subject.created_at.isoformat()
            }
        
        if export_request.include_consent_history:
            consents = self.db.query(DataConsent).filter(
                DataConsent.data_subject_id == export_request.data_subject_id
            ).all()
            
            export_data["consent_history"] = [
                {
                    "purpose": consent.purpose.value,
                    "status": consent.status.value,
                    "granted_at": consent.granted_at.isoformat() if consent.granted_at else None,
                    "withdrawn_at": consent.withdrawn_at.isoformat() if consent.withdrawn_at else None
                }
                for consent in consents
            ]
        
        # In a real implementation, save to secure storage and generate signed URL
        download_url = f"/api/privacy/exports/{export_id}/download"
        expires_at = datetime.utcnow() + timedelta(hours=24)
        
        return {
            "export_id": export_id,
            "download_url": download_url,
            "expires_at": expires_at.isoformat(),
            "file_size": len(json.dumps(export_data).encode())
        }

    # Analytics and Reporting
    def get_privacy_analytics(self) -> Dict[str, Any]:
        """Get privacy compliance analytics."""
        # Data subject analytics
        total_subjects = self.db.query(DataSubject).count()
        active_subjects = self.db.query(DataSubject).filter(DataSubject.is_active == True).count()
        
        # Consent analytics
        total_consents = self.db.query(DataConsent).count()
        active_consents = self.db.query(DataConsent).filter(DataConsent.status == ConsentStatus.granted).count()
        
        # Request analytics
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_requests = self.db.query(PrivacyRequest).filter(
            PrivacyRequest.submitted_at >= thirty_days_ago
        ).count()
        
        overdue_requests = self.db.query(PrivacyRequest).filter(
            PrivacyRequest.legal_deadline < datetime.utcnow(),
            PrivacyRequest.status.in_([RequestStatus.submitted, RequestStatus.in_progress])
        ).count()
        
        # Retention analytics
        expired_records = self.db.query(DataRetentionRecord).filter(
            DataRetentionRecord.retention_expires_at < datetime.utcnow(),
            DataRetentionRecord.status == RetentionStatus.active
        ).count()
        
        return {
            "total_data_subjects": total_subjects,
            "active_data_subjects": active_subjects,
            "consent_analytics": {
                "total_consents": total_consents,
                "active_consents": active_consents,
                "consent_rate": (active_consents / total_consents * 100) if total_consents > 0 else 0
            },
            "request_analytics": {
                "recent_requests": recent_requests,
                "overdue_requests": overdue_requests
            },
            "retention_analytics": {
                "expired_records": expired_records
            },
            "compliance_score": self._calculate_compliance_score()
        }

    def _calculate_compliance_score(self) -> float:
        """Calculate overall privacy compliance score."""
        # Simple scoring algorithm - can be enhanced
        score = 100.0
        
        # Deduct for overdue requests
        overdue_requests = self.db.query(PrivacyRequest).filter(
            PrivacyRequest.legal_deadline < datetime.utcnow(),
            PrivacyRequest.status.in_([RequestStatus.submitted, RequestStatus.in_progress])
        ).count()
        
        score -= min(overdue_requests * 10, 50)  # Max 50 point deduction
        
        # Deduct for expired retention records
        expired_records = self.db.query(DataRetentionRecord).filter(
            DataRetentionRecord.retention_expires_at < datetime.utcnow(),
            DataRetentionRecord.status == RetentionStatus.active,
            DataRetentionRecord.legal_hold == False
        ).count()
        
        score -= min(expired_records * 5, 30)  # Max 30 point deduction
        
        return max(score, 0.0)

    # Utility Methods
    def _encrypt_data(self, data: str) -> str:
        """Encrypt sensitive personal data."""
        if not data:
            return ""
        return self.cipher.encrypt(data.encode()).decode()

    def _decrypt_data(self, encrypted_data: str) -> str:
        """Decrypt sensitive personal data."""
        if not encrypted_data:
            return ""
        return self.cipher.decrypt(encrypted_data.encode()).decode()

    def _calculate_legal_deadline(self, request_type: RequestType) -> datetime:
        """Calculate legal deadline based on request type and jurisdiction."""
        # GDPR standard: 1 month, extendable to 3 months for complex requests
        if request_type in [RequestType.access, RequestType.portability]:
            return datetime.utcnow() + timedelta(days=30)
        elif request_type == RequestType.erasure:
            return datetime.utcnow() + timedelta(days=30)
        else:
            return datetime.utcnow() + timedelta(days=30)

    # Bulk Operations
    async def bulk_consent_update(self, bulk_update: BulkConsentUpdate) -> Dict[str, Any]:
        """Perform bulk consent status updates."""
        success_count = 0
        failed_count = 0
        errors = []
        
        for subject_id in bulk_update.data_subject_ids:
            try:
                consents = self.db.query(DataConsent).filter(
                    DataConsent.data_subject_id == subject_id,
                    DataConsent.purpose == bulk_update.purpose
                ).all()
                
                for consent in consents:
                    consent.status = bulk_update.new_status
                    if bulk_update.new_status == ConsentStatus.withdrawn:
                        consent.withdrawn_at = datetime.utcnow()
                
                success_count += len(consents)
                
            except Exception as e:
                failed_count += 1
                errors.append(f"Subject {subject_id}: {str(e)}")
        
        self.db.commit()
        
        return {
            "success_count": success_count,
            "failed_count": failed_count,
            "errors": errors
        }




