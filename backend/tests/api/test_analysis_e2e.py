import hashlib
from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import dataset_service, dataset_upload_service


client = TestClient(app)


@pytest.mark.parametrize("extension", ["csv", "xlsx"])
def test_analysis_upload_e2e(tmp_path: Path, monkeypatch, extension: str):
    storage = tmp_path / "original"
    storage.mkdir()
    processed = tmp_path / "processed"
    processed.mkdir()
    monkeypatch.setattr(dataset_service, "DATASET_DIR", storage)
    monkeypatch.setattr(dataset_upload_service, "DATASET_DIR", storage)
    frame = pd.DataFrame({"product": ["A", "B", "A"], "quantity": [2, 3, 2], "price": [10.0, 20.0, 10.0], "region": ["J", "B", "J"], "date": ["2025-01-01", "2025-01-02", "2025-01-01"]})
    stream = BytesIO()
    filename = f"analysis_e2e.{extension}"
    if extension == "csv": frame.to_csv(stream, index=False)
    else: frame.to_excel(stream, index=False, engine="openpyxl")
    upload = client.post("/api/v1/datasets/upload", files={"file": (filename, stream.getvalue(), "application/octet-stream")})
    assert upload.status_code == 201
    stored = upload.json()["data"]["filename"]
    path = storage / stored
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    response = client.post("/api/v1/analysis/preview", json={"filename": stored, "operations": [
        {"operation": "create_calculated_column", "parameters": {"new_column": "revenue", "operation": "multiply", "left": {"type": "column", "value": "quantity"}, "right": {"type": "column", "value": "price"}}},
        {"operation": "group_by_analysis", "parameters": {"group_columns": ["product"], "aggregations": [{"column": "revenue", "operation": "sum", "alias": "total_revenue"}]}, "result_name": "by_product"},
    ]})
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["named_results"]["by_product"]
    assert data["working_summary"]["total_columns"] == 6
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    assert list(processed.iterdir()) == []
