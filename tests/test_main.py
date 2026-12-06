from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app

client = TestClient(app)


def test_app_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {
        "application": settings.app_name,
        "message": "Welcome to Task Tracker API",
        "version": "0.1.0",
    }


def test_app_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "application": settings.app_name,
    }
