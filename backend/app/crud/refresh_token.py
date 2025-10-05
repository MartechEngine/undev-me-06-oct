from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.refresh_token import RefreshToken


def create_token(
    db: Session,
    *,
    user_id: int,
    token_hash: str,
    expires_at: datetime,
    created_ip: Optional[str] = None,
    user_agent: Optional[str] = None,
    rotated_from_id: Optional[int] = None,
) -> RefreshToken:
    row = RefreshToken(
        user_id=user_id,
        token_hash=token_hash,
        expires_at=expires_at,
        revoked=False,
        rotated_from_id=rotated_from_id,
        created_ip=created_ip,
        user_agent=user_agent,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def get_by_hash(db: Session, *, token_hash: str) -> Optional[RefreshToken]:
    return db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash).first()


def revoke(db: Session, *, token: RefreshToken) -> RefreshToken:
    token.revoked = True
    db.add(token)
    db.commit()
    db.refresh(token)
    return token


def is_valid(token: RefreshToken) -> bool:
    if token.revoked:
        return False
    now = datetime.now(timezone.utc)
    return token.expires_at > now
