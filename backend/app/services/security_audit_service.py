"""
Security Audit Service

Enhanced security tracking and audit trail management with failed login detection,
account lockout policies, and comprehensive compliance logging.
"""
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
from datetime import datetime, timedelta
import hashlib
import ipaddress

# Optional dependency: user_agents
try:
    from user_agents import parse as parse_user_agent
except Exception:  # pragma: no cover - fallback when user_agents is missing
    class _FallbackUA:
        def __init__(self, ua_str: Optional[str]):
            s = (ua_str or "").lower()
            self.browser = type("B", (), {"family": "Unknown"})
            self.os = type("O", (), {"family": "Unknown"})
            self.is_mobile = "mobile" in s
            self.is_tablet = "tablet" in s
            self.is_bot = any(x in s for x in ["bot", "crawler", "spider", "curl", "wget"]) 

    def parse_user_agent(ua_str: Optional[str]):
        return _FallbackUA(ua_str)

from app.models.security_audit import (
    SecurityEvent, LoginAttempt, AccountLockout, PasswordHistory,
    AuditTrail, SecurityAlert, ComplianceLog,
    SecurityEventType, AuditEventType, RiskLevel
)
from app.models.user import User
from app.core.config import settings
from app.core.logging import get_logger
from app.core.sse_manager import sse_manager, SSEEventType, PrivacyLevel

logger = get_logger(__name__)


class SecurityPolicyManager:
    """Manages security policies and thresholds."""
    
    # Default security policies
    MAX_FAILED_LOGINS = 5
    LOCKOUT_DURATION_MINUTES = 30
    BRUTE_FORCE_WINDOW_MINUTES = 15
    PASSWORD_HISTORY_COUNT = 5
    SUSPICIOUS_LOGIN_THRESHOLD = 3
    
    def __init__(self):
        # Load from settings if available
        self.max_failed_logins = getattr(settings, 'MAX_FAILED_LOGINS', self.MAX_FAILED_LOGINS)
        self.lockout_duration = getattr(settings, 'LOCKOUT_DURATION_MINUTES', self.LOCKOUT_DURATION_MINUTES)
        self.brute_force_window = getattr(settings, 'BRUTE_FORCE_WINDOW_MINUTES', self.BRUTE_FORCE_WINDOW_MINUTES)
        self.password_history_count = getattr(settings, 'PASSWORD_HISTORY_COUNT', self.PASSWORD_HISTORY_COUNT)
    
    def should_lock_account(self, failed_attempts: int) -> bool:
        """Determine if account should be locked based on failed attempts."""
        return failed_attempts >= self.max_failed_logins
    
    def calculate_lockout_duration(self, previous_lockouts: int) -> int:
        """Calculate lockout duration with exponential backoff."""
        base_duration = self.lockout_duration
        # Exponential backoff: 30, 60, 120, 240 minutes, etc.
        return min(base_duration * (2 ** previous_lockouts), 1440)  # Max 24 hours
    
    def is_brute_force_pattern(self, attempts: List[LoginAttempt]) -> bool:
        """Detect brute force attack patterns."""
        if len(attempts) < 3:
            return False
        
        # Check if attempts are rapid and from same IP
        time_window = timedelta(minutes=self.brute_force_window)
        recent_attempts = [a for a in attempts if datetime.utcnow() - a.attempted_at <= time_window]
        
        if len(recent_attempts) >= 3:
            # Check if from same IP or similar user agents
            ips = set(str(a.ip_address) for a in recent_attempts)
            return len(ips) <= 2  # Same or very few IPs
        
        return False


class ThreatDetector:
    """Detects various security threats and suspicious activities."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def analyze_login_attempt(self, user_id: int, ip_address: str, user_agent: str) -> Dict[str, Any]:
        """Analyze login attempt for suspicious patterns."""
        threats = []
        risk_level = RiskLevel.low
        
        # Check for unusual location
        if self._is_unusual_location(user_id, ip_address):
            threats.append("unusual_location")
            risk_level = RiskLevel.medium
        
        # Check for unusual device/browser
        if self._is_unusual_device(user_id, user_agent):
            threats.append("unusual_device")
            risk_level = RiskLevel.medium
        
        # Check for known malicious IPs
        if self._is_malicious_ip(ip_address):
            threats.append("malicious_ip")
            risk_level = RiskLevel.high
        
        # Check for bot patterns
        if self._is_bot_pattern(user_agent):
            threats.append("bot_detected")
            risk_level = RiskLevel.medium
        
        # Check for rapid attempts
        if self._has_rapid_attempts(ip_address):
            threats.append("rapid_attempts")
            risk_level = RiskLevel.high
        
        return {
            "threats": threats,
            "risk_level": risk_level,
            "is_suspicious": len(threats) > 0
        }
    
    def _is_unusual_location(self, user_id: int, ip_address: str) -> bool:
        """Check if login is from unusual geographic location."""
        # Get user's recent successful logins
        recent_logins = self.db.query(LoginAttempt).filter(
            and_(
                LoginAttempt.user_id == user_id,
                LoginAttempt.success == True,
                LoginAttempt.attempted_at >= datetime.utcnow() - timedelta(days=30)
            )
        ).limit(10).all()
        
        if not recent_logins:
            return False  # No history to compare
        
        # Simple check: if IP subnet is different from recent logins
        try:
            current_network = ipaddress.ip_network(f"{ip_address}/24", strict=False)
            for login in recent_logins:
                if login.ip_address:
                    login_network = ipaddress.ip_network(f"{login.ip_address}/24", strict=False)
                    if current_network.overlaps(login_network):
                        return False  # Found similar network
            return True  # No similar networks found
        except:
            return False
    
    def _is_unusual_device(self, user_id: int, user_agent: str) -> bool:
        """Check if login is from unusual device/browser."""
        if not user_agent:
            return True
        
        # Parse user agent
        parsed_ua = parse_user_agent(user_agent)
        current_browser = parsed_ua.browser.family
        current_os = parsed_ua.os.family
        
        # Get user's recent successful logins
        recent_logins = self.db.query(LoginAttempt).filter(
            and_(
                LoginAttempt.user_id == user_id,
                LoginAttempt.success == True,
                LoginAttempt.attempted_at >= datetime.utcnow() - timedelta(days=30)
            )
        ).limit(20).all()
        
        # Check if browser/OS combination has been used before
        for login in recent_logins:
            if login.user_agent:
                login_ua = parse_user_agent(login.user_agent)
                if (login_ua.browser.family == current_browser and 
                    login_ua.os.family == current_os):
                    return False
        
        return len(recent_logins) > 0  # Only unusual if user has login history
    
    def _is_malicious_ip(self, ip_address: str) -> bool:
        """Check if IP is known to be malicious."""
        # In production, this would check against threat intelligence feeds
        # For now, implement basic checks
        
        # Check if IP has many failed attempts across all users
        failed_count = self.db.query(LoginAttempt).filter(
            and_(
                LoginAttempt.ip_address == ip_address,
                LoginAttempt.success == False,
                LoginAttempt.attempted_at >= datetime.utcnow() - timedelta(hours=24)
            )
        ).count()
        
        return failed_count > 50  # More than 50 failed attempts in 24h
    
    def _is_bot_pattern(self, user_agent: str) -> bool:
        """Detect bot patterns in user agent."""
        if not user_agent:
            return True
        
        bot_indicators = [
            'bot', 'crawler', 'spider', 'scraper', 'curl', 'wget',
            'python-requests', 'postman', 'insomnia'
        ]
        
        user_agent_lower = user_agent.lower()
        return any(indicator in user_agent_lower for indicator in bot_indicators)
    
    def _has_rapid_attempts(self, ip_address: str) -> bool:
        """Check for rapid login attempts from IP."""
        recent_attempts = self.db.query(LoginAttempt).filter(
            and_(
                LoginAttempt.ip_address == ip_address,
                LoginAttempt.attempted_at >= datetime.utcnow() - timedelta(minutes=5)
            )
        ).count()
        
        return recent_attempts > 10  # More than 10 attempts in 5 minutes


class SecurityAuditService:
    """Comprehensive security audit and tracking service."""
    
    def __init__(self, db: Session):
        self.db = db
        self.policy_manager = SecurityPolicyManager()
        self.threat_detector = ThreatDetector(db)
    
    # Login Attempt Tracking
    
    def record_login_attempt(
        self,
        email: str,
        ip_address: str,
        user_agent: str = None,
        success: bool = False,
        user_id: int = None,
        failure_reason: str = None,
        session_id: str = None
    ) -> LoginAttempt:
        """Record a login attempt with security analysis."""
        
        # Analyze for threats if user exists
        threat_analysis = {}
        if user_id:
            threat_analysis = self.threat_detector.analyze_login_attempt(user_id, ip_address, user_agent)
        
        # Parse user agent for device info (note: LoginAttempt model does not have these columns)
        device_info = self._parse_device_info(user_agent)
        
        attempt = LoginAttempt(
            user_id=user_id,
            email=email,
            ip_address=ip_address,
            user_agent=user_agent,
            success=success,
            failure_reason=failure_reason,
            session_id=session_id,
            is_brute_force=threat_analysis.get("threats", []).count("rapid_attempts") > 0,
            is_bot_detected=threat_analysis.get("threats", []).count("bot_detected") > 0
        )
        
        self.db.add(attempt)
        self.db.commit()
        self.db.refresh(attempt)
        
        # Record security event
        self._record_security_event(
            event_type=SecurityEventType.login_success if success else SecurityEventType.login_failed,
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            risk_level=threat_analysis.get("risk_level", RiskLevel.low),
            is_suspicious=threat_analysis.get("is_suspicious", False),
            threat_indicators=threat_analysis.get("threats", []),
            event_data={
                "email": email,
                "failure_reason": failure_reason,
                "session_id": session_id
            }
        )
        
        # Check for account lockout if failed
        if not success and user_id:
            self._check_and_apply_lockout(user_id, ip_address)
        
        # Generate security alerts if suspicious
        if threat_analysis.get("is_suspicious"):
            self._generate_security_alert(user_id, threat_analysis, attempt)
        
        return attempt
    
    def _check_and_apply_lockout(self, user_id: int, ip_address: str):
        """Check if account should be locked and apply lockout."""
        
        # Count recent failed attempts
        failed_attempts = self.db.query(LoginAttempt).filter(
            and_(
                LoginAttempt.user_id == user_id,
                LoginAttempt.success == False,
                LoginAttempt.attempted_at >= datetime.utcnow() - timedelta(minutes=self.policy_manager.brute_force_window)
            )
        ).count()
        
        if self.policy_manager.should_lock_account(failed_attempts):
            # Check if already locked
            existing_lockout = self.db.query(AccountLockout).filter(
                and_(
                    AccountLockout.user_id == user_id,
                    AccountLockout.is_active == True
                )
            ).first()
            
            if not existing_lockout:
                # Count previous lockouts for exponential backoff
                previous_lockouts = self.db.query(AccountLockout).filter(
                    AccountLockout.user_id == user_id
                ).count()
                
                duration = self.policy_manager.calculate_lockout_duration(previous_lockouts)
                
                lockout = AccountLockout(
                    user_id=user_id,
                    triggered_by_ip=ip_address,
                    reason="failed_logins",
                    failed_attempts_count=failed_attempts,
                    lockout_duration_minutes=duration,
                    expires_at=datetime.utcnow() + timedelta(minutes=duration)
                )
                
                self.db.add(lockout)
                self.db.commit()
                
                # Record security event
                self._record_security_event(
                    event_type=SecurityEventType.account_locked,
                    user_id=user_id,
                    ip_address=ip_address,
                    risk_level=RiskLevel.high,
                    event_data={
                        "lockout_id": lockout.lockout_id,
                        "duration_minutes": duration,
                        "failed_attempts": failed_attempts
                    }
                )
                
                logger.warning(f"Account {user_id} locked due to {failed_attempts} failed login attempts")
    
    def is_account_locked(self, user_id: int) -> Tuple[bool, Optional[AccountLockout]]:
        """Check if account is currently locked."""
        
        lockout = self.db.query(AccountLockout).filter(
            and_(
                AccountLockout.user_id == user_id,
                AccountLockout.is_active == True,
                or_(
                    AccountLockout.expires_at.is_(None),
                    AccountLockout.expires_at > datetime.utcnow()
                )
            )
        ).first()
        
        if lockout and lockout.expires_at and lockout.expires_at <= datetime.utcnow():
            # Lockout expired, deactivate it
            lockout.is_active = False
            lockout.unlocked_at = datetime.utcnow()
            lockout.unlock_reason = "expired"
            self.db.commit()
            return False, None
        
        return lockout is not None, lockout
    
    def unlock_account(self, user_id: int, unlocked_by_id: int, reason: str = "manual"):
        """Manually unlock an account."""
        
        lockout = self.db.query(AccountLockout).filter(
            and_(
                AccountLockout.user_id == user_id,
                AccountLockout.is_active == True
            )
        ).first()
        
        if lockout:
            lockout.is_active = False
            lockout.unlocked_at = datetime.utcnow()
            lockout.unlocked_by_id = unlocked_by_id
            lockout.unlock_reason = reason
            
            self.db.commit()
            
            # Record security event
            self._record_security_event(
                event_type=SecurityEventType.account_unlocked,
                user_id=user_id,
                event_data={
                    "lockout_id": lockout.lockout_id,
                    "unlocked_by_id": unlocked_by_id,
                    "reason": reason
                }
            )
            
            logger.info(f"Account {user_id} unlocked by user {unlocked_by_id}")
    
    # Password Management
    
    def record_password_change(
        self,
        user_id: int,
        new_password_hash: str,
        ip_address: str = None,
        change_reason: str = "user_request",
        strength_score: int = None
    ):
        """Record password change in history."""
        
        # Check if password was used before
        if self._is_password_reused(user_id, new_password_hash):
            raise ValueError("Password has been used recently and cannot be reused")
        
        password_entry = PasswordHistory(
            user_id=user_id,
            password_hash=new_password_hash,
            changed_by_ip=ip_address,
            change_reason=change_reason,
            strength_score=strength_score
        )
        
        self.db.add(password_entry)
        self.db.commit()
        
        # Clean up old password history
        self._cleanup_password_history(user_id)
        
        # Record security event
        self._record_security_event(
            event_type=SecurityEventType.password_changed,
            user_id=user_id,
            ip_address=ip_address,
            event_data={
                "change_reason": change_reason,
                "strength_score": strength_score
            }
        )
        
        logger.info(f"Password changed for user {user_id}")
    
    def _is_password_reused(self, user_id: int, password_hash: str) -> bool:
        """Check if password was used recently."""
        
        recent_passwords = self.db.query(PasswordHistory).filter(
            PasswordHistory.user_id == user_id
        ).order_by(desc(PasswordHistory.created_at)).limit(self.policy_manager.password_history_count).all()
        
        return any(p.password_hash == password_hash for p in recent_passwords)
    
    def _cleanup_password_history(self, user_id: int):
        """Remove old password history entries."""
        
        # Keep only the most recent entries
        old_passwords = self.db.query(PasswordHistory).filter(
            PasswordHistory.user_id == user_id
        ).order_by(desc(PasswordHistory.created_at)).offset(self.policy_manager.password_history_count).all()
        
        for password in old_passwords:
            self.db.delete(password)
        
        self.db.commit()
    
    # Audit Trail Management
    
    def record_audit_event(
        self,
        event_type: AuditEventType,
        user_id: int,
        description: str,
        category: str = "general",
        project_id: int = None,
        resource_type: str = None,
        resource_id: str = None,
        before_state: Dict[str, Any] = None,
        after_state: Dict[str, Any] = None,
        ip_address: str = None,
        user_agent: str = None,
        data_sensitivity: str = "internal",
        business_impact: str = "low",
        compliance_relevant: bool = False,
        **kwargs
    ) -> AuditTrail:
        """Record an audit trail event."""
        
        audit_entry = AuditTrail(
            event_type=event_type,
            category=category,
            user_id=user_id,
            project_id=project_id,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
            user_agent=user_agent,
            description=description,
            before_state=before_state,
            after_state=after_state,
            data_sensitivity=data_sensitivity,
            business_impact=business_impact,
            compliance_relevant=compliance_relevant,
            event_data=kwargs
        )
        
        self.db.add(audit_entry)
        self.db.commit()
        self.db.refresh(audit_entry)
        
        # Record compliance log if relevant
        if compliance_relevant:
            self._record_compliance_event(audit_entry)
        
        return audit_entry
    
    # Security Event Management
    
    def _record_security_event(
        self,
        event_type: SecurityEventType,
        user_id: int = None,
        ip_address: str = None,
        user_agent: str = None,
        risk_level: RiskLevel = RiskLevel.low,
        is_suspicious: bool = False,
        threat_indicators: List[str] = None,
        event_data: Dict[str, Any] = None,
        success: bool = True,
        error_message: str = None
    ) -> SecurityEvent:
        """Record a security event."""
        
        # Parse device info
        device_info = self._parse_device_info(user_agent)
        
        event = SecurityEvent(
            event_type=event_type,
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            risk_level=risk_level,
            is_suspicious=is_suspicious,
            threat_indicators=threat_indicators or [],
            event_data=event_data or {},
            success=success,
            error_message=error_message,
            **device_info
        )
        
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        
        return event
    
    def _generate_security_alert(
        self,
        user_id: int,
        threat_analysis: Dict[str, Any],
        login_attempt: LoginAttempt
    ):
        """Generate security alert for suspicious activity."""
        
        threats = threat_analysis.get("threats", [])
        risk_level = threat_analysis.get("risk_level", RiskLevel.low)
        
        # Create alert title and description
        if "unusual_location" in threats:
            title = "Unusual Login Location Detected"
            description = f"Login attempt from unusual geographic location: {login_attempt.ip_address}"
        elif "rapid_attempts" in threats:
            title = "Brute Force Attack Detected"
            description = f"Multiple rapid login attempts from IP: {login_attempt.ip_address}"
        elif "malicious_ip" in threats:
            title = "Login from Malicious IP"
            description = f"Login attempt from known malicious IP: {login_attempt.ip_address}"
        else:
            title = "Suspicious Login Activity"
            description = f"Suspicious login patterns detected for user"
        
        alert = SecurityAlert(
            alert_type="suspicious_login",
            severity=risk_level,
            user_id=user_id,
            title=title,
            description=description,
            source_ip=login_attempt.ip_address,
            detection_rule="login_analysis",
            confidence_score=0.8 if len(threats) > 1 else 0.6,
            auto_actions_taken=["logged"] + (["account_locked"] if not login_attempt.success else [])
        )
        
        self.db.add(alert)
        self.db.commit()
        
        logger.warning(f"Security alert generated: {title} for user {user_id}")
    
    # Compliance Management
    
    def _record_compliance_event(self, audit_entry: AuditTrail):
        """Record compliance-relevant events."""
        
        # Determine regulation based on event type and data sensitivity
        regulations = []
        if audit_entry.data_sensitivity in ["confidential", "restricted"]:
            regulations.extend(["GDPR", "SOX"])
        
        for regulation in regulations:
            compliance_log = ComplianceLog(
                regulation=regulation,
                requirement="Data Processing Log",
                event_type=audit_entry.event_type,
                description=audit_entry.description,
                data_subject_id=audit_entry.user_id,
                processing_purpose="Business Operations",
                legal_basis="Legitimate Interest"
            )
            
            self.db.add(compliance_log)
        
        self.db.commit()
    
    # Utility Methods
    
    def _parse_device_info(self, user_agent: str) -> Dict[str, Any]:
        """Parse device information from user agent."""
        if not user_agent:
            return {"device_type": "unknown"}
        
        try:
            parsed = parse_user_agent(user_agent)
            
            device_type = "desktop"
            if parsed.is_mobile:
                device_type = "mobile"
            elif parsed.is_tablet:
                device_type = "tablet"
            elif parsed.is_bot:
                device_type = "bot"
            
            return {
                "device_type": device_type,
                "browser": parsed.browser.family,
                "os": parsed.os.family
            }
        except:
            return {"device_type": "unknown"}
    
    # Query Methods
    
    def get_user_login_history(self, user_id: int, days: int = 30) -> List[LoginAttempt]:
        """Get user's login history."""
        
        return self.db.query(LoginAttempt).filter(
            and_(
                LoginAttempt.user_id == user_id,
                LoginAttempt.attempted_at >= datetime.utcnow() - timedelta(days=days)
            )
        ).order_by(desc(LoginAttempt.attempted_at)).all()
    
    def get_security_alerts(
        self,
        user_id: int = None,
        status: str = None,
        severity: str = None,
        limit: int = 50
    ) -> List[SecurityAlert]:
        """Get security alerts with filters."""
        
        query = self.db.query(SecurityAlert)
        
        if user_id:
            query = query.filter(SecurityAlert.user_id == user_id)
        if status:
            query = query.filter(SecurityAlert.status == status)
        if severity:
            query = query.filter(SecurityAlert.severity == severity)
        
        return query.order_by(desc(SecurityAlert.first_detected_at)).limit(limit).all()
    
    def get_audit_trail(
        self,
        user_id: int = None,
        project_id: int = None,
        event_type: str = None,
        days: int = 90,
        limit: int = 100
    ) -> List[AuditTrail]:
        """Get audit trail with filters."""
        
        query = self.db.query(AuditTrail).filter(
            AuditTrail.created_at >= datetime.utcnow() - timedelta(days=days)
        )
        
        if user_id:
            query = query.filter(AuditTrail.user_id == user_id)
        if project_id:
            query = query.filter(AuditTrail.project_id == project_id)
        if event_type:
            query = query.filter(AuditTrail.event_type == event_type)
        
        return query.order_by(desc(AuditTrail.created_at)).limit(limit).all()




