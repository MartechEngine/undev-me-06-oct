from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.password_reset_token import PasswordResetToken


def create_token(
    db: Session,
    *,
    user_id: int,
    token_hash: str,
    expires_at: datetime,
    created_ip: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> PasswordResetToken:
    row = PasswordResetToken(
        user_id=user_id,
        token_hash=token_hash,
        expires_at=expires_at,
        used=False,
        created_ip=created_ip,
        user_agent=user_agent,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def get_by_hash(db: Session, *, token_hash: str) -> Optional[PasswordResetToken]:
    return db.query(PasswordResetToken).filter(PasswordResetToken.token_hash == token_hash).first()


def mark_used(db: Session, *, token: PasswordResetToken) -> PasswordResetToken:
    token.used = True
    token.used_at = datetime.now(timezone.utc)
    db.add(token)
    db.commit()
    db.refresh(token)
    return token


def is_valid(token: PasswordResetToken) -> bool:
    if token.used:
        return False
    now = datetime.now(timezone.utc)
    return token.expires_at > now
