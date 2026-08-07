import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import AsyncMock

# Prevent background scanner from looping during test runs
os.environ["SCAN_INTERVAL_SECONDS"] = "86400"

from backend.main import app
from backend.models.database import Base, get_db
from backend.core.config import settings

from sqlalchemy.pool import StaticPool

@pytest.fixture(autouse=True)
def mock_fetch_ticker_globally(monkeypatch):
    monkeypatch.setattr(
        "backend.services.ingestion_service.IngestionService.fetch_ticker",
        AsyncMock(return_value=None)
    )

# Test Database URL - Priority: Environment Variable -> Config -> Default (Fallback to SQLite if PostgreSQL unavailable)
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", settings.test_database_url)

try:
    if "sqlite" in TEST_DATABASE_URL:
        engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False}, poolclass=StaticPool)
    else:
        engine = create_engine(TEST_DATABASE_URL)
        with engine.connect() as conn:
            pass
except Exception:
    TEST_DATABASE_URL = "sqlite:///:memory:"
    engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False}, poolclass=StaticPool)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    # Create the tables in the test database
    Base.metadata.create_all(bind=engine)
    yield
    # Drop the tables after the test session
    # Base.metadata.drop_all(bind=engine) # Optional: keep it for inspection if needed

@pytest.fixture
def db_session():
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)

    yield session

    session.close()
    transaction.rollback()
    connection.close()

@pytest.fixture
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
