"""
Security Audit Models

Enhanced security tracking including failed login attempts, account lockouts,
password changes, and comprehensive audit trails for sensitive operations.
"""
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, JSON, Float, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from sqlalchemy.types import TypeDecorator
from datetime import datetime, timedelta
from enum import Enum
import uuid

from app.db.base import Base

# Cross-dialect types for PostgreSQL-only types when running on SQLite in tests
class INETType(TypeDecorator):
    """Cross-dialect IP address type.

    - On PostgreSQL, uses native INET
    - On SQLite/others, stores as VARCHAR(45)
    """
    impl = String
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            from sqlalchemy.dialects.postgresql import INET as PG_INET

            return dialect.type_descriptor(PG_INET())
        # max length 45 covers IPv6 text representation
        return dialect.type_descriptor(String(45))


class StringArray(TypeDecorator):
    """Cross-dialect array of strings.

    - On PostgreSQL, uses ARRAY(String)
    - On SQLite/others, stores as JSON array
    """
    impl = JSON
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            from sqlalchemy.dialects.postgresql import ARRAY as PG_ARRAY

            return dialect.type_descriptor(PG_ARRAY(String))
        return dialect.type_descriptor(JSON)


class SecurityEventType(str, Enum):
    """Types of security events to track."""
    login_success = "login_success"
    login_failed = "login_failed"
    login_blocked = "login_blocked"
    password_changed = "password_changed"
    password_reset_requested = "password_reset_requested"
    password_reset_completed = "password_reset_completed"
    account_locked = "account_locked"
    account_unlocked = "account_unlocked"
    email_changed = "email_changed"
    profile_updated = "profile_updated"
    api_key_created = "api_key_created"
    api_key_revoked = "api_key_revoked"
    two_factor_enabled = "two_factor_enabled"
    two_factor_disabled = "two_factor_disabled"
    suspicious_activity = "suspicious_activity"
    data_export = "data_export"
    data_deletion = "data_deletion"
    permission_changed = "permission_changed"


class AuditEventType(str, Enum):
    """Types of audit events for sensitive operations."""
    project_created = "project_created"
    project_deleted = "project_deleted"
    project_shared = "project_shared"
    scan_started = "scan_started"
    scan_completed = "scan_completed"
    scan_cancelled = "scan_cancelled"
    credit_purchased = "credit_purchased"
    credit_consumed = "credit_consumed"
    credit_refunded = "credit_refunded"
    data_exported = "data_exported"
    data_imported = "data_imported"
    settings_changed = "settings_changed"
    integration_connected = "integration_connected"
    integration_disconnected = "integration_disconnected"
    billing_updated = "billing_updated"
    subscription_changed = "subscription_changed"


class RiskLevel(str, Enum):
    """Risk levels for security events."""
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class SecurityEvent(Base):
    """
    Security events tracking authentication, authorization,
    and security-related activities.
    """
    __tablename__ = "security_events"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(String, unique=True, index=True, default=lambda: str(uuid.uuid4()))
    
    # Event details
    event_type = Column(String, nullable=False, index=True)  # SecurityEventType enum
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    session_id = Column(String, nullable=True, index=True)
    
    # Request context
    ip_address = Column(INETType(), nullable=True, index=True)
    user_agent = Column(Text, nullable=True)
    request_path = Column(String, nullable=True)
    request_method = Column(String, nullable=True)
    
    # Geographic and device info
    country_code = Column(String(2), nullable=True)
    city = Column(String, nullable=True)
    device_type = Column(String, nullable=True)  # desktop, mobile, tablet, api
    browser = Column(String, nullable=True)
    os = Column(String, nullable=True)
    
    # Security assessment
    risk_level = Column(String, default=RiskLevel.low, index=True)
    is_suspicious = Column(Boolean, default=False, index=True)
    threat_indicators = Column(StringArray(), default=list)
    
    # Event data
    event_data = Column(JSON, default={})
    error_message = Column(Text, nullable=True)
    
    # Outcome
    success = Column(Boolean, default=True, index=True)
    blocked = Column(Boolean, default=False, index=True)
    requires_action = Column(Boolean, default=False, index=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Relationships
    user = relationship("User", backref="security_events")
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_security_events_user_time', 'user_id', 'created_at'),
        Index('idx_security_events_type_time', 'event_type', 'created_at'),
        Index('idx_security_events_ip_time', 'ip_address', 'created_at'),
        Index('idx_security_events_risk', 'risk_level', 'is_suspicious'),
        Index('idx_security_events_blocked', 'blocked', 'requires_action'),
    )


class LoginAttempt(Base):
    """
    Detailed tracking of login attempts for security analysis
    and account lockout management.
    """
    __tablename__ = "login_attempts"

    id = Column(Integer, primary_key=True, index=True)
    
    # User identification
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    email = Column(String, nullable=False, index=True)  # Store even for non-existent users
    
    # Attempt details
    ip_address = Column(INETType(), nullable=False, index=True)
    user_agent = Column(Text, nullable=True)
    
    # Geographic info
    country_code = Column(String(2), nullable=True)
    city = Column(String, nullable=True)
    
    # Attempt outcome
    success = Column(Boolean, nullable=False, index=True)
    failure_reason = Column(String, nullable=True)  # invalid_password, account_locked, etc.
    
    # Security flags
    is_brute_force = Column(Boolean, default=False, index=True)
    is_credential_stuffing = Column(Boolean, default=False, index=True)
    is_bot_detected = Column(Boolean, default=False, index=True)
    
    # Response details
    response_time_ms = Column(Integer, nullable=True)
    rate_limited = Column(Boolean, default=False)
    captcha_required = Column(Boolean, default=False)
    captcha_solved = Column(Boolean, nullable=True)
    
    # Session info (for successful logins)
    session_id = Column(String, nullable=True, index=True)
    session_duration_minutes = Column(Integer, nullable=True)
    
    # Timestamps
    attempted_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Relationships
    user = relationship("User", backref="login_attempts")
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_login_attempts_email_time', 'email', 'attempted_at'),
        Index('idx_login_attempts_ip_time', 'ip_address', 'attempted_at'),
        Index('idx_login_attempts_user_success', 'user_id', 'success'),
        Index('idx_login_attempts_brute_force', 'is_brute_force', 'attempted_at'),
        Index('idx_login_attempts_success_time', 'success', 'attempted_at'),
    )


class AccountLockout(Base):
    """
    Account lockout tracking and management.
    """
    __tablename__ = "account_lockouts"

    id = Column(Integer, primary_key=True, index=True)
    lockout_id = Column(String, unique=True, index=True, default=lambda: str(uuid.uuid4()))
    
    # User and trigger
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    triggered_by_ip = Column(INETType(), nullable=True)
    
    # Lockout details
    reason = Column(String, nullable=False)  # failed_logins, suspicious_activity, manual
    failed_attempts_count = Column(Integer, default=0)
    lockout_duration_minutes = Column(Integer, nullable=False)
    
    # Status
    is_active = Column(Boolean, default=True, index=True)
    is_permanent = Column(Boolean, default=False)
    
    # Timestamps
    locked_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    expires_at = Column(DateTime(timezone=True), nullable=True, index=True)
    unlocked_at = Column(DateTime(timezone=True), nullable=True)
    
    # Unlock details
    unlocked_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    unlock_reason = Column(String, nullable=True)
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id], backref="lockouts")
    unlocked_by = relationship("User", foreign_keys=[unlocked_by_id])
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_lockouts_user_active', 'user_id', 'is_active'),
        Index('idx_lockouts_expires', 'expires_at'),
        Index('idx_lockouts_locked_time', 'locked_at'),
    )


class PasswordHistory(Base):
    """
    Password change history for security compliance
    and preventing password reuse.
    """
    __tablename__ = "password_history"

    id = Column(Integer, primary_key=True, index=True)
    
    # User reference
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Password details (hashed)
    password_hash = Column(String, nullable=False)
    salt = Column(String, nullable=True)
    hash_algorithm = Column(String, default="bcrypt")
    
    # Change context
    changed_by_ip = Column(INETType(), nullable=True)
    change_reason = Column(String, nullable=True)  # user_request, forced_reset, security_policy
    is_temporary = Column(Boolean, default=False)
    
    # Security flags
    was_compromised = Column(Boolean, default=False)
    strength_score = Column(Integer, nullable=True)  # 0-100
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    user = relationship("User", backref="password_history")
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_password_history_user_time', 'user_id', 'created_at'),
        Index('idx_password_history_hash', 'password_hash'),
        Index('idx_password_history_expires', 'expires_at'),
    )


class AuditTrail(Base):
    """
    Comprehensive audit trail for sensitive business operations
    and data access patterns.
    """
    __tablename__ = "audit_trails"

    id = Column(Integer, primary_key=True, index=True)
    audit_id = Column(String, unique=True, index=True, default=lambda: str(uuid.uuid4()))
    
    # Event classification
    event_type = Column(String, nullable=False, index=True)  # AuditEventType enum
    category = Column(String, nullable=False, index=True)  # auth, data, billing, admin
    
    # Actor information
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    session_id = Column(String, nullable=True, index=True)
    api_key_id = Column(String, nullable=True, index=True)
    
    # Target resources
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    resource_type = Column(String, nullable=True)  # scan, credit, project, user
    resource_id = Column(String, nullable=True, index=True)
    
    # Request context
    ip_address = Column(INETType(), nullable=True)
    user_agent = Column(Text, nullable=True)
    request_path = Column(String, nullable=True)
    request_method = Column(String, nullable=True)
    
    # Event details
    description = Column(Text, nullable=False)
    before_state = Column(JSON, nullable=True)  # State before change
    after_state = Column(JSON, nullable=True)   # State after change
    event_data = Column(JSON, default={})       # Additional event data
    
    # Impact assessment
    data_sensitivity = Column(String, default="internal")  # public, internal, confidential, restricted
    business_impact = Column(String, default="low")        # low, medium, high, critical
    compliance_relevant = Column(Boolean, default=False, index=True)
    
    # Outcome
    success = Column(Boolean, default=True, index=True)
    error_message = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Relationships
    user = relationship("User", backref="audit_trails")
    project = relationship("Project", backref="audit_trails")
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_audit_trails_user_time', 'user_id', 'created_at'),
        Index('idx_audit_trails_project_time', 'project_id', 'created_at'),
        Index('idx_audit_trails_type_time', 'event_type', 'created_at'),
        Index('idx_audit_trails_category_time', 'category', 'created_at'),
        Index('idx_audit_trails_resource', 'resource_type', 'resource_id'),
        Index('idx_audit_trails_compliance', 'compliance_relevant', 'data_sensitivity'),
        Index('idx_audit_trails_impact', 'business_impact', 'success'),
    )


class SecurityAlert(Base):
    """
    Security alerts for suspicious activities and policy violations.
    """
    __tablename__ = "security_alerts"

    id = Column(Integer, primary_key=True, index=True)
    alert_id = Column(String, unique=True, index=True, default=lambda: str(uuid.uuid4()))
    
    # Alert classification
    alert_type = Column(String, nullable=False, index=True)  # brute_force, unusual_location, etc.
    severity = Column(String, nullable=False, index=True)    # RiskLevel enum
    
    # Target information
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    
    # Alert details
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    
    # Context data
    source_ip = Column(INETType(), nullable=True)
    event_count = Column(Integer, default=1)
    time_window_minutes = Column(Integer, nullable=True)
    
    # Detection details
    detection_rule = Column(String, nullable=True)
    confidence_score = Column(Float, nullable=True)  # 0.0 to 1.0
    false_positive_likelihood = Column(Float, nullable=True)
    
    # Response tracking
    status = Column(String, default="open", index=True)  # open, investigating, resolved, false_positive
    assigned_to_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    resolution_notes = Column(Text, nullable=True)
    
    # Actions taken
    auto_actions_taken = Column(StringArray(), default=list)  # account_locked, ip_blocked, etc.
    manual_actions_required = Column(StringArray(), default=list)
    
    # Timestamps
    first_detected_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    last_updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id], backref="security_alerts")
    project = relationship("Project", backref="security_alerts")
    assigned_to = relationship("User", foreign_keys=[assigned_to_id])
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_security_alerts_user_severity', 'user_id', 'severity'),
        Index('idx_security_alerts_status_time', 'status', 'first_detected_at'),
        Index('idx_security_alerts_type_severity', 'alert_type', 'severity'),
        Index('idx_security_alerts_assigned', 'assigned_to_id', 'status'),
    )


class ComplianceLog(Base):
    """
    Compliance-specific logging for regulatory requirements
    (GDPR, SOX, HIPAA, etc.).
    """
    __tablename__ = "compliance_logs"

    id = Column(Integer, primary_key=True, index=True)
    log_id = Column(String, unique=True, index=True, default=lambda: str(uuid.uuid4()))
    
    # Compliance framework
    regulation = Column(String, nullable=False, index=True)  # GDPR, SOX, HIPAA, etc.
    requirement = Column(String, nullable=False)  # Article 30, Section 404, etc.
    
    # Event details
    event_type = Column(String, nullable=False, index=True)
    description = Column(Text, nullable=False)
    
    # Data subject (for GDPR)
    data_subject_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    data_subject_email = Column(String, nullable=True)
    
    # Processing details
    processing_purpose = Column(String, nullable=True)
    legal_basis = Column(String, nullable=True)
    data_categories = Column(StringArray(), default=list)
    
    # Retention and deletion
    retention_period_days = Column(Integer, nullable=True)
    scheduled_deletion_date = Column(DateTime(timezone=True), nullable=True)
    
    # Consent tracking (GDPR)
    consent_given = Column(Boolean, nullable=True)
    consent_withdrawn = Column(Boolean, nullable=True)
    consent_method = Column(String, nullable=True)
    
    # Cross-border transfers
    transfer_country = Column(String, nullable=True)
    transfer_safeguards = Column(String, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Relationships
    data_subject = relationship("User", backref="compliance_logs")
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_compliance_logs_regulation_time', 'regulation', 'created_at'),
        Index('idx_compliance_logs_subject_time', 'data_subject_id', 'created_at'),
        Index('idx_compliance_logs_event_type', 'event_type', 'created_at'),
        Index('idx_compliance_logs_deletion', 'scheduled_deletion_date'),
    )





