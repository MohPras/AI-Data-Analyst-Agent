from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_operator_registry_api_returns_central_registry():
    response = client.get("/api/v1/workflows/operators")
    assert response.status_code == 200
    assert len(response.json()["data"]["operators"]) == 32


def test_manual_submission_rejects_invalid_canonical_workflow():
    response = client.post("/api/v1/workflows/submit", json={"workflow": {"schema_version": "1.0"}})
    assert response.status_code == 422


def test_missing_approval_rejects_execution():
    response = client.post("/api/v1/workflows/missing/1/execute", json={"expected_revision": 1})
    assert response.status_code == 404
