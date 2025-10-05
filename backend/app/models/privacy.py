from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, JSON, ForeignKey, Enum as SQLAlchemyEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from enum import Enum

from app.db.base import Base

class DataProcessingPurpose(str, Enum):
    marketing_analytics = "marketing_analytics"
    campaign_management = "campaign_management"
    reporting = "reporting"
    user_management = "user_management"
    system_administration = "system_administration"
    legal_compliance = "legal_compliance"
    security_monitoring = "security_monitoring"
    performance_optimization = "performance_optimization"

class DataCategory(str, Enum):
    personal_identifiers = "personal_identifiers"
    contact_information = "contact_information"
    demographic_data = "demographic_data"
    behavioral_data = "behavioral_data"
    technical_data = "technical_data"
    usage_data = "usage_data"
    preference_data = "preference_data"
    financial_data = "financial_data"
    sensitive_data = "sensitive_data"

class ConsentStatus(str, Enum):
    granted = "granted"
    withdrawn = "withdrawn"
    pending = "pending"
    expired = "expired"
    not_required = "not_required"

class RequestStatus(str, Enum):
    submitted = "submitted"
    in_progress = "in_progress"
    completed = "completed"
    rejected = "rejected"
    partially_completed = "partially_completed"

class RequestType(str, Enum):
    access = "access"  # Right to access
    rectification = "rectification"  # Right to rectification
    erasure = "erasure"  # Right to erasure (right to be forgotten)
    portability = "portability"  # Right to data portability
    restriction = "restriction"  # Right to restriction of processing
    objection = "objection"  # Right to object
    withdraw_consent = "withdraw_consent"  # Withdraw consent

class RetentionStatus(str, Enum):
    active = "active"
    archived = "archived"
    scheduled_deletion = "scheduled_deletion"
    deleted = "deleted"
    anonymized = "anonymized"

class DataSubject(Base):
    """
    Data subjects (individuals) whose personal data is processed.
    Tracks consent, preferences, and data subject rights.
    """
    __tablename__ = "data_subjects"

    id = Column(Integer, primary_key=True, index=True)
    
    # Identification (may be pseudonymized)
    external_id = Column(String(100), unique=True, index=True)  # External system ID
    email_hash = Column(String(64), index=True)  # Hashed email for identification
    
    # Data Subject Information
    first_name_encrypted = Column(Text)  # Encrypted personal data
    last_name_encrypted = Column(Text)
    email_encrypted = Column(Text)
    phone_encrypted = Column(Text)
    
    # Metadata
    data_categories = Column(JSON)  # List of data categories we process
    processing_purposes = Column(JSON)  # List of processing purposes
    
    # Geographic and Legal
    country_code = Column(String(2))  # ISO country code
    jurisdiction = Column(String(50))  # Legal jurisdiction (GDPR, CCPA, etc.)
    
    # Status
    is_active = Column(Boolean, default=True)
    is_anonymized = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    last_activity_at = Column(DateTime(timezone=True))
    
    # Relationships
    consents = relationship("DataConsent", back_populates="data_subject")
    privacy_requests = relationship("PrivacyRequest", back_populates="data_subject")
    retention_records = relationship("DataRetentionRecord", back_populates="data_subject")

class DataConsent(Base):
    """
    Consent records for data processing activities.
    Tracks granular consent for different purposes and data categories.
    """
    __tablename__ = "data_consents"

    id = Column(Integer, primary_key=True, index=True)
    data_subject_id = Column(Integer, ForeignKey("data_subjects.id"), nullable=False, index=True)
    
    # Consent Details
    purpose = Column(SQLAlchemyEnum(DataProcessingPurpose), nullable=False, index=True)
    data_categories = Column(JSON, nullable=False)  # List of data categories
    status = Column(SQLAlchemyEnum(ConsentStatus), nullable=False, index=True)
    
    # Legal Basis
    legal_basis = Column(String(50), nullable=False)  # consent, legitimate_interest, etc.
    consent_text = Column(Text)  # The consent text shown to user
    
    # Consent Mechanism
    consent_method = Column(String(50))  # web_form, api, email, etc.
    consent_source = Column(String(100))  # Source system/application
    consent_version = Column(String(20))  # Version of consent text
    
    # Validity
    granted_at = Column(DateTime(timezone=True))
    withdrawn_at = Column(DateTime(timezone=True))
    expires_at = Column(DateTime(timezone=True))
    
    # Audit Trail
    ip_address = Column(String(45))
    user_agent = Column(Text)
    consent_proof = Column(JSON)  # Additional proof of consent
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    data_subject = relationship("DataSubject", back_populates="consents")

class PrivacyRequest(Base):
    """
    Data subject rights requests (GDPR Article 15-22, CCPA, etc.).
    Handles access, rectification, erasure, portability, and other rights.
    """
    __tablename__ = "privacy_requests"

    id = Column(Integer, primary_key=True, index=True)
    data_subject_id = Column(Integer, ForeignKey("data_subjects.id"), nullable=False, index=True)
    
    # Request Details
    request_type = Column(SQLAlchemyEnum(RequestType), nullable=False, index=True)
    status = Column(SQLAlchemyEnum(RequestStatus), default=RequestStatus.submitted, nullable=False, index=True)
    
    # Request Content
    description = Column(Text)
    specific_data_requested = Column(JSON)  # Specific data categories or fields
    reason = Column(Text)  # Reason for request (optional)
    
    # Processing
    assigned_to = Column(Integer, ForeignKey("users.id"))
    priority = Column(String(20), default="normal")  # low, normal, high, urgent
    
    # Response
    response_data = Column(JSON)  # Response content (anonymized for logs)
    response_notes = Column(Text)
    completion_notes = Column(Text)
    
    # Files and Evidence
    request_files = Column(JSON)  # Uploaded files with request
    response_files = Column(JSON)  # Files provided in response
    
    # Compliance Tracking
    legal_deadline = Column(DateTime(timezone=True))  # Legal deadline for response
    internal_deadline = Column(DateTime(timezone=True))
    
    # Verification
    identity_verified = Column(Boolean, default=False)
    verification_method = Column(String(50))
    verification_notes = Column(Text)
    
    # Timestamps
    submitted_at = Column(DateTime(timezone=True), server_default=func.now())
    acknowledged_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    data_subject = relationship("DataSubject", back_populates="privacy_requests")
    assigned_user = relationship("User")

class DataRetentionRecord(Base):
    """
    Data retention tracking for compliance with retention policies.
    Tracks when data should be deleted or anonymized.
    """
    __tablename__ = "data_retention_records"

    id = Column(Integer, primary_key=True, index=True)
    data_subject_id = Column(Integer, ForeignKey("data_subjects.id"), nullable=False, index=True)
    
    # Data Classification
    data_category = Column(SQLAlchemyEnum(DataCategory), nullable=False, index=True)
    processing_purpose = Column(SQLAlchemyEnum(DataProcessingPurpose), nullable=False)
    
    # Retention Policy
    retention_period_months = Column(Integer, nullable=False)
    retention_reason = Column(String(200))  # Legal basis for retention
    
    # Status Tracking
    status = Column(SQLAlchemyEnum(RetentionStatus), default=RetentionStatus.active, nullable=False, index=True)
    
    # Important Dates
    data_collected_at = Column(DateTime(timezone=True), nullable=False)
    retention_expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
    deletion_scheduled_at = Column(DateTime(timezone=True))
    deleted_at = Column(DateTime(timezone=True))
    anonymized_at = Column(DateTime(timezone=True))
    
    # Processing Details
    last_accessed_at = Column(DateTime(timezone=True))
    access_frequency = Column(Integer, default=0)
    
    # Compliance Notes
    legal_hold = Column(Boolean, default=False)  # Legal hold prevents deletion
    legal_hold_reason = Column(Text)
    deletion_method = Column(String(50))  # secure_delete, anonymize, etc.
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    data_subject = relationship("DataSubject", back_populates="retention_records")

class DataProcessingActivity(Base):
    """
    Record of Processing Activities (ROPA) as required by GDPR Article 30.
    Documents all data processing activities within the organization.
    """
    __tablename__ = "data_processing_activities"

    id = Column(Integer, primary_key=True, index=True)
    
    # Activity Identification
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    activity_id = Column(String(50), unique=True, nullable=False, index=True)
    
    # Responsible Parties
    controller_name = Column(String(200), nullable=False)
    controller_contact = Column(JSON)  # Contact details
    processor_name = Column(String(200))  # If using processors
    processor_contact = Column(JSON)
    
    # Data Processing Details
    purposes = Column(JSON, nullable=False)  # List of processing purposes
    data_categories = Column(JSON, nullable=False)  # Categories of personal data
    data_subject_categories = Column(JSON, nullable=False)  # Categories of data subjects
    
    # Legal Basis
    legal_basis = Column(JSON, nullable=False)  # Legal basis for each purpose
    legitimate_interests = Column(Text)  # If legitimate interest is basis
    
    # Recipients and Transfers
    recipients = Column(JSON)  # Categories of recipients
    third_country_transfers = Column(JSON)  # International transfers
    transfer_safeguards = Column(JSON)  # Safeguards for transfers
    
    # Retention and Security
    retention_periods = Column(JSON, nullable=False)  # Retention for each category
    security_measures = Column(JSON)  # Technical and organizational measures
    
    # Data Subject Rights
    rights_procedures = Column(JSON)  # Procedures for exercising rights
    
    # Status and Compliance
    is_active = Column(Boolean, default=True)
    last_reviewed_at = Column(DateTime(timezone=True))
    next_review_due = Column(DateTime(timezone=True))
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class DataBreach(Base):
    """
    Data breach incident tracking for GDPR Article 33-34 compliance.
    Manages breach notification and response procedures.
    """
    __tablename__ = "data_breaches"

    id = Column(Integer, primary_key=True, index=True)
    
    # Breach Identification
    breach_id = Column(String(50), unique=True, nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    
    # Breach Details
    breach_type = Column(String(50), nullable=False)  # confidentiality, integrity, availability
    severity = Column(String(20), nullable=False, index=True)  # low, medium, high, critical
    
    # Affected Data
    data_categories_affected = Column(JSON, nullable=False)
    estimated_affected_subjects = Column(Integer)
    confirmed_affected_subjects = Column(Integer)
    
    # Timeline
    discovered_at = Column(DateTime(timezone=True), nullable=False)
    occurred_at = Column(DateTime(timezone=True))  # Estimated occurrence time
    contained_at = Column(DateTime(timezone=True))
    resolved_at = Column(DateTime(timezone=True))
    
    # Risk Assessment
    likelihood_of_harm = Column(String(20))  # low, medium, high
    potential_consequences = Column(Text)
    risk_mitigation_measures = Column(Text)
    
    # Notifications
    authority_notification_required = Column(Boolean, default=False)
    authority_notified_at = Column(DateTime(timezone=True))
    authority_reference = Column(String(100))
    
    subject_notification_required = Column(Boolean, default=False)
    subjects_notified_at = Column(DateTime(timezone=True))
    notification_method = Column(String(50))
    
    # Response and Investigation
    incident_response_team = Column(JSON)  # Team members involved
    investigation_notes = Column(Text)
    root_cause = Column(Text)
    corrective_actions = Column(JSON)
    
    # Status
    status = Column(String(50), default="open", nullable=False, index=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class PrivacyImpactAssessment(Base):
    """
    Privacy Impact Assessments (PIA/DPIA) as required by GDPR Article 35.
    Systematic assessment of privacy risks for high-risk processing.
    """
    __tablename__ = "privacy_impact_assessments"

    id = Column(Integer, primary_key=True, index=True)
    
    # Assessment Identification
    title = Column(String(200), nullable=False)
    assessment_id = Column(String(50), unique=True, nullable=False, index=True)
    
    # Scope
    processing_activity_id = Column(Integer, ForeignKey("data_processing_activities.id"))
    description = Column(Text, nullable=False)
    necessity_justification = Column(Text, nullable=False)
    
    # Risk Assessment
    privacy_risks = Column(JSON, nullable=False)  # Identified privacy risks
    risk_likelihood = Column(JSON)  # Likelihood scores for each risk
    risk_impact = Column(JSON)  # Impact scores for each risk
    overall_risk_level = Column(String(20), index=True)  # low, medium, high
    
    # Mitigation Measures
    mitigation_measures = Column(JSON, nullable=False)
    residual_risks = Column(JSON)
    
    # Consultation
    stakeholders_consulted = Column(JSON)
    dpo_consulted = Column(Boolean, default=False)
    dpo_opinion = Column(Text)
    
    # Authority Consultation
    authority_consultation_required = Column(Boolean, default=False)
    authority_consulted_at = Column(DateTime(timezone=True))
    authority_opinion = Column(Text)
    
    # Status and Review
    status = Column(String(50), default="draft", nullable=False, index=True)
    approved_by = Column(Integer, ForeignKey("users.id"))
    approved_at = Column(DateTime(timezone=True))
    
    next_review_date = Column(DateTime(timezone=True))
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    processing_activity = relationship("DataProcessingActivity")
    approver = relationship("User")





