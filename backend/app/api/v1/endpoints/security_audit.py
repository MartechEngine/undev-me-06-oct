"""
Security Audit API Endpoints

Comprehensive API for security monitoring, failed login tracking,
account lockouts, and audit trail management.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.api.deps import get_db, get_current_user, get_current_admin_user
from app.models.user import User
from app.models.security_audit import SecurityEvent, LoginAttempt, AccountLockout, AuditTrail, SecurityAlert
from app.schemas.security_audit import (
    SecurityEvent as SecurityEventSchema,
    LoginAttempt as LoginAttemptSchema,
    LoginAttemptCreate,
    AccountLockout as AccountLockoutSchema,
    AuditTrail as AuditTrailSchema,
    AuditTrailCreate,
    SecurityAlert as SecurityAlertSchema,
    SecurityAlertUpdate,
    LoginSecurityCheck,
    LoginSecurityResponse,
    SecurityDashboard,
    AuditReport,
    SecurityMetrics,
    BulkSecurityAction,
    BulkSecurityResponse
)
from app.services.security_audit_service import SecurityAuditService
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


def get_client_ip(request: Request) -> str:
    """Extract client IP address from request."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host


# Login Security Endpoints

@router.post("/auth/login-check", response_model=LoginSecurityResponse)
def check_login_security(
    security_check: LoginSecurityCheck,
    request: Request,
    db: Session = Depends(get_db)
):
    """Check if login attempt should be allowed based on security policies."""
    
    service = SecurityAuditService(db)
    
    # Get user if exists
    user = db.query(User).filter(User.email == security_check.email).first()
    user_id = user.id if user else None
    
    # Check account lockout
    is_locked, lockout = service.is_account_locked(user_id) if user_id else (False, None)
    
    # Analyze threat level
    threat_analysis = {}
    if user_id:
        threat_analysis = service.threat_detector.analyze_login_attempt(
            user_id, security_check.ip_address, security_check.user_agent
        )
    
    # Determine if captcha or 2FA required
    requires_captcha = threat_analysis.get("is_suspicious", False)
    requires_2fa = is_locked or threat_analysis.get("risk_level") == "high"
    
    warning_message = None
    if is_locked:
        warning_message = f"Account is locked until {lockout.expires_at}" if lockout.expires_at else "Account is permanently locked"
    elif threat_analysis.get("is_suspicious"):
        warning_message = "Suspicious activity detected. Additional verification required."
    
    return LoginSecurityResponse(
        is_allowed=not is_locked,
        is_locked=is_locked,
        lockout_expires_at=lockout.expires_at if lockout else None,
        risk_level=threat_analysis.get("risk_level", "low"),
        threats_detected=threat_analysis.get("threats", []),
        requires_captcha=requires_captcha,
        requires_2fa=requires_2fa,
        warning_message=warning_message
    )


@router.post("/auth/record-login", response_model=LoginAttemptSchema)
def record_login_attempt(
    login_data: LoginAttemptCreate,
    request: Request,
    db: Session = Depends(get_db)
):
    """Record a login attempt for security tracking."""
    
    service = SecurityAuditService(db)
    ip_address = get_client_ip(request)
    
    attempt = service.record_login_attempt(
        email=login_data.email,
        ip_address=ip_address,
        user_agent=login_data.user_agent,
        success=login_data.success,
        user_id=login_data.user_id,
        failure_reason=login_data.failure_reason,
        session_id=login_data.session_id
    )
    
    return attempt


# Account Management Endpoints

@router.get("/admin/accounts/locked", response_model=List[AccountLockoutSchema])
def list_locked_accounts(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    is_active: Optional[bool] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """List locked accounts (admin only)."""
    
    query = db.query(AccountLockout)
    
    if is_active is not None:
        query = query.filter(AccountLockout.is_active == is_active)
    
    lockouts = query.order_by(AccountLockout.locked_at.desc()).offset(skip).limit(limit).all()
    
    return lockouts


@router.post("/admin/accounts/{user_id}/unlock")
def unlock_user_account(
    user_id: int,
    reason: str = Query("manual_unlock"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """Unlock a user account (admin only)."""
    
    service = SecurityAuditService(db)
    
    # Check if user exists
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Check if account is locked
    is_locked, lockout = service.is_account_locked(user_id)
    if not is_locked:
        raise HTTPException(status_code=400, detail="Account is not locked")
    
    service.unlock_account(user_id, current_user.id, reason)
    
    logger.info(f"Admin {current_user.id} unlocked account {user_id}")
    
    return {"message": "Account unlocked successfully"}


# Login History Endpoints

@router.get("/users/{user_id}/login-history", response_model=List[LoginAttemptSchema])
def get_user_login_history(
    user_id: int,
    days: int = Query(30, ge=1, le=365),
    success_only: Optional[bool] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get login history for a user."""
    
    # Users can only see their own history, admins can see any
    if user_id != current_user.id and not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Access denied")
    
    service = SecurityAuditService(db)
    attempts = service.get_user_login_history(user_id, days)
    
    if success_only is not None:
        attempts = [a for a in attempts if a.success == success_only]
    
    return attempts


@router.get("/users/me/login-history", response_model=List[LoginAttemptSchema])
def get_my_login_history(
    days: int = Query(30, ge=1, le=90),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get current user's login history."""
    
    service = SecurityAuditService(db)
    return service.get_user_login_history(current_user.id, days)


# Security Events Endpoints

@router.get("/admin/security/events", response_model=List[SecurityEventSchema])
def list_security_events(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    event_type: Optional[str] = Query(None),
    risk_level: Optional[str] = Query(None),
    is_suspicious: Optional[bool] = Query(None),
    user_id: Optional[int] = Query(None),
    days: int = Query(7, ge=1, le=90),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """List security events (admin only)."""
    
    query = db.query(SecurityEvent).filter(
        SecurityEvent.created_at >= datetime.utcnow() - timedelta(days=days)
    )
    
    if event_type:
        query = query.filter(SecurityEvent.event_type == event_type)
    if risk_level:
        query = query.filter(SecurityEvent.risk_level == risk_level)
    if is_suspicious is not None:
        query = query.filter(SecurityEvent.is_suspicious == is_suspicious)
    if user_id:
        query = query.filter(SecurityEvent.user_id == user_id)
    
    events = query.order_by(SecurityEvent.created_at.desc()).offset(skip).limit(limit).all()
    
    return events


# Security Alerts Endpoints

@router.get("/admin/security/alerts", response_model=List[SecurityAlertSchema])
def list_security_alerts(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    status: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    user_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """List security alerts (admin only)."""
    
    service = SecurityAuditService(db)
    alerts = service.get_security_alerts(user_id, status, severity, limit)
    
    return alerts[skip:skip+limit]


@router.put("/admin/security/alerts/{alert_id}", response_model=SecurityAlertSchema)
def update_security_alert(
    alert_id: str,
    alert_update: SecurityAlertUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """Update a security alert (admin only)."""
    
    alert = db.query(SecurityAlert).filter(SecurityAlert.alert_id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Security alert not found")
    
    # Update fields
    for field, value in alert_update.dict(exclude_unset=True).items():
        setattr(alert, field, value)
    
    if alert_update.status == "resolved":
        alert.resolved_at = datetime.utcnow()
    
    alert.last_updated_at = datetime.utcnow()
    db.commit()
    db.refresh(alert)
    
    logger.info(f"Admin {current_user.id} updated security alert {alert_id}")
    
    return alert


# Audit Trail Endpoints

@router.post("/audit/record", response_model=AuditTrailSchema)
def record_audit_event(
    audit_data: AuditTrailCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Record an audit trail event."""
    
    service = SecurityAuditService(db)
    ip_address = get_client_ip(request)
    user_agent = request.headers.get("User-Agent")
    
    audit_entry = service.record_audit_event(
        event_type=audit_data.event_type,
        user_id=current_user.id,
        description=audit_data.description,
        category=audit_data.category,
        project_id=audit_data.project_id,
        resource_type=audit_data.resource_type,
        resource_id=audit_data.resource_id,
        before_state=audit_data.before_state,
        after_state=audit_data.after_state,
        ip_address=ip_address,
        user_agent=user_agent,
        data_sensitivity=audit_data.data_sensitivity,
        business_impact=audit_data.business_impact,
        compliance_relevant=audit_data.compliance_relevant,
        **audit_data.event_data
    )
    
    return audit_entry


@router.get("/admin/audit/trail", response_model=List[AuditTrailSchema])
def get_audit_trail(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    user_id: Optional[int] = Query(None),
    project_id: Optional[int] = Query(None),
    event_type: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """Get audit trail (admin only)."""
    
    service = SecurityAuditService(db)
    audit_entries = service.get_audit_trail(user_id, project_id, event_type, days, limit + skip)
    
    return audit_entries[skip:skip+limit]


@router.get("/users/me/audit/trail", response_model=List[AuditTrailSchema])
def get_my_audit_trail(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    project_id: Optional[int] = Query(None),
    event_type: Optional[str] = Query(None),
    days: int = Query(30, ge=1, le=90),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get current user's audit trail."""
    
    service = SecurityAuditService(db)
    audit_entries = service.get_audit_trail(current_user.id, project_id, event_type, days, limit + skip)
    
    return audit_entries[skip:skip+limit]


# Dashboard and Analytics Endpoints

@router.get("/admin/security/dashboard", response_model=SecurityDashboard)
def get_security_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """Get security dashboard data (admin only)."""
    
    now = datetime.utcnow()
    day_ago = now - timedelta(days=1)
    
    # Count events in last 24 hours
    total_events = db.query(SecurityEvent).filter(
        SecurityEvent.created_at >= day_ago
    ).count()
    
    failed_logins = db.query(LoginAttempt).filter(
        LoginAttempt.attempted_at >= day_ago,
        LoginAttempt.success == False
    ).count()
    
    locked_accounts = db.query(AccountLockout).filter(
        AccountLockout.is_active == True
    ).count()
    
    active_alerts = db.query(SecurityAlert).filter(
        SecurityAlert.status.in_(["open", "investigating"])
    ).count()
    
    high_risk_events = db.query(SecurityEvent).filter(
        SecurityEvent.created_at >= day_ago,
        SecurityEvent.risk_level.in_(["high", "critical"])
    ).count()
    
    # Recent events
    recent_events = db.query(SecurityEvent).filter(
        SecurityEvent.created_at >= day_ago
    ).order_by(SecurityEvent.created_at.desc()).limit(10).all()
    
    # Top threat IPs
    from sqlalchemy import func
    top_ips = db.query(
        LoginAttempt.ip_address,
        func.count(LoginAttempt.id).label('attempt_count')
    ).filter(
        LoginAttempt.attempted_at >= day_ago,
        LoginAttempt.success == False
    ).group_by(LoginAttempt.ip_address).order_by(
        func.count(LoginAttempt.id).desc()
    ).limit(5).all()
    
    top_threat_ips = [{"ip": ip, "attempts": count} for ip, count in top_ips]
    
    # Alert summary
    alert_counts = db.query(
        SecurityAlert.severity,
        func.count(SecurityAlert.id).label('count')
    ).filter(
        SecurityAlert.status.in_(["open", "investigating"])
    ).group_by(SecurityAlert.severity).all()
    
    alert_summary = {severity: count for severity, count in alert_counts}
    
    return SecurityDashboard(
        total_events_24h=total_events,
        failed_logins_24h=failed_logins,
        locked_accounts=locked_accounts,
        active_alerts=active_alerts,
        high_risk_events=high_risk_events,
        recent_events=recent_events,
        top_threat_ips=top_threat_ips,
        alert_summary=alert_summary
    )


@router.get("/admin/security/metrics", response_model=SecurityMetrics)
def get_security_metrics(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """Get security metrics (admin only)."""
    
    now = datetime.utcnow()
    period_start = now - timedelta(days=days)
    
    # Login success rate
    total_logins = db.query(LoginAttempt).filter(
        LoginAttempt.attempted_at >= period_start
    ).count()
    
    successful_logins = db.query(LoginAttempt).filter(
        LoginAttempt.attempted_at >= period_start,
        LoginAttempt.success == True
    ).count()
    
    login_success_rate = (successful_logins / max(total_logins, 1)) * 100
    
    # Average lockout duration
    lockouts = db.query(AccountLockout).filter(
        AccountLockout.locked_at >= period_start,
        AccountLockout.unlocked_at.isnot(None)
    ).all()
    
    if lockouts:
        total_duration = sum((l.unlocked_at - l.locked_at).total_seconds() / 60 for l in lockouts)
        avg_lockout_duration = total_duration / len(lockouts)
    else:
        avg_lockout_duration = 0
    
    # Other metrics
    brute_force_attempts = db.query(LoginAttempt).filter(
        LoginAttempt.attempted_at >= period_start,
        LoginAttempt.is_brute_force == True
    ).count()
    
    unique_threat_ips = db.query(LoginAttempt.ip_address).filter(
        LoginAttempt.attempted_at >= period_start,
        LoginAttempt.success == False
    ).distinct().count()
    
    alerts_resolved_24h = db.query(SecurityAlert).filter(
        SecurityAlert.resolved_at >= now - timedelta(days=1)
    ).count()
    
    compliance_events_30d = db.query(AuditTrail).filter(
        AuditTrail.created_at >= now - timedelta(days=30),
        AuditTrail.compliance_relevant == True
    ).count()
    
    password_changes_30d = db.query(SecurityEvent).filter(
        SecurityEvent.created_at >= now - timedelta(days=30),
        SecurityEvent.event_type == "password_changed"
    ).count()
    
    suspicious_activities = db.query(SecurityEvent).filter(
        SecurityEvent.created_at >= period_start,
        SecurityEvent.is_suspicious == True
    ).count()
    
    return SecurityMetrics(
        login_success_rate=round(login_success_rate, 2),
        average_lockout_duration=round(avg_lockout_duration, 2),
        brute_force_attempts=brute_force_attempts,
        unique_threat_ips=unique_threat_ips,
        alerts_resolved_24h=alerts_resolved_24h,
        compliance_events_30d=compliance_events_30d,
        password_changes_30d=password_changes_30d,
        suspicious_activities=suspicious_activities
    )


# Bulk Operations

@router.post("/admin/security/bulk-action", response_model=BulkSecurityResponse)
def perform_bulk_security_action(
    bulk_action: BulkSecurityAction,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """Perform bulk security actions (admin only)."""
    
    service = SecurityAuditService(db)
    successful_count = 0
    failed_count = 0
    errors = []
    processed_ids = []
    
    for target_id in bulk_action.target_ids:
        try:
            if bulk_action.action == "unlock_account":
                service.unlock_account(target_id, current_user.id, bulk_action.reason or "bulk_unlock")
                successful_count += 1
                processed_ids.append(target_id)
                
            elif bulk_action.action == "resolve_alert":
                alert = db.query(SecurityAlert).filter(SecurityAlert.id == target_id).first()
                if alert:
                    alert.status = "resolved"
                    alert.resolved_at = datetime.utcnow()
                    alert.resolution_notes = bulk_action.notes
                    db.commit()
                    successful_count += 1
                    processed_ids.append(target_id)
                else:
                    failed_count += 1
                    errors.append({"id": target_id, "error": "Alert not found"})
                    
        except Exception as e:
            failed_count += 1
            errors.append({"id": target_id, "error": str(e)})
    
    logger.info(f"Admin {current_user.id} performed bulk action {bulk_action.action} on {len(bulk_action.target_ids)} items")
    
    return BulkSecurityResponse(
        action=bulk_action.action,
        successful_count=successful_count,
        failed_count=failed_count,
        errors=errors,
        processed_ids=processed_ids
    )




