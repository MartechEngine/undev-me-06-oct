from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.models.user import User as UserModel
from app.schemas.invitation import InvitationCreate, InvitationOut, InvitationAccept
from app.schemas.user import UserCreate
from app.services.email import send_email
from app.core.config import settings
from app.auth import actions as auth_actions
from datetime import datetime
from app.crud import invitation as crud_invitation, project as crud_project

router = APIRouter()


@router.post("/", response_model=InvitationOut, status_code=status.HTTP_201_CREATED)
def create_invitation(
    *,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
    invitation_in: InvitationCreate,
):
    """
    Create and send a new invitation.
    - TODO: Check if a user with this email already exists and is part of the team.
    - TODO: Implement email sending in a background task.
    """
    existing_invitation = crud_invitation.get_invitation_by_email(db=db, email=invitation_in.email)
    if existing_invitation and existing_invitation.status == "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A pending invitation for this email address already exists.",
        )
    invitation = crud_invitation.create_invitation(
        db=db, inviter_id=current_user.id, invitation_in=invitation_in
    )

    # Send invitation email
    accept_url = f"{settings.FRONTEND_BASE_URL.rstrip('/')}/accept-invitation?token={invitation.token}"
    subject = f"You have been invited to join a project on {settings.PROJECT_NAME}"
    text_body = f"Hello,\n\nYou have been invited by {current_user.email} to collaborate on a project. " \
                f"Please click the link below to accept the invitation:\n{accept_url}\n\n" \
                f"If you did not expect this invitation, you can ignore this email."
    html_body = f"<p>Hello,</p>" \
                f"<p>You have been invited by <strong>{current_user.email}</strong> to collaborate on a project.</p>" \
                f'<p><a href="{accept_url}" style="display:inline-block;padding:10px 16px;background:#2563eb;color:#fff;border-radius:6px;text-decoration:none">' \
                f'Accept Invitation</a></p>' \
                f"<p>Or copy and paste this link into your browser:<br/><code>{accept_url}</code></p>"

    try:
        send_email(to_email=invitation.email, subject=subject, text_body=text_body, html_body=html_body)
    except Exception as e:
        # For now, we'll just log the error. In a production system, this should be handled more robustly.
        print(f"Failed to send invitation email: {e}")

    return invitation


@router.get("/", response_model=List[InvitationOut])
def list_sent_invitations(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """
    List all invitations sent by the current user.
    """
    invitations = crud_invitation.list_invitations_by_user(db=db, inviter_id=current_user.id)
    return invitations


@router.post("/{token}/accept", response_model=dict)
def accept_invitation(
    *,
    db: Session = Depends(get_db),
    token: str,
    invitation_data: InvitationAccept,
):
    """
    Accept an invitation and create a new user account if one doesn't exist.
    """
    invitation = crud_invitation.get_invitation_by_token(db=db, token=token)

    if not invitation or invitation.status != "pending" or invitation.expires_at < datetime.utcnow():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invitation not found, has expired, or has already been accepted.",
        )

    user = auth_actions.get_user_by_email(db=db, email=invitation.email)
    if not user:
        # Create a new user
        user_in = UserCreate(email=invitation.email, password=invitation_data.password)
        user = auth_actions.create_user(db=db, user=user_in)

    # If the invitation is associated with a project, add the user to the project.
    if invitation.project_id:
        project = crud_project.get_owned_project(db=db, user_id=invitation.inviter_id, project_id=invitation.project_id)
        if project:
            project.members.append(user)
            db.add(project)

    # Update invitation status
    crud_invitation.update_invitation_status(db=db, db_obj=invitation, status="accepted")

    return {"message": "Invitation accepted successfully."}




