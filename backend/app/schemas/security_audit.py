"""
Security Audit Schemas

Pydantic schemas for security events, login attempts, audit trails,
and compliance logging.
"""
from pydantic import BaseModel, Field, validator, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models.security_audit import SecurityEventType, AuditEventType, RiskLevel


# Security Event schemas
class SecurityEventBase(BaseModel):
    event_type: SecurityEventType
    user_id: Optional[int] = None
    session_id: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    country_code: Optional[str] = None
    city: Optional[str] = None
    device_type: Optional[str] = None
    browser: Optional[str] = None
    os: Optional[str] = None
    risk_level: Optional[RiskLevel] = RiskLevel.low
    is_suspicious: Optional[bool] = False
    threat_indicators: Optional[List[str]] = []
    event_data: Optional[Dict[str, Any]] = {}
    error_message: Optional[str] = None
    success: Optional[bool] = True
    blocked: Optional[bool] = False
    requires_action: Optional[bool] = False


class SecurityEvent(SecurityEventBase):
    id: int
    event_id: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Login Attempt schemas
class LoginAttemptBase(BaseModel):
    email: str = Field(..., min_length=1)
    ip_address: str = Field(..., min_length=1)
    user_agent: Optional[str] = None
    success: bool
    failure_reason: Optional[str] = None
    session_id: Optional[str] = None


class LoginAttemptCreate(LoginAttemptBase):
    user_id: Optional[int] = None


class LoginAttempt(LoginAttemptBase):
    id: int
    user_id: Optional[int]
    country_code: Optional[str]
    city: Optional[str]
    is_brute_force: bool
    is_credential_stuffing: bool
    is_bot_detected: bool
    response_time_ms: Optional[int]
    rate_limited: bool
    captcha_required: bool
    captcha_solved: Optional[bool]
    session_duration_minutes: Optional[int]
    attempted_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Account Lockout schemas
class AccountLockoutBase(BaseModel):
    reason: str
    lockout_duration_minutes: int
    is_permanent: Optional[bool] = False


class AccountLockout(AccountLockoutBase):
    id: int
    lockout_id: str
    user_id: int
    triggered_by_ip: Optional[str]
    failed_attempts_count: int
    is_active: bool
    locked_at: datetime
    expires_at: Optional[datetime]
    unlocked_at: Optional[datetime]
    unlocked_by_id: Optional[int]
    unlock_reason: Optional[str]

    model_config = ConfigDict(from_attributes=True)


# Password History schemas
class PasswordHistoryBase(BaseModel):
    change_reason: Optional[str] = "user_request"
    is_temporary: Optional[bool] = False
    strength_score: Optional[int] = Field(None, ge=0, le=100)


class PasswordHistory(PasswordHistoryBase):
    id: int
    user_id: int
    changed_by_ip: Optional[str]
    was_compromised: bool
    created_at: datetime
    expires_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)


# Audit Trail schemas
class AuditTrailBase(BaseModel):
    event_type: AuditEventType
    category: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    project_id: Optional[int] = None
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    before_state: Optional[Dict[str, Any]] = None
    after_state: Optional[Dict[str, Any]] = None
    event_data: Optional[Dict[str, Any]] = {}
    data_sensitivity: Optional[str] = "internal"
    business_impact: Optional[str] = "low"
    compliance_relevant: Optional[bool] = False


class AuditTrailCreate(AuditTrailBase):
    user_id: int
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None


class AuditTrail(AuditTrailBase):
    id: int
    audit_id: str
    user_id: int
    session_id: Optional[str]
    api_key_id: Optional[str]
    ip_address: Optional[str]
    user_agent: Optional[str]
    request_path: Optional[str]
    request_method: Optional[str]
    success: bool
    error_message: Optional[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Security Alert schemas
class SecurityAlertBase(BaseModel):
    alert_type: str
    severity: RiskLevel
    title: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    source_ip: Optional[str] = None
    event_count: Optional[int] = 1
    time_window_minutes: Optional[int] = None
    detection_rule: Optional[str] = None
    confidence_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    false_positive_likelihood: Optional[float] = Field(None, ge=0.0, le=1.0)


class SecurityAlertCreate(SecurityAlertBase):
    user_id: Optional[int] = None
    project_id: Optional[int] = None


class SecurityAlertUpdate(BaseModel):
    status: Optional[str] = None
    assigned_to_id: Optional[int] = None
    resolution_notes: Optional[str] = None
    auto_actions_taken: Optional[List[str]] = None
    manual_actions_required: Optional[List[str]] = None


class SecurityAlert(SecurityAlertBase):
    id: int
    alert_id: str
    user_id: Optional[int]
    project_id: Optional[int]
    status: str
    assigned_to_id: Optional[int]
    resolution_notes: Optional[str]
    auto_actions_taken: List[str]
    manual_actions_required: List[str]
    first_detected_at: datetime
    last_updated_at: Optional[datetime]
    resolved_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)


# Compliance Log schemas
class ComplianceLogBase(BaseModel):
    regulation: str = Field(..., min_length=1)
    requirement: str = Field(..., min_length=1)
    event_type: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    data_subject_email: Optional[str] = None
    processing_purpose: Optional[str] = None
    legal_basis: Optional[str] = None
    data_categories: Optional[List[str]] = []
    retention_period_days: Optional[int] = Field(None, gt=0)
    consent_given: Optional[bool] = None
    consent_withdrawn: Optional[bool] = None
    consent_method: Optional[str] = None
    transfer_country: Optional[str] = None
    transfer_safeguards: Optional[str] = None


class ComplianceLogCreate(ComplianceLogBase):
    data_subject_id: Optional[int] = None


class ComplianceLog(ComplianceLogBase):
    id: int
    log_id: str
    data_subject_id: Optional[int]
    scheduled_deletion_date: Optional[datetime]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Request/Response schemas
class LoginSecurityCheck(BaseModel):
    email: str
    ip_address: str
    user_agent: Optional[str] = None


class LoginSecurityResponse(BaseModel):
    is_allowed: bool
    is_locked: bool
    lockout_expires_at: Optional[datetime]
    risk_level: RiskLevel
    threats_detected: List[str]
    requires_captcha: bool
    requires_2fa: bool
    warning_message: Optional[str]


class SecurityDashboard(BaseModel):
    total_events_24h: int
    failed_logins_24h: int
    locked_accounts: int
    active_alerts: int
    high_risk_events: int
    recent_events: List[SecurityEvent]
    top_threat_ips: List[Dict[str, Any]]
    alert_summary: Dict[str, int]


class AuditReport(BaseModel):
    total_events: int
    events_by_type: Dict[str, int]
    events_by_user: Dict[str, int]
    compliance_events: int
    high_impact_events: int
    recent_events: List[AuditTrail]
    date_range: Dict[str, datetime]


class SecurityMetrics(BaseModel):
    login_success_rate: float
    average_lockout_duration: float
    brute_force_attempts: int
    unique_threat_ips: int
    alerts_resolved_24h: int
    compliance_events_30d: int
    password_changes_30d: int
    suspicious_activities: int


# Bulk operation schemas
class BulkSecurityAction(BaseModel):
    action: str = Field(..., pattern="^(unlock_account|resolve_alert|block_ip)$")
    target_ids: List[int] = Field(..., min_items=1)
    reason: Optional[str] = None
    notes: Optional[str] = None


class BulkSecurityResponse(BaseModel):
    action: str
    successful_count: int
    failed_count: int
    errors: List[Dict[str, Any]]
    processed_ids: List[int]


# Export schemas
class SecurityDataExport(BaseModel):
    export_type: str = Field(..., pattern="^(security_events|audit_trail|compliance_logs)$")
    date_from: datetime
    date_to: datetime
    user_id: Optional[int] = None
    project_id: Optional[int] = None
    include_sensitive_data: Optional[bool] = False
    format: Optional[str] = Field("json", pattern="^(json|csv|xml)$")


class SecurityDataExportResponse(BaseModel):
    export_id: str
    status: str
    file_url: Optional[str]
    record_count: int
    file_size_bytes: int
    expires_at: datetime
    created_at: datetime




