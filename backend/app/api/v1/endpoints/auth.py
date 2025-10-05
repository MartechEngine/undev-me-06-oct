from fastapi import APIRouter, Depends, HTTPException, status, Request, Response
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone

import app.actions as actions
import app.security as security
from app.core.dependencies import get_db, get_current_user
from app.core.config import settings
from app.core.logging import get_logger
from app.services.verification import issue_verification_token, confirm_verification_token
from app.services.email import send_email
from app.services.security_audit_service import SecurityAuditService
from app.schemas.verification import (
    VerificationIssueRequest,
    VerificationIssueResponse,
    VerificationConfirmRequest,
    VerificationConfirmResponse,
)
from app.schemas.user import User as UserOut, UserCreate, UserUpdate
from app.schemas.token import Token
from app.schemas.password_reset import PasswordResetRequest, PasswordResetConfirm
from app.crud import refresh_token as rt_crud
from app.crud import password_reset_token as prt_crud
from app.services.tokens import (
    generate_raw_token,
    hash_token,
    expiry_from_now_days,
    expiry_from_now_minutes,
)
from app.models.user import User
from app.models.email_verification import EmailVerificationToken

router = APIRouter()
logger = get_logger(__name__)


def get_client_ip(request: Request) -> str:
    """Extract client IP address from request."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host


@router.post("/register", response_model=UserOut)
def register(user: UserCreate, request: Request, db: Session = Depends(get_db)):
    db_user = actions.get_user_by_email(db, email=user.email)
    if db_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    
    # Record registration audit event
    security_service = SecurityAuditService(db)
    ip_address = get_client_ip(request)
    user_agent = request.headers.get("User-Agent")
    
    new_user = actions.create_user(db=db, user=user)
    
    # Record audit trail for user registration
    security_service.record_audit_event(
        event_type="user_registered",
        user_id=new_user.id,
        description=f"New user registered with email {user.email}",
        category="user_management",
        ip_address=ip_address,
        user_agent=user_agent,
        after_state={"email": user.email, "user_id": new_user.id},
        compliance_relevant=True
    )
    
    return new_user


@router.post("/login", response_model=Token)
async def login(response: Response, request: Request, db: Session = Depends(get_db), form_data: OAuth2PasswordRequestForm = Depends()):
    security_service = SecurityAuditService(db)
    ip_address = get_client_ip(request)
    user_agent = request.headers.get("User-Agent")
    
    user = actions.get_user_by_email(db, email=form_data.username)
    
    # Check if account is locked before attempting login
    if user:
        is_locked, lockout = security_service.is_account_locked(user.id)
        if is_locked:
            # Record blocked login attempt
            security_service.record_login_attempt(
                email=form_data.username,
                ip_address=ip_address,
                user_agent=user_agent,
                success=False,
                user_id=user.id,
                failure_reason="account_locked"
            )
            
            lockout_msg = f"Account is locked until {lockout.expires_at}" if lockout.expires_at else "Account is permanently locked"
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail=lockout_msg,
                headers={"WWW-Authenticate": "Bearer"},
            )
    
    # Validate user exists
    if not user:
        # Record failed login attempt for non-existent user
        security_service.record_login_attempt(
            email=form_data.username,
            ip_address=ip_address,
            user_agent=user_agent,
            success=False,
            failure_reason="user_not_found"
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Validate password
    if not security.verify_password(form_data.password, user.hashed_password):
        # Record failed login attempt
        security_service.record_login_attempt(
            email=form_data.username,
            ip_address=ip_address,
            user_agent=user_agent,
            success=False,
            user_id=user.id,
            failure_reason="invalid_password"
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Successful login - create short-lived access token and long-lived refresh token
    access_token = security.create_access_token(subject=user.email)
    # Issue refresh token (HttpOnly cookie)
    raw_refresh = generate_raw_token(32)
    token_hash = hash_token(raw_refresh)
    expires_at = expiry_from_now_days(settings.REFRESH_TOKEN_TTL_DAYS)
    rt_crud.create_token(
        db,
        user_id=user.id,
        token_hash=token_hash,
        expires_at=expires_at,
        created_ip=ip_address,
        user_agent=user_agent,
    )
    # Set cookie
    max_age = settings.REFRESH_TOKEN_TTL_DAYS * 24 * 3600
    response.set_cookie(
        key="refresh_token",
        value=raw_refresh,
        httponly=True,
        secure=not settings.DEV_MODE,
        samesite="lax",
        max_age=max_age,
        path="/",
    )
    
    # Record successful login attempt
    security_service.record_login_attempt(
        email=form_data.username,
        ip_address=ip_address,
        user_agent=user_agent,
        success=True,
        user_id=user.id
    )
    
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/profile", response_model=UserOut)
def get_profile(current_user: User = Depends(get_current_user)):
    """Return current authenticated user profile.

    This is a canonical alias for the traditional `/users/me` shape.
    """
    return current_user


@router.post("/verify/request", response_model=VerificationIssueResponse)
def request_verification(payload: VerificationIssueRequest, request: Request, db: Session = Depends(get_db)):
    user = actions.get_user_by_email(db, email=payload.email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    # Rate limit: allow only one request per cooldown window per user
    try:
        cooldown_min = int(getattr(settings, "VERIFICATION_REQUEST_COOLDOWN_MINUTES", 5))
    except Exception:
        cooldown_min = 5
    now = datetime.now(timezone.utc)
    window_start = now - timedelta(minutes=cooldown_min)
    last = (
        db.query(EmailVerificationToken)
        .filter(
            EmailVerificationToken.user_id == user.id,
            EmailVerificationToken.created_at >= window_start,
        )
        .order_by(EmailVerificationToken.created_at.desc())
        .first()
    )
    if last is not None:
        # Compute remaining seconds
        elapsed = (now - last.created_at).total_seconds() if last.created_at else 0
        retry_after = max(0, int(cooldown_min * 60 - elapsed))
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Please wait before requesting another verification email.",
            headers={"Retry-After": str(retry_after) if retry_after > 0 else str(cooldown_min * 60)},
        )
    token_row, raw_token = issue_verification_token(
        db,
        user=user,
        created_ip=get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    if settings.DEV_MODE:
        logger.info(f"DEV_MODE: Verification token for {user.email}: {raw_token}")
        return {
            "detail": "Verification token issued (DEV_MODE)",
            "note": "DEV_MODE is ON. Token has been logged to the server console. Do not expose tokens in production.",
        }
    # Build verification link and send email in non-dev mode
    verify_url = f"{settings.FRONTEND_BASE_URL.rstrip('/')}/auth/verify?token={raw_token}"
    subject = "Verify your email"
    text = (
        f"Hello,\n\nPlease verify your email by clicking the link below:\n{verify_url}\n\n"
        "If you did not request this, you can ignore this email.\n"
    )
    html = (
        f"<p>Hello,</p><p>Please verify your email by clicking the button below:</p>"
        f"<p><a href=\"{verify_url}\" style=\"display:inline-block;padding:10px 16px;"
        "background:#2563eb;color:#fff;border-radius:6px;text-decoration:none\">Verify Email</a></p>"
        f"<p>Or copy and paste this link into your browser:<br/><code>{verify_url}</code></p>"
    )
    try:
        send_email(to_email=user.email, subject=subject, text_body=text, html_body=html)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to send email: {e}")
    return {"detail": "Verification email sent"}


@router.post("/verify/confirm", response_model=VerificationConfirmResponse)
def confirm_verification(payload: VerificationConfirmRequest, request: Request, db: Session = Depends(get_db)):
    try:
        user, awarded, balance = confirm_verification_token(
            db,
            token_str=payload.token,
            used_ip=get_client_ip(request),
            user_agent=request.headers.get("User-Agent"),
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    resp = {
        "verified": bool(user.is_verified),
        "awarded_bonus": awarded,
        "balance": balance,
    }
    if settings.DEV_MODE:
        resp["note"] = "DEV_MODE is ON. Ensure to disable DEV_MODE and perform final testing before deployment."
    return resp


@router.post("/refresh", response_model=Token)
async def refresh_access_token(response: Response, request: Request, db: Session = Depends(get_db)):
    raw_refresh = request.cookies.get("refresh_token")
    if not raw_refresh:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing refresh token")
    token_hash = hash_token(raw_refresh)
    row = rt_crud.get_by_hash(db, token_hash=token_hash)
    if not row or not rt_crud.is_valid(row):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token")

    # Rotate refresh token
    rt_crud.revoke(db, token=row)
    new_raw = generate_raw_token(32)
    new_hash = hash_token(new_raw)
    new_exp = expiry_from_now_days(settings.REFRESH_TOKEN_TTL_DAYS)
    rt_crud.create_token(
        db,
        user_id=row.user_id,
        token_hash=new_hash,
        expires_at=new_exp,
        rotated_from_id=row.id,
        created_ip=get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    # Set new cookie
    max_age = settings.REFRESH_TOKEN_TTL_DAYS * 24 * 3600
    response.set_cookie(
        key="refresh_token",
        value=new_raw,
        httponly=True,
        secure=not settings.DEV_MODE,
        samesite="lax",
        max_age=max_age,
        path="/",
    )
    # Issue access token
    user: User = db.get(User, row.user_id)
    access_token = security.create_access_token(subject=user.email)
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/logout")
def logout(response: Response, request: Request, db: Session = Depends(get_db)):
    raw_refresh = request.cookies.get("refresh_token")
    if raw_refresh:
        token_hash = hash_token(raw_refresh)
        row = rt_crud.get_by_hash(db, token_hash=token_hash)
        if row:
            rt_crud.revoke(db, token=row)
    # Clear cookie
    response.delete_cookie("refresh_token", path="/")
    return {"detail": "Logged out"}


@router.post("/password-reset/request")
async def password_reset_request(payload: PasswordResetRequest, request: Request, db: Session = Depends(get_db)):
    user = actions.get_user_by_email(db, email=payload.email)
    if not user:
        # To avoid user enumeration in production you may return 200 always; keeping 404 for dev parity
        raise HTTPException(status_code=404, detail="User not found")
    raw = generate_raw_token(32)
    token_hash = hash_token(raw)
    exp = expiry_from_now_minutes(settings.PASSWORD_RESET_TOKEN_TTL_MINUTES)
    prt_crud.create_token(
        db,
        user_id=user.id,
        token_hash=token_hash,
        expires_at=exp,
        created_ip=get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    if settings.DEV_MODE:
        logger.info(f"DEV_MODE: Password reset token for {user.email}: {raw}")
        return {"detail": "Password reset token issued (DEV_MODE)"}
    reset_url = f"{settings.FRONTEND_BASE_URL.rstrip('/')}/auth/reset?token={raw}"
    subject = "Reset your password"
    text = (
        f"Hello,\n\nUse the link below to reset your password:\n{reset_url}\n\n"
        "If you did not request this, you can ignore this email.\n"
    )
    html = (
        f"<p>Hello,</p><p>Use the link below to reset your password:</p>"
        f"<p><a href=\"{reset_url}\" style=\"display:inline-block;padding:10px 16px;"
        "background:#2563eb;color:#fff;border-radius:6px;text-decoration:none\">Reset Password</a></p>"
        f"<p>Or copy and paste this link into your browser:<br/><code>{reset_url}</code></p>"
    )
    try:
        send_email(to_email=user.email, subject=subject, text_body=text, html_body=html)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to send email: {e}")
    return {"detail": "Password reset email sent"}


@router.post("/password-reset/confirm")
async def password_reset_confirm(payload: PasswordResetConfirm, db: Session = Depends(get_db)):
    token_hash = hash_token(payload.token)
    row = prt_crud.get_by_hash(db, token_hash=token_hash)
    if not row or not prt_crud.is_valid(row):
        raise HTTPException(status_code=400, detail="Invalid or expired token")
    user: User = db.get(User, row.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    # Update password without requiring email field
    actions.update_user_password(db, db_obj=user, new_password=payload.new_password)
    prt_crud.mark_used(db, token=row)
    return {"detail": "Password updated"}




