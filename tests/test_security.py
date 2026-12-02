import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.security import (
    security_middleware,
    submissions,
)


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv(
        "DASHBOARD_AUTH_REQUIRED", "true"
    )
    monkeypatch.setenv(
        "DASHBOARD_USERNAME", "admin"
    )
    monkeypatch.setenv(
        "DASHBOARD_PASSWORD", "test-password"
    )

    submissions.clear()

    app = FastAPI()
    app.middleware("http")(security_middleware)

    @app.get("/")
    def home():
        return {"status": "ok"}

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.post("/api/test")
    def submit():
        return {"accepted": True}

    with TestClient(app) as test_client:
        yield test_client

    submissions.clear()


def test_unauthenticated_access(client):
    response = client.get("/")
    assert response.status_code == 401


def test_valid_credentials(client):
    response = client.get(
        "/", auth=("admin", "test-password")
    )
    assert response.status_code == 200


def test_invalid_password(client):
    response = client.get(
        "/", auth=("admin", "incorrect")
    )
    assert response.status_code == 401


def test_invalid_username(client):
    response = client.get(
        "/", auth=("unknown", "test-password")
    )
    assert response.status_code == 401


def test_malformed_authorization(client):
    response = client.get(
        "/", headers={"Authorization": "Basic !!!"}
    )
    assert response.status_code == 401


def test_health_endpoint(client):
    assert client.get("/api/health").status_code == 200


def test_security_headers(client):
    response = client.get(
        "/", auth=("admin", "test-password")
    )

    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Cache-Control"] == "no-store"


def test_rate_limit(client):
    for _ in range(10):
        response = client.post(
            "/api/test",
            auth=("admin", "test-password"),
        )
        assert response.status_code == 200

    response = client.post(
        "/api/test",
        auth=("admin", "test-password"),
    )

    assert response.status_code == 429
    assert "Retry-After" in response.headers


def test_missing_password_fails_closed(client, monkeypatch):
    monkeypatch.delenv("DASHBOARD_PASSWORD", raising=False)

    response = client.get(
        "/", auth=("admin", "test-password")
    )

    assert response.status_code == 401
