import secrets
from datetime import datetime, timedelta, timezone
import hashlib
from decimal import Decimal
from typing import Optional, Tuple

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.email_verification import EmailVerificationToken
from app.services.security_audit_service import SecurityAuditService
from app.models.user import User
from app.crud.credit import add_ledger_entry, has_entry_of_type, get_credit_balance


WELCOME_BONUS_TYPE = "bonus:welcome"


def issue_verification_token(db: Session, *, user: User, created_ip: Optional[str] = None, user_agent: Optional[str] = None) -> Tuple[EmailVerificationToken, str]:
    """Create a verification token, storing a hash at rest; returns (row, raw_token)."""
    raw = secrets.token_urlsafe(24)
    hashed = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    expires_at = datetime.now(timezone.utc) + timedelta(hours=settings.VERIFICATION_TOKEN_TTL_HOURS)
    token = EmailVerificationToken(
        user_id=user.id,
        token=hashed,
        expires_at=expires_at,
        used=False,
    )
    db.add(token)
    db.commit()
    db.refresh(token)
    # Record audit event with IP and UA (stored in security audit logs)
    try:
        SecurityAuditService(db).record_audit_event(
            event_type="verification_issued",
            user_id=user.id,
            description=f"Email verification issued",
            category="user_management",
            ip_address=created_ip,
            user_agent=user_agent,
            after_state={"token_id": token.id, "expires_at": token.expires_at.isoformat()},
            compliance_relevant=True,
        )
    except Exception:
        pass
    return token, raw


def confirm_verification_token(db: Session, *, token_str: str, used_ip: Optional[str] = None, user_agent: Optional[str] = None) -> Tuple[User, bool, Decimal]:
    # returns (user, awarded_bonus, new_balance)
    # Compare against hashed token in DB
    token_hash = hashlib.sha256(token_str.encode("utf-8")).hexdigest()
    token: Optional[EmailVerificationToken] = (
        db.query(EmailVerificationToken).filter(EmailVerificationToken.token == token_hash).first()
    )
    if not token:
        raise ValueError("Invalid token")
    if token.used:
        raise ValueError("Token already used")
    now = datetime.now(timezone.utc)
    if token.expires_at < now:
        raise ValueError("Token expired")

    # Mark token used and verify user
    token.used = True
    token.used_at = now
    user: User = db.get(User, token.user_id)
    if not user:
        raise ValueError("User not found")
    user.is_verified = True
    db.add(user)
    db.add(token)

    awarded = False
    # Idempotency: only award welcome credits once
    if not has_entry_of_type(db, user_id=user.id, transaction_type=WELCOME_BONUS_TYPE):
        add_ledger_entry(
            db,
            user_id=user.id,
            amount=Decimal(settings.WELCOME_BONUS_CREDITS),
            transaction_type=WELCOME_BONUS_TYPE,
            description="Welcome bonus on email verification",
        )
        awarded = True

    db.commit()
    balance = get_credit_balance(db, user_id=user.id)
    return user, awarded, balance
