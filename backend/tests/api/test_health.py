"""Tests for health check endpoints."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def unauthenticated_client():
    """Client without database override — tests health endpoints independently."""
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


def test_health_live(unauthenticated_client):
    """Liveness probe always returns 200."""
    response = unauthenticated_client.get("/health/live")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "alive"
    assert "timestamp" in data


def test_health_returns_json(unauthenticated_client):
    """Health endpoint returns JSON."""
    response = unauthenticated_client.get("/health")
    assert response.headers["content-type"] == "application/json"


def test_security_headers_present(unauthenticated_client):
    """Security middleware adds required headers."""
    response = unauthenticated_client.get("/health/live")
    assert "x-frame-options" in response.headers
    assert "x-content-type-options" in response.headers
    assert response.headers["x-content-type-options"] == "nosniff"


def test_request_id_header(unauthenticated_client):
    """Request ID is returned in response headers."""
    response = unauthenticated_client.get("/health/live")
    assert "x-request-id" in response.headers


def test_request_id_propagated(unauthenticated_client):
    """Client-supplied request ID is propagated in the response."""
    custom_id = "test-request-12345"
    response = unauthenticated_client.get(
        "/health/live", headers={"X-Request-ID": custom_id}
    )
    assert response.headers.get("x-request-id") == custom_id
