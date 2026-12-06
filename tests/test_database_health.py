
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.session import get_db
from app.main import app


def create_mock_db():
    return AsyncMock(spec=AsyncSession)


async def override_get_db():
    yield create_mock_db()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


def test_database_health_success():
    mock_db = create_mock_db()
    mock_db.execute.return_value = None

    async def override_success():
        yield mock_db

    app.dependency_overrides[get_db] = override_success

    response = client.get("/health/database")

    assert response.status_code == 200
    assert response.json() == {"database": "connected"}
    mock_db.execute.assert_called_once()


def test_database_health_failure():
    mock_db = create_mock_db()
    mock_db.execute.side_effect = SQLAlchemyError("Database connection failed")

    async def override_failure():
        yield mock_db

    app.dependency_overrides[get_db] = override_failure

    response = client.get("/health/database")

    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}
    mock_db.execute.assert_called_once()


def teardown_module():
    app.dependency_overrides.clear()
