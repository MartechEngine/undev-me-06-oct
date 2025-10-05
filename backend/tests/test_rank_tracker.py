import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.api.v1.endpoints.rank_tracker import (
    start_tracking_keyword,
    update_tracking_keyword,
    manual_rank_check,
    bulk_rank_check,
    StartTrackingRequest,
    UpdateTrackingRequest,
    BulkCheckRequest,
)
from app.services.rank_tracker_service import RankTrackerService
from app.core.errors import AppError
from app.models.user import User
from app.models.project import Project

# Mock dependencies for testing
@pytest.fixture
def mock_db(mocker):
    return mocker.Mock(spec=Session)

@pytest.fixture
def mock_user(mocker):
    return mocker.Mock(spec=User, id=1)

@pytest.fixture
def mock_project(mocker):
    return mocker.Mock(spec=Project, id=1, user_id=1)

@pytest.fixture
def mock_project_crud(mocker, mock_project):
    return mocker.patch('app.crud.project.get_owned_project', return_value=mock_project)

@pytest.fixture
def mock_rank_service(mocker):
    return mocker.Mock(spec=RankTrackerService)

# Test Keyword CRUD - Start Tracking
@pytest.mark.asyncio
async def test_start_tracking_keyword_success(mock_db, mock_user, mock_project_crud, mock_rank_service, mocker):
    mocker.patch('app.services.rank_tracker_service.RankTrackerService.start_tracking_keyword', return_value={'message': 'Keyword tracking started successfully', 'keyword_id': 1})
    request = StartTrackingRequest(keyword='test keyword', search_engine='google', device='desktop', check_frequency='daily')
    result = await start_tracking_keyword(request, project_id=1, current_user=mock_user, db=mock_db)
    assert result['message'] == 'Keyword tracking started successfully'
    assert result['keyword_id'] == 1

# Test Keyword CRUD - Update Tracking Status
@pytest.mark.asyncio
async def test_update_tracking_keyword_success(mock_db, mock_user, mock_rank_service, mocker):
    mocker.patch('app.services.rank_tracker_service.RankTrackerService.pause_tracking_keyword', return_value={'message': 'Keyword tracking paused successfully'})
    request = UpdateTrackingRequest(status='paused')
    result = await update_tracking_keyword(1, request, mock_user, mock_db)
    assert result['message'] == 'Keyword tracking paused successfully'

# Test Refresh Ranking Job Flow - Manual Check
@pytest.mark.asyncio
async def test_manual_rank_check_success(mock_db, mock_user, mocker):
    mocker.patch('app.worker.rank_tracker_worker.check_single_keyword.delay', return_value=mocker.Mock(id='task_1'))
    result = await manual_rank_check(1, mock_user, mock_db)
    assert result['message'] == 'Manual rank check initiated'
    assert result['task_id'] == 'task_1'
    assert result['keyword_id'] == 1

# Test Refresh Ranking Job Flow - Bulk Check
@pytest.mark.asyncio
async def test_bulk_rank_check_success(mock_db, mock_user, mocker):
    mocker.patch('app.worker.rank_tracker_worker.bulk_keyword_check.delay', return_value=mocker.Mock(id='task_2'))
    request = BulkCheckRequest(keyword_ids=[1, 2, 3])
    result = await bulk_rank_check(request, mock_user, mock_db)
    assert result['message'] == 'Bulk rank check initiated'
    assert result['task_id'] == 'task_2'
    assert result['keyword_count'] == 3

# Additional tests for Competitor Routes would be added here
# once the relevant components are fully implemented.
