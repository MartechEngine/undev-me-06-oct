from typing import List, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.models.invitation import Invitation
from app.schemas.invitation import InvitationCreate

def create_invitation(db: Session, *, inviter_id: int, invitation_in: InvitationCreate) -> Invitation:
    expires_at = datetime.utcnow() + timedelta(days=7)
    db_obj = Invitation(
        email=invitation_in.email,
        inviter_id=inviter_id,
        project_id=invitation_in.project_id,
        expires_at=expires_at
    )
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj

def get_invitation_by_token(db: Session, *, token: str) -> Optional[Invitation]:
    return db.query(Invitation).filter(Invitation.token == token).first()

def get_invitation_by_email(db: Session, *, email: str) -> Optional[Invitation]:
    return db.query(Invitation).filter(Invitation.email == email).first()

def list_invitations_by_user(db: Session, *, inviter_id: int) -> List[Invitation]:
    return db.query(Invitation).filter(Invitation.inviter_id == inviter_id).all()

def update_invitation_status(db: Session, *, db_obj: Invitation, status: str) -> Invitation:
    db_obj.status = status
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj




