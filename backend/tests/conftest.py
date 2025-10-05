import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker, Session
from pathlib import Path

from app.main import app
from app.core import dependencies as core_deps
from app.db.base import Base
from app.auth import actions as auth_actions, security as auth_security
from app.crud import project as project_crud
from app.schemas.user import UserCreate

# --- Test DB setup ---
# Use an in-memory SQLite database for testing to avoid file I/O
# StaticPool ensures the same connection is reused so the in-memory schema persists across sessions
engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="session", autouse=True)
def setup_db():
    """Session-wide fixture to create and drop the test database."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def db() -> Session:
    """Fixture for a clean database session for each test function."""
    db_session = TestingSessionLocal()
    try:
        yield db_session
    finally:
        db_session.close()

@pytest.fixture(scope="function")
def client(db: Session) -> TestClient:
    """Fixture for the FastAPI test client with a test database override."""
    def get_test_db():
        yield db

    app.dependency_overrides[core_deps.get_db] = get_test_db
    yield TestClient(app)
    app.dependency_overrides.clear()

@pytest.fixture(scope="function")
def normal_user_token_headers(client: TestClient, db: Session) -> dict[str, str]:
    """Fixture for getting a normal user's auth headers."""
    email = "test@example.com"
    user = auth_actions.get_user_by_email(db, email=email)
    if not user:
        user_in = UserCreate(email=email, password="password")
        user = auth_actions.create_user(db, user=user_in)
        db.commit()
    
    token = auth_security.create_access_token(subject=user.email)
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture(scope="function")
def created_project_id(db: Session, normal_user_token_headers: dict[str, str]) -> int:
    """Fixture for creating a project owned by the normal user."""
    email = "test@example.com"
    user = auth_actions.get_user_by_email(db, email=email)
    project = project_crud.create_project(db, user_id=user.id, name="Test Project")
    db.commit()
    return project.id
