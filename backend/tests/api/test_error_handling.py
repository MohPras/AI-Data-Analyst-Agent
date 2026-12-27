from fastapi.testclient import TestClient

from app.main import app
from app.services import agent_service


client = TestClient(app, raise_server_exceptions=False)


def test_validation_error_is_standardized_and_bounded():
    response = client.post("/api/v1/datasets/upload", data={})
    body = response.json()
    assert response.status_code == 422
    assert body["success"] is False
    assert body["code"] == "VALIDATION_ERROR"
    assert body["request_id"] == response.headers["x-request-id"]
    assert len(body["details"]) <= 10


def test_unknown_route_and_method_have_safe_codes():
    unknown = client.get("/api/v1/does-not-exist")
    method = client.post("/api/v1/health")
    assert unknown.status_code == 404
    assert unknown.json()["code"] == "FILE_NOT_FOUND"
    assert method.status_code == 405
    assert method.json()["code"] == "METHOD_NOT_ALLOWED"


def test_request_ids_are_present_and_distinct():
    first = client.get("/health")
    second = client.get("/health")
    assert first.headers["x-request-id"]
    assert second.headers["x-request-id"]
    assert first.headers["x-request-id"] != second.headers["x-request-id"]


def test_agent_provider_error_is_sanitized(monkeypatch):
    def fail():
        raise ValueError("GOOGLE_API_KEY=super-secret /private/internal")
    monkeypatch.setattr(agent_service, "create_data_analyst_agent", fail)
    response = client.post("/api/v1/agent/chat", json={"message": "hello"})
    assert response.status_code == 503
    assert "super-secret" not in response.text
    assert "/private/internal" not in response.text
    assert response.json()["code"] == "PROVIDER_UNAVAILABLE"


def test_download_binary_contract_remains_unchanged():
    response = client.get("/api/v1/downloads/datasets/sales.csv")
    assert response.status_code == 200
    assert response.headers["content-disposition"].startswith("attachment")
    assert response.headers["x-content-type-options"] == "nosniff"


def test_openapi_and_health_work_without_agent_initialization():
    assert client.get("/openapi.json").status_code == 200
    assert client.get("/health").json()["status"] == "healthy"
