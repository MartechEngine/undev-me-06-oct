from pydantic import BaseModel, Field, validator, ConfigDict
from typing import List, Optional, Dict, Any, Union
from datetime import datetime
from enum import Enum

from app.models.privacy import (
    DataProcessingPurpose, DataCategory, ConsentStatus, RequestStatus, 
    RequestType, RetentionStatus
)

# Data Subject Models
class DataSubjectCreate(BaseModel):
    external_id: str = Field(..., max_length=100)
    email_hash: str = Field(..., max_length=64)
    first_name_encrypted: str
    last_name_encrypted: str
    email_encrypted: str
    phone_encrypted: Optional[str] = None
    data_categories: List[DataCategory]
    processing_purposes: List[DataProcessingPurpose]
    country_code: str = Field(..., max_length=2)
    jurisdiction: str = Field(..., max_length=50)

class DataSubjectUpdate(BaseModel):
    data_categories: Optional[List[DataCategory]] = None
    processing_purposes: Optional[List[DataProcessingPurpose]] = None
    country_code: Optional[str] = Field(None, max_length=2)
    jurisdiction: Optional[str] = Field(None, max_length=50)
    is_active: Optional[bool] = None
    last_activity_at: Optional[datetime] = None

class DataSubjectResponse(BaseModel):
    id: int
    external_id: str
    email_hash: str
    data_categories: List[str]
    processing_purposes: List[str]
    country_code: str
    jurisdiction: str
    is_active: bool
    is_anonymized: bool
    created_at: datetime
    updated_at: datetime
    last_activity_at: Optional[datetime]
    consent_count: int = 0
    active_consents: int = 0

    model_config = ConfigDict(from_attributes=True)

# Consent Models
class DataConsentCreate(BaseModel):
    data_subject_id: int
    purpose: DataProcessingPurpose
    data_categories: List[DataCategory]
    status: ConsentStatus
    legal_basis: str = Field(..., max_length=50)
    consent_text: str
    consent_method: str = Field(..., max_length=50)
    consent_source: str = Field(..., max_length=100)
    consent_version: str = Field(..., max_length=20)
    expires_at: Optional[datetime] = None
    ip_address: Optional[str] = Field(None, max_length=45)
    user_agent: Optional[str] = None
    consent_proof: Optional[Dict[str, Any]] = None

class DataConsentUpdate(BaseModel):
    status: Optional[ConsentStatus] = None
    withdrawn_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None

class DataConsentResponse(BaseModel):
    id: int
    data_subject_id: int
    purpose: DataProcessingPurpose
    data_categories: List[str]
    status: ConsentStatus
    legal_basis: str
    consent_text: str
    consent_method: str
    consent_source: str
    consent_version: str
    granted_at: Optional[datetime]
    withdrawn_at: Optional[datetime]
    expires_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Privacy Request Models
class PrivacyRequestCreate(BaseModel):
    data_subject_id: int
    request_type: RequestType
    description: str
    specific_data_requested: Optional[Dict[str, Any]] = None
    reason: Optional[str] = None
    priority: str = Field("normal", max_length=20)
    request_files: Optional[List[Dict[str, Any]]] = None

class PrivacyRequestUpdate(BaseModel):
    status: Optional[RequestStatus] = None
    assigned_to: Optional[int] = None
    response_data: Optional[Dict[str, Any]] = None
    response_notes: Optional[str] = None
    completion_notes: Optional[str] = None
    response_files: Optional[List[Dict[str, Any]]] = None
    identity_verified: Optional[bool] = None
    verification_method: Optional[str] = None
    verification_notes: Optional[str] = None

class PrivacyRequestResponse(BaseModel):
    id: int
    data_subject_id: int
    request_type: RequestType
    status: RequestStatus
    description: str
    specific_data_requested: Optional[Dict[str, Any]]
    reason: Optional[str]
    assigned_to: Optional[int]
    priority: str
    response_notes: Optional[str]
    completion_notes: Optional[str]
    legal_deadline: Optional[datetime]
    internal_deadline: Optional[datetime]
    identity_verified: bool
    verification_method: Optional[str]
    submitted_at: datetime
    acknowledged_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Data Retention Models
class DataRetentionRecordCreate(BaseModel):
    data_subject_id: int
    data_category: DataCategory
    processing_purpose: DataProcessingPurpose
    retention_period_months: int = Field(..., ge=1)
    retention_reason: str = Field(..., max_length=200)
    data_collected_at: datetime
    legal_hold: bool = False
    legal_hold_reason: Optional[str] = None

class DataRetentionRecordUpdate(BaseModel):
    status: Optional[RetentionStatus] = None
    deletion_scheduled_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None
    anonymized_at: Optional[datetime] = None
    last_accessed_at: Optional[datetime] = None
    access_frequency: Optional[int] = None
    legal_hold: Optional[bool] = None
    legal_hold_reason: Optional[str] = None

class DataRetentionRecordResponse(BaseModel):
    id: int
    data_subject_id: int
    data_category: DataCategory
    processing_purpose: DataProcessingPurpose
    retention_period_months: int
    retention_reason: str
    status: RetentionStatus
    data_collected_at: datetime
    retention_expires_at: datetime
    deletion_scheduled_at: Optional[datetime]
    deleted_at: Optional[datetime]
    anonymized_at: Optional[datetime]
    last_accessed_at: Optional[datetime]
    access_frequency: int
    legal_hold: bool
    legal_hold_reason: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Data Processing Activity Models
class DataProcessingActivityCreate(BaseModel):
    name: str = Field(..., max_length=200)
    description: str
    activity_id: str = Field(..., max_length=50)
    controller_name: str = Field(..., max_length=200)
    controller_contact: Dict[str, Any]
    processor_name: Optional[str] = Field(None, max_length=200)
    processor_contact: Optional[Dict[str, Any]] = None
    purposes: List[DataProcessingPurpose]
    data_categories: List[DataCategory]
    data_subject_categories: List[str]
    legal_basis: Dict[str, str]  # purpose -> legal basis mapping
    legitimate_interests: Optional[str] = None
    recipients: Optional[List[str]] = None
    third_country_transfers: Optional[Dict[str, Any]] = None
    transfer_safeguards: Optional[Dict[str, Any]] = None
    retention_periods: Dict[str, int]  # category -> months mapping
    security_measures: List[str]
    rights_procedures: Dict[str, str]

class DataProcessingActivityUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    controller_name: Optional[str] = Field(None, max_length=200)
    controller_contact: Optional[Dict[str, Any]] = None
    processor_name: Optional[str] = Field(None, max_length=200)
    processor_contact: Optional[Dict[str, Any]] = None
    purposes: Optional[List[DataProcessingPurpose]] = None
    data_categories: Optional[List[DataCategory]] = None
    data_subject_categories: Optional[List[str]] = None
    legal_basis: Optional[Dict[str, str]] = None
    legitimate_interests: Optional[str] = None
    recipients: Optional[List[str]] = None
    third_country_transfers: Optional[Dict[str, Any]] = None
    transfer_safeguards: Optional[Dict[str, Any]] = None
    retention_periods: Optional[Dict[str, int]] = None
    security_measures: Optional[List[str]] = None
    rights_procedures: Optional[Dict[str, str]] = None
    is_active: Optional[bool] = None
    last_reviewed_at: Optional[datetime] = None
    next_review_due: Optional[datetime] = None

class DataProcessingActivityResponse(BaseModel):
    id: int
    name: str
    description: str
    activity_id: str
    controller_name: str
    controller_contact: Dict[str, Any]
    processor_name: Optional[str]
    processor_contact: Optional[Dict[str, Any]]
    purposes: List[str]
    data_categories: List[str]
    data_subject_categories: List[str]
    legal_basis: Dict[str, str]
    legitimate_interests: Optional[str]
    recipients: Optional[List[str]]
    third_country_transfers: Optional[Dict[str, Any]]
    transfer_safeguards: Optional[Dict[str, Any]]
    retention_periods: Dict[str, int]
    security_measures: List[str]
    rights_procedures: Dict[str, str]
    is_active: bool
    last_reviewed_at: Optional[datetime]
    next_review_due: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Data Breach Models
class DataBreachCreate(BaseModel):
    breach_id: str = Field(..., max_length=50)
    title: str = Field(..., max_length=200)
    description: str
    breach_type: str = Field(..., max_length=50)
    severity: str = Field(..., max_length=20)
    data_categories_affected: List[DataCategory]
    estimated_affected_subjects: Optional[int] = None
    discovered_at: datetime
    occurred_at: Optional[datetime] = None
    likelihood_of_harm: str = Field(..., max_length=20)
    potential_consequences: str
    incident_response_team: List[Dict[str, Any]]

class DataBreachUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    severity: Optional[str] = Field(None, max_length=20)
    confirmed_affected_subjects: Optional[int] = None
    contained_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    risk_mitigation_measures: Optional[str] = None
    authority_notification_required: Optional[bool] = None
    authority_notified_at: Optional[datetime] = None
    authority_reference: Optional[str] = Field(None, max_length=100)
    subject_notification_required: Optional[bool] = None
    subjects_notified_at: Optional[datetime] = None
    notification_method: Optional[str] = Field(None, max_length=50)
    investigation_notes: Optional[str] = None
    root_cause: Optional[str] = None
    corrective_actions: Optional[List[Dict[str, Any]]] = None
    status: Optional[str] = Field(None, max_length=50)

class DataBreachResponse(BaseModel):
    id: int
    breach_id: str
    title: str
    description: str
    breach_type: str
    severity: str
    data_categories_affected: List[str]
    estimated_affected_subjects: Optional[int]
    confirmed_affected_subjects: Optional[int]
    discovered_at: datetime
    occurred_at: Optional[datetime]
    contained_at: Optional[datetime]
    resolved_at: Optional[datetime]
    likelihood_of_harm: str
    potential_consequences: str
    risk_mitigation_measures: Optional[str]
    authority_notification_required: bool
    authority_notified_at: Optional[datetime]
    authority_reference: Optional[str]
    subject_notification_required: bool
    subjects_notified_at: Optional[datetime]
    notification_method: Optional[str]
    incident_response_team: List[Dict[str, Any]]
    investigation_notes: Optional[str]
    root_cause: Optional[str]
    corrective_actions: Optional[List[Dict[str, Any]]]
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Privacy Impact Assessment Models
class PrivacyImpactAssessmentCreate(BaseModel):
    title: str = Field(..., max_length=200)
    assessment_id: str = Field(..., max_length=50)
    processing_activity_id: Optional[int] = None
    description: str
    necessity_justification: str
    privacy_risks: List[Dict[str, Any]]
    risk_likelihood: Dict[str, int]  # risk_id -> likelihood score
    risk_impact: Dict[str, int]  # risk_id -> impact score
    overall_risk_level: str = Field(..., max_length=20)
    mitigation_measures: List[Dict[str, Any]]
    residual_risks: Optional[List[Dict[str, Any]]] = None
    stakeholders_consulted: List[Dict[str, Any]]
    dpo_consulted: bool = False
    dpo_opinion: Optional[str] = None

class PrivacyImpactAssessmentUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    necessity_justification: Optional[str] = None
    privacy_risks: Optional[List[Dict[str, Any]]] = None
    risk_likelihood: Optional[Dict[str, int]] = None
    risk_impact: Optional[Dict[str, int]] = None
    overall_risk_level: Optional[str] = Field(None, max_length=20)
    mitigation_measures: Optional[List[Dict[str, Any]]] = None
    residual_risks: Optional[List[Dict[str, Any]]] = None
    stakeholders_consulted: Optional[List[Dict[str, Any]]] = None
    dpo_consulted: Optional[bool] = None
    dpo_opinion: Optional[str] = None
    authority_consultation_required: Optional[bool] = None
    authority_consulted_at: Optional[datetime] = None
    authority_opinion: Optional[str] = None
    status: Optional[str] = Field(None, max_length=50)
    approved_by: Optional[int] = None
    approved_at: Optional[datetime] = None
    next_review_date: Optional[datetime] = None

class PrivacyImpactAssessmentResponse(BaseModel):
    id: int
    title: str
    assessment_id: str
    processing_activity_id: Optional[int]
    description: str
    necessity_justification: str
    privacy_risks: List[Dict[str, Any]]
    risk_likelihood: Dict[str, int]
    risk_impact: Dict[str, int]
    overall_risk_level: str
    mitigation_measures: List[Dict[str, Any]]
    residual_risks: Optional[List[Dict[str, Any]]]
    stakeholders_consulted: List[Dict[str, Any]]
    dpo_consulted: bool
    dpo_opinion: Optional[str]
    authority_consultation_required: bool
    authority_consulted_at: Optional[datetime]
    authority_opinion: Optional[str]
    status: str
    approved_by: Optional[int]
    approved_at: Optional[datetime]
    next_review_date: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Search and Filter Models
class PrivacyRequestSearch(BaseModel):
    data_subject_id: Optional[int] = None
    request_type: Optional[RequestType] = None
    status: Optional[RequestStatus] = None
    assigned_to: Optional[int] = None
    priority: Optional[str] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    overdue_only: bool = False
    limit: int = Field(50, ge=1, le=100)
    offset: int = Field(0, ge=0)

class ConsentSearch(BaseModel):
    data_subject_id: Optional[int] = None
    purpose: Optional[DataProcessingPurpose] = None
    status: Optional[ConsentStatus] = None
    expires_soon: Optional[bool] = None  # Expires within 30 days
    limit: int = Field(50, ge=1, le=100)
    offset: int = Field(0, ge=0)

class RetentionSearch(BaseModel):
    data_subject_id: Optional[int] = None
    data_category: Optional[DataCategory] = None
    status: Optional[RetentionStatus] = None
    expires_soon: Optional[bool] = None  # Expires within 30 days
    overdue_only: bool = False
    limit: int = Field(50, ge=1, le=100)
    offset: int = Field(0, ge=0)

# Analytics Models
class PrivacyAnalytics(BaseModel):
    total_data_subjects: int
    active_data_subjects: int
    data_subjects_by_jurisdiction: Dict[str, int]
    consent_analytics: Dict[str, Any]
    request_analytics: Dict[str, Any]
    retention_analytics: Dict[str, Any]
    breach_analytics: Dict[str, Any]
    compliance_score: float

class ConsentAnalytics(BaseModel):
    total_consents: int
    active_consents: int
    consents_by_purpose: Dict[str, int]
    consents_by_status: Dict[str, int]
    consent_withdrawal_rate: float
    expiring_soon: int

class ComplianceReport(BaseModel):
    report_period: str
    jurisdiction: str
    data_subject_count: int
    consent_compliance: Dict[str, Any]
    request_fulfillment: Dict[str, Any]
    retention_compliance: Dict[str, Any]
    breach_incidents: int
    recommendations: List[str]
    overall_score: float

# Export Models
class DataExportRequest(BaseModel):
    data_subject_id: int
    export_format: str = "json"  # json, xml, csv
    include_metadata: bool = True
    include_consent_history: bool = True
    include_request_history: bool = False
    anonymize_sensitive: bool = False

class DataExportResponse(BaseModel):
    export_id: str
    data_subject_id: int
    export_format: str
    file_size: Optional[int]
    download_url: Optional[str]
    expires_at: datetime
    created_at: datetime

# Bulk Operations
class BulkConsentUpdate(BaseModel):
    data_subject_ids: List[int]
    purpose: DataProcessingPurpose
    new_status: ConsentStatus
    reason: str

class BulkRetentionAction(BaseModel):
    retention_record_ids: List[int]
    action: str  # schedule_deletion, anonymize, extend_retention
    reason: str
    parameters: Optional[Dict[str, Any]] = None

class BulkOperationResult(BaseModel):
    success_count: int
    failed_count: int
    errors: List[str]
    warnings: List[str]




