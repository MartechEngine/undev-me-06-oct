import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone
from app.api.v1.endpoints.auth import login, refresh_access_token, password_reset_request, password_reset_confirm
from app.core.config import settings
from app.schemas.password_reset import PasswordResetRequest, PasswordResetConfirm
from app.auth.security import verify_password, create_access_token
from app.core.errors import AppError
from app.models.user import User
from app.crud import refresh_token as rt_crud
from app.crud import password_reset_token as prt_crud
from app.services.tokens import generate_raw_token, hash_token, expiry_from_now_days, expiry_from_now_minutes

# Mock dependencies for testing
@pytest.fixture
def mock_db(mocker):
    return mocker.Mock(spec=Session)

@pytest.fixture
def mock_user(mocker):
    return mocker.Mock(spec=User, id=1, email='test@example.com', hashed_password='hashedpassword', is_active=True, is_verified=False)

@pytest.fixture
def mock_request(mocker):
    return mocker.Mock(headers={'User-Agent': 'test-agent', 'X-Forwarded-For': '127.0.0.1'})

@pytest.fixture
def mock_response(mocker):
    return mocker.Mock()

@pytest.fixture
def mock_oauth_form(mocker):
    return mocker.Mock(username='test@example.com', password='password')

# Test Login Success
@pytest.mark.asyncio
async def test_login_success(mock_db, mock_user, mock_request, mock_response, mock_oauth_form, mocker):
    mocker.patch('app.actions.get_user_by_email', return_value=mock_user)
    mocker.patch('app.security.verify_password', return_value=True)
    mocker.patch('app.security.create_access_token', return_value='access_token')
    mocker.patch('app.crud.refresh_token.create_token', return_value=None)
    mocker.patch('app.services.security_audit_service.SecurityAuditService.is_account_locked', return_value=(False, None))
    mocker.patch('app.services.security_audit_service.SecurityAuditService.record_login_attempt', return_value=None)
    result = await login(mock_response, mock_request, mock_db, mock_oauth_form)
    assert result['access_token'] == 'access_token'
    assert result['token_type'] == 'bearer'

# Test Login Failure - Incorrect Password
@pytest.mark.asyncio
async def test_login_failure_incorrect_password(mock_db, mock_user, mock_request, mock_response, mock_oauth_form, mocker):
    mocker.patch('app.actions.get_user_by_email', return_value=mock_user)
    mocker.patch('app.security.verify_password', return_value=False)
    mocker.patch('app.services.security_audit_service.SecurityAuditService.is_account_locked', return_value=(False, None))
    mocker.patch('app.services.security_audit_service.SecurityAuditService.record_login_attempt', return_value=None)
    with pytest.raises(HTTPException) as exc_info:
        await login(mock_response, mock_request, mock_db, mock_oauth_form)
    assert exc_info.value.status_code == 401
    assert 'Incorrect email or password' in str(exc_info.value.detail)

# Test Login Failure - Account Locked
@pytest.mark.asyncio
async def test_login_failure_account_locked(mock_db, mock_user, mock_request, mock_response, mock_oauth_form, mocker):
    mocker.patch('app.actions.get_user_by_email', return_value=mock_user)
    mocker.patch('app.services.security_audit_service.SecurityAuditService.is_account_locked', return_value=(True, mocker.Mock(expires_at=None)))
    mocker.patch('app.services.security_audit_service.SecurityAuditService.record_login_attempt', return_value=None)
    with pytest.raises(HTTPException) as exc_info:
        await login(mock_response, mock_request, mock_db, mock_oauth_form)
    assert exc_info.value.status_code == 423
    assert 'Account is permanently locked' in str(exc_info.value.detail)

# Test Refresh Token Rotation
@pytest.mark.asyncio
async def test_refresh_access_token_success(mock_db, mock_user, mock_request, mock_response, mocker):
    mocker.patch('app.crud.refresh_token.get_by_hash', return_value=mocker.Mock(user_id=mock_user.id))
    mocker.patch('app.crud.refresh_token.is_valid', return_value=True)
    mocker.patch('app.crud.refresh_token.revoke', return_value=None)
    mocker.patch('app.crud.refresh_token.create_token', return_value=None)
    mocker.patch('app.security.create_access_token', return_value='new_access_token')
    # Align with current implementation: Session.get is used
    mock_db.get.return_value = mock_user
    mock_request.cookies = {'refresh_token': 'valid_token'}
    result = await refresh_access_token(mock_response, mock_request, mock_db)
    assert result['access_token'] == 'new_access_token'
    assert result['token_type'] == 'bearer'

# Test Password Reset Request
@pytest.mark.asyncio
async def test_password_reset_request_success(mock_db, mock_user, mock_request, mocker):
    mocker.patch('app.actions.get_user_by_email', return_value=mock_user)
    mocker.patch('app.crud.password_reset_token.create_token', return_value=None)
    mocker.patch('app.services.email.send_email', return_value=None)
    payload = PasswordResetRequest(email='test@example.com')
    result = await password_reset_request(payload, mock_request, mock_db)
    # In DEV_MODE the endpoint returns a different message; accept both
    expected = 'Password reset token issued (DEV_MODE)' if settings.DEV_MODE else 'Password reset email sent'
    assert result['detail'] == expected

# Test Password Reset Confirm
@pytest.mark.asyncio
async def test_password_reset_confirm_success(mock_db, mock_user, mocker):
    mocker.patch('app.crud.password_reset_token.get_by_hash', return_value=mocker.Mock(user_id=mock_user.id))
    mocker.patch('app.crud.password_reset_token.is_valid', return_value=True)
    # Align with current implementation: Session.get is used
    mock_db.get.return_value = mock_user
    mocker.patch('app.actions.update_user_password', return_value=None)
    mocker.patch('app.crud.password_reset_token.mark_used', return_value=None)
    payload = PasswordResetConfirm(token='valid_token', new_password='newpassword')
    result = await password_reset_confirm(payload, mock_db)
    assert result['detail'] == 'Password updated'

# Additional tests for Verification Issuance/Confirm and Email Service Behavior would be added here
# once the relevant components are fully implemented.
