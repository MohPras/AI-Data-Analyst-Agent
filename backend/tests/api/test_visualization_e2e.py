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
def test_visualization_upload_e2e(tmp_path: Path, monkeypatch, extension: str):
    storage = tmp_path / "original"
    storage.mkdir()
    monkeypatch.setattr(dataset_service, "DATASET_DIR", storage)
    monkeypatch.setattr(dataset_upload_service, "DATASET_DIR", storage)
    frame = pd.DataFrame({"product": ["A", "B", "A"], "quantity": [2, 3, 2], "price": [10.0, 20.0, 10.0], "region": ["J", "B", "J"]})
    stream = BytesIO()
    filename = f"visualization_e2e.{extension}"
    if extension == "csv":
        frame.to_csv(stream, index=False)
    else:
        frame.to_excel(stream, index=False, engine="openpyxl")
    upload = client.post("/api/v1/datasets/upload", files={"file": (filename, stream.getvalue(), "application/octet-stream")})
    assert upload.status_code == 201
    stored = upload.json()["data"]["filename"]
    path = storage / stored
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    response = client.post("/api/v1/visualization/preview", json={"filename": stored, "analysis": [{"operation": "group_by_analysis", "parameters": {"group_columns": ["product"], "aggregations": [{"column": "price", "operation": "sum", "alias": "total_price"}]}, "result_name": "by_product"}], "visualizations": [{"operation": "create_bar_chart", "parameters": {"x_column": "product", "y_column": "total_price", "source_reference": "by_product"}}]})
    assert response.status_code == 200, response.text
    chart = response.json()["data"]["charts"][0]
    assert chart["chart_type"] == "bar"
    assert chart["metadata"]["plotted_row_count"] == 2
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    assert not (tmp_path / "processed").exists()
