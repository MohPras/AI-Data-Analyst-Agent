import hashlib
from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import dataset_service, dataset_upload_service


client = TestClient(app)


def _source_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "product": ["A", "B", "A", "A"],
            "quantity": [1, None, 3, 3],
            "price": [10.0, None, 10.0, 10.0],
            "date": ["2025-01-03", "2025-01-01", "2025-01-02", "2025-01-02"],
            "region": ["Jakarta", "Bandung", "Jakarta", "Jakarta"],
        }
    )


@pytest.mark.parametrize("extension", ["csv", "xlsx"])
def test_upload_to_preprocessing_preview_e2e(tmp_path: Path, monkeypatch, extension: str):
    original_dir = tmp_path / "original"
    original_dir.mkdir()
    processed_dir = tmp_path / "processed"
    processed_dir.mkdir()
    monkeypatch.setattr(dataset_service, "DATASET_DIR", original_dir)
    monkeypatch.setattr(dataset_upload_service, "DATASET_DIR", original_dir)

    frame = _source_frame()
    stream = BytesIO()
    if extension == "csv":
        frame.to_csv(stream, index=False)
        filename = "e2e_sales.csv"
    else:
        frame.to_excel(stream, index=False, engine="openpyxl")
        filename = "e2e_sales.xlsx"
    content = stream.getvalue()

    upload = client.post(
        "/api/v1/datasets/upload",
        files={"file": (filename, content, "application/octet-stream")},
    )
    assert upload.status_code == 201, upload.text
    stored_name = upload.json()["data"]["filename"]
    stored_path = original_dir / stored_name
    original_hash = hashlib.sha256(stored_path.read_bytes()).hexdigest()

    detail = client.get(f"/api/v1/datasets/{stored_name}")
    profile = client.get(f"/api/v1/datasets/{stored_name}/profile")
    assert detail.status_code == 200
    assert profile.status_code == 200
    assert detail.json()["data"]["rows"] == 4
    assert profile.json()["data"]["quality"]["duplicate_rows"] == 1

    response = client.post(
        "/api/v1/preprocessing/preview",
        json={
            "filename": stored_name,
            "preview_rows": 20,
            "operations": [
                {"operation": "remove_duplicates", "parameters": {}},
                {"operation": "handle_missing_values", "parameters": {"columns": ["quantity"], "strategy": "median"}},
                {"operation": "handle_missing_values", "parameters": {"columns": ["price"], "strategy": "mean"}},
                {"operation": "convert_data_type", "parameters": {"column": "quantity", "target_type": "integer"}},
                {"operation": "filter_dataset", "parameters": {"column": "quantity", "operator": "gt", "value": 1}},
                {"operation": "sort_dataset", "parameters": {"columns": ["date"], "ascending": True}},
            ],
        },
    )
    assert response.status_code == 200, response.text
    data = response.json()["data"]

    # Independent expected result: remove the final duplicate, fill quantity=2
    # using median([1, 3]), fill price with mean([10, 10]) = 10, filter > 1.
    assert data["rows_before"] == 4
    assert data["rows_after"] == 2
    assert data["columns_after"] == 5
    assert data["missing_values_before"] == 2
    assert data["missing_values_after"] == 0
    assert [item["operation"] for item in data["operation_history"]] == [
        "remove_duplicates", "handle_missing_values", "handle_missing_values",
        "convert_data_type", "filter_dataset", "sort_dataset",
    ]
    assert [row["product"] for row in data["records"]] == ["B", "A"]
    assert [row["quantity"] for row in data["records"]] == [2, 3]
    assert [row["date"] for row in data["records"]] == ["2025-01-01", "2025-01-02"]
    assert all(row["price"] == 10.0 for row in data["records"])

    profile_after = client.get(f"/api/v1/datasets/{stored_name}/profile")
    assert profile_after.status_code == 200
    assert profile_after.json()["data"]["quality"]["duplicate_rows"] == 1
    assert hashlib.sha256(stored_path.read_bytes()).hexdigest() == original_hash
    assert list(processed_dir.iterdir()) == []
