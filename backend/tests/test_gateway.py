import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.api.v1.endpoints.gateway import call_provider, GatewayRequest
from app.services.gateway_service import call_provider_internal
from app.services.rate_limit import RateLimitExceeded
from app.core.errors import AppError
from app.models.user import User

# Mock dependencies for testing
@pytest.fixture
def mock_db(mocker):
    return mocker.Mock(spec=Session)

@pytest.fixture
def mock_user(mocker):
    return mocker.Mock(spec=User, id=1)

@pytest.fixture
def mock_project_crud(mocker):
    return mocker.patch('app.crud.project.get_owned_project', return_value=True)

@pytest.fixture
def mock_rl_enforce(mocker):
    return mocker.patch('app.services.rate_limit.enforce', return_value=None)

@pytest.fixture
def mock_adapter(mocker):
    return mocker.patch('app.services.adapters.get_adapter', return_value=mocker.Mock())

# Test HTTP Gateway Rate Limiting
@pytest.mark.asyncio
async def test_gateway_rate_limit_exceeded(mock_db, mock_user, mock_rl_enforce):
    mock_rl_enforce.side_effect = RateLimitExceeded('Rate limit exceeded')
    req = GatewayRequest(project_id=1, envelope_id='env1', params={'key': 'value'})
    with pytest.raises(AppError) as exc_info:
        await call_provider('provider', 'endpoint', req, mock_db, mock_user)
    assert exc_info.value.status == 429
    assert exc_info.value.code == 'RATE_LIMIT_EXCEEDED'

# Test Provider Allowlist
@pytest.mark.asyncio
async def test_gateway_provider_not_allowed(mock_db, mock_user, mocker):
    mocker.patch('app.services.adapters.registry.is_provider_allowed', return_value=False)
    req = GatewayRequest(project_id=1, envelope_id='env1', params={'key': 'value'})
    with pytest.raises(AppError) as exc_info:
        await call_provider('invalid_provider', 'endpoint', req, mock_db, mock_user)
    assert exc_info.value.status == 400
    assert exc_info.value.code == 'PROVIDER_NOT_ALLOWED'

@pytest.mark.asyncio
async def test_gateway_endpoint_not_allowed(mock_db, mock_user, mocker):
    mocker.patch('app.services.adapters.registry.is_provider_allowed', return_value=True)
    mocker.patch('app.services.adapters.registry.is_endpoint_allowed', return_value=False)
    req = GatewayRequest(project_id=1, envelope_id='env1', params={'key': 'value'})
    with pytest.raises(AppError) as exc_info:
        await call_provider('provider', 'invalid_endpoint', req, mock_db, mock_user)
    assert exc_info.value.status == 400
    assert exc_info.value.code == 'ENDPOINT_NOT_ALLOWED'

# Test read_json_from_uri Hardening
@pytest.mark.asyncio
async def test_read_json_from_uri_hardening(mocker):
    mocker.patch('app.core.config.settings.LOCAL_STORAGE_DIR', '/allowed/path')
    mocker.patch('os.path.abspath', side_effect=lambda x: x)
    mocker.patch('os.path.commonpath', side_effect=lambda x: x[0])
    mocker.patch('os.path.exists', return_value=False)
    from app.services.data_banks import read_json_from_uri
    with pytest.raises(FileNotFoundError):
        read_json_from_uri('/unauthorized/path/file.json')

# Additional tests for Budget SSE Contract and Signed URL Issuance would be added here
# once the relevant components are fully implemented.
