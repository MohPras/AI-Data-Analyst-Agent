import hashlib
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)
DATASET = Path(__file__).parents[2] / "storage/datasets/original/sales_dirty.csv"


def test_preview_runs_sequential_operations_and_is_bounded():
    original_hash = hashlib.sha256(DATASET.read_bytes()).hexdigest()
    response = client.post(
        "/api/v1/preprocessing/preview",
        json={
            "filename": "sales_dirty.csv",
            "preview_rows": 3,
            "operations": [
                {"operation": "remove_duplicates", "parameters": {}},
                {"operation": "handle_missing_values", "parameters": {"columns": ["quantity"], "strategy": "median"}},
                {"operation": "sort_dataset", "parameters": {"columns": ["quantity"], "ascending": False}},
            ],
        },
    )
    assert response.status_code == 200
    body = response.json()["data"]
    assert body["preview_rows"] == 3
    assert body["rows_after"] <= body["rows_before"]
    assert [item["operation"] for item in body["operation_history"]] == [
        "remove_duplicates", "handle_missing_values", "sort_dataset"
    ]
    assert all("NaN" not in str(value) for value in body["records"])
    assert hashlib.sha256(DATASET.read_bytes()).hexdigest() == original_hash


def test_preview_supports_column_and_filter_operations():
    response = client.post(
        "/api/v1/preprocessing/preview",
        json={
            "filename": "sales.csv",
            "operations": [
                {"operation": "select_columns", "parameters": {"columns": ["product", "quantity"]}},
                {"operation": "filter_dataset", "parameters": {"column": "quantity", "operator": "gt", "value": 2}},
                {"operation": "rename_columns", "parameters": {"mapping": {"quantity": "units"}}},
            ],
            "preview_rows": 20,
        },
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["column_names"] == ["product", "units"]
    assert all(record["units"] > 2 for record in data["records"])


def test_preview_rejects_invalid_operation_parameters_without_persistence():
    processed = Path(__file__).parents[2] / "storage/datasets/processed"
    before = set(processed.glob("*"))
    response = client.post(
        "/api/v1/preprocessing/preview",
        json={"filename": "sales.csv", "operations": [{"operation": "drop_columns", "parameters": {"columns": ["missing"]}}]},
    )
    assert response.status_code == 400
    assert set(processed.glob("*")) == before


def test_preview_rejects_path_traversal_and_missing_dataset():
    traversal = client.post("/api/v1/preprocessing/preview", json={"filename": "../sales.csv", "operations": [{"operation": "remove_duplicates", "parameters": {}}]})
    missing = client.post("/api/v1/preprocessing/preview", json={"filename": "missing.csv", "operations": [{"operation": "remove_duplicates", "parameters": {}}]})
    assert traversal.status_code == 400
    assert missing.status_code == 404


def test_preview_enforces_operation_and_preview_limits():
    too_many = client.post("/api/v1/preprocessing/preview", json={"filename": "sales.csv", "operations": [{"operation": "remove_duplicates", "parameters": {}}] * 21})
    too_many_rows = client.post("/api/v1/preprocessing/preview", json={"filename": "sales.csv", "preview_rows": 21, "operations": [{"operation": "remove_duplicates", "parameters": {}}]})
    assert too_many.status_code == 422
    assert too_many_rows.status_code == 422


def test_preview_rejects_unexpected_parameters():
    response = client.post(
        "/api/v1/preprocessing/preview",
        json={
            "filename": "sales.csv",
            "operations": [{"operation": "remove_duplicates", "parameters": {"arbitrary": "value"}}],
        },
    )
    assert response.status_code == 400
    assert "filesystem" not in response.text.lower()


def test_preview_supports_empty_result_without_persistent_output():
    response = client.post(
        "/api/v1/preprocessing/preview",
        json={
            "filename": "sales.csv",
            "operations": [{"operation": "filter_dataset", "parameters": {"column": "quantity", "operator": "gt", "value": 10**9}}],
            "preview_rows": 1,
        },
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["rows_after"] == 0
    assert data["records"] == []
    assert data["preview_rows"] == 0
