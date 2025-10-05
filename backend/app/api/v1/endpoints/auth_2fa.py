"""
2FA/TOTP Authentication Endpoints
"""
from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.models.totp import TOTPSecret
from app.services.totp_service import TOTPService
from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)
router = APIRouter()


class TOTPEnrollRequest(BaseModel):
    """Request to enroll in TOTP 2FA."""
    pass


class TOTPVerifyRequest(BaseModel):
    """Request to verify TOTP token."""
    token: str


class BackupCodeVerifyRequest(BaseModel):
    """Request to verify backup code."""
    code: str


class TOTPEnrollResponse(BaseModel):
    """Response for TOTP enrollment."""
    secret: str
    provisioning_uri: str
    backup_codes: list[str]
    qr_code_url: str


class TOTPStatusResponse(BaseModel):
    """Response for TOTP status."""
    is_enabled: bool
    backup_codes_remaining: int


@router.post("/enroll", response_model=TOTPEnrollResponse)
async def enroll_totp(
    request: TOTPEnrollRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Enroll user in TOTP 2FA.
    Returns secret, provisioning URI, and backup codes.
    """
    if current_user.is_2fa_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="2FA is already enabled for this user"
        )
    
    totp_service = TOTPService(db)
    
    try:
        secret, provisioning_uri, backup_codes = totp_service.enroll_user_totp(current_user.id)
        
        return TOTPEnrollResponse(
            secret=secret,
            provisioning_uri=provisioning_uri,
            backup_codes=backup_codes,
            qr_code_url=f"/api/v1/auth/2fa/qr-code"
        )
    except Exception as e:
        logger.error(f"TOTP enrollment failed for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to enroll in 2FA"
        )


@router.get("/qr-code")
async def get_qr_code(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get QR code image for TOTP setup.
    """
    totp_service = TOTPService(db)
    
    # Get user's pending TOTP secret (most recent unverified)
    totp_secret = db.query(TOTPSecret).filter(
        TOTPSecret.user_id == current_user.id,
        TOTPSecret.is_verified == False
    ).order_by(TOTPSecret.created_at.desc()).first()

    if not totp_secret:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No pending TOTP enrollment found"
        )
    
    # Build provisioning URI from stored secret
    import pyotp
    provisioning_uri = pyotp.TOTP(totp_secret.secret).provisioning_uri(
        name=current_user.email,
        issuer_name=getattr(settings, 'APP_NAME', 'Martech Engine')
    )

    # Generate QR code
    qr_code_bytes = totp_service.generate_qr_code(provisioning_uri)
    
    return Response(
        content=qr_code_bytes,
        media_type="image/png",
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"}
    )


@router.post("/verify")
async def verify_totp(
    request: TOTPVerifyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Verify TOTP token and activate 2FA.
    """
    totp_service = TOTPService(db)
    
    if totp_service.verify_and_activate_totp(current_user.id, request.token):
        return {"message": "2FA successfully activated"}
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid TOTP token"
        )


@router.post("/verify-login")
async def verify_totp_login(
    request: TOTPVerifyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Verify TOTP token for login (when 2FA is already enabled).
    """
    if not current_user.is_2fa_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="2FA is not enabled for this user"
        )
    
    totp_service = TOTPService(db)
    
    if totp_service.verify_user_totp(current_user.id, request.token):
        return {"message": "TOTP verification successful"}
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid TOTP token"
        )


@router.post("/verify-backup-code")
async def verify_backup_code(
    request: BackupCodeVerifyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Verify backup code for 2FA recovery.
    """
    if not current_user.is_2fa_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="2FA is not enabled for this user"
        )
    
    totp_service = TOTPService(db)
    
    if totp_service.verify_backup_code(current_user.id, request.code):
        return {"message": "Backup code verification successful"}
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or already used backup code"
        )


@router.get("/status", response_model=TOTPStatusResponse)
async def get_totp_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get user's 2FA status.
    """
    from app.models.totp import BackupCode
    
    # Count remaining backup codes
    backup_codes_remaining = db.query(BackupCode).filter(
        BackupCode.user_id == current_user.id,
        BackupCode.is_used == False
    ).count()
    
    return TOTPStatusResponse(
        is_enabled=current_user.is_2fa_enabled,
        backup_codes_remaining=backup_codes_remaining
    )


@router.post("/regenerate-backup-codes")
async def regenerate_backup_codes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Regenerate backup codes for 2FA recovery.
    """
    if not current_user.is_2fa_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="2FA is not enabled for this user"
        )
    
    totp_service = TOTPService(db)
    new_codes = totp_service.regenerate_backup_codes(current_user.id)
    
    return {"backup_codes": new_codes}


@router.delete("/disable")
async def disable_totp(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Disable TOTP 2FA for user.
    """
    if not current_user.is_2fa_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="2FA is not enabled for this user"
        )
    
    totp_service = TOTPService(db)
    
    if totp_service.disable_totp(current_user.id):
        return {"message": "2FA successfully disabled"}
    else:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to disable 2FA"
        )
