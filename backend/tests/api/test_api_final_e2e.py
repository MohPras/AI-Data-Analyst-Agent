import hashlib
from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import dataset_service, dataset_upload_service
from app.tools.dataset import DATASET_TOOLS
from app.tools.statistics import calculate_mean


client = TestClient(app)


@pytest.mark.parametrize("extension", ["csv", "xlsx"])
def test_final_api_pipeline_csv_xlsx(tmp_path: Path, monkeypatch, extension: str):
    storage = tmp_path / "original"
    storage.mkdir()
    monkeypatch.setattr(dataset_service, "DATASET_DIR", storage)
    monkeypatch.setattr(dataset_upload_service, "DATASET_DIR", storage)
    frame = pd.DataFrame({"product": ["A", "B", "A"], "quantity": [2, 3, 2], "price": [10.0, 20.0, 10.0], "region": ["J", "B", "J"], "date": ["2025-01-01", "2025-01-02", "2025-01-01"]})
    stream = BytesIO()
    filename = f"final_e2e.{extension}"
    if extension == "csv":
        frame.to_csv(stream, index=False)
    else:
        frame.to_excel(stream, index=False, engine="openpyxl")
    uploaded = stream.getvalue()
    upload = client.post("/api/v1/datasets/upload", files={"file": (filename, uploaded, "application/octet-stream")})
    assert upload.status_code == 201
    stored = upload.json()["data"]["filename"]
    source = storage / stored
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    assert client.get("/api/v1/datasets").status_code == 200
    assert client.get(f"/api/v1/datasets/{stored}").status_code == 200
    assert client.get(f"/api/v1/datasets/{stored}/profile").status_code == 200

    preprocessing = client.post("/api/v1/preprocessing/preview", json={"filename": stored, "operations": [{"operation": "sort_dataset", "parameters": {"columns": ["date"], "ascending": True}}]})
    assert preprocessing.status_code == 200
    analysis = client.post("/api/v1/analysis/preview", json={"filename": stored, "operations": [{"operation": "create_calculated_column", "parameters": {"new_column": "revenue", "operation": "multiply", "left": {"type": "column", "value": "quantity"}, "right": {"type": "column", "value": "price"}}}, {"operation": "group_by_analysis", "parameters": {"group_columns": ["product"], "aggregations": [{"column": "revenue", "operation": "sum", "alias": "total_revenue"}]}, "result_name": "by_product"}]})
    assert analysis.status_code == 200
    assert sorted(item["total_revenue"] for item in analysis.json()["data"]["named_results"]["by_product"]) == [40.0, 60.0]
    visualization = client.post("/api/v1/visualization/preview", json={"filename": stored, "analysis": [{"operation": "group_by_analysis", "parameters": {"group_columns": ["product"], "aggregations": [{"column": "price", "operation": "sum", "alias": "total_price"}]}, "result_name": "by_product"}], "visualizations": [{"operation": "create_bar_chart", "parameters": {"x_column": "product", "y_column": "total_price", "source_reference": "by_product"}}]})
    assert visualization.status_code == 200
    assert visualization.json()["data"]["charts"][0]["chart_type"] == "bar"
    downloaded = client.get(f"/api/v1/downloads/datasets/{stored}")
    assert downloaded.status_code == 200
    assert downloaded.content == uploaded
    assert hashlib.sha256(source.read_bytes()).hexdigest() == digest


def test_deterministic_actual_registered_tools_without_gemini():
    assert len(DATASET_TOOLS) == 5
    assert calculate_mean.invoke({"numbers": [10, 20, 30, 40, 50]}) == 30.0
    assert "sales.csv" in DATASET_TOOLS[0].invoke({})
    assert DATASET_TOOLS[2].invoke({"filename": "sales.csv", "rows": 2})


def test_failure_recovery_and_request_isolation():
    failed = client.post("/api/v1/visualization/preview", json={"filename": "sales.csv", "visualizations": [{"operation": "create_bar_chart", "parameters": {"x_column": "bad", "y_column": "price"}}]})
    valid = client.post("/api/v1/visualization/preview", json={"filename": "sales.csv", "visualizations": [{"operation": "create_histogram", "parameters": {"column": "price"}}]})
    assert failed.status_code == 400
    assert failed.json()["success"] is False
    assert failed.json()["request_id"] == failed.headers["x-request-id"]
    assert valid.status_code == 200
