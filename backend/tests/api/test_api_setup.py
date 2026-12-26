from fastapi.testclient import TestClient

from app.main import app
from app.core.config import (
    APP_NAME,
    APP_VERSION,
    APP_ENV,
    FRONTEND_URL,
)

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["message"] == f"Welcome to {APP_NAME}"


def test_existing_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["service"] == APP_NAME


def test_versioned_health_endpoint():
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "service": APP_NAME,
        "version": APP_VERSION,
        "environment": APP_ENV,
    }


def test_swagger_documentation():
    response = client.get("/docs")

    assert response.status_code == 200


def test_redoc_documentation():
    response = client.get("/redoc")

    assert response.status_code == 200


def test_openapi_schema():
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert "/api/v1/health" in response.json()["paths"]


def test_invalid_endpoint():
    response = client.get("/api/v1/invalid")

    assert response.status_code == 404


def test_invalid_http_method():
    response = client.post("/api/v1/health")

    assert response.status_code == 405


def test_cors_configuration():
    response = client.options(
        "/api/v1/health",
        headers={
            "Origin": FRONTEND_URL,
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert (
        response.headers["access-control-allow-origin"]
        == FRONTEND_URL
    )