import hashlib

import pytest
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


OPERATIONS = [
    ("descriptive_statistics", {"columns": ["quantity", "price"]}),
    ("aggregate_dataset", {"aggregations": [{"column": "price", "operation": "sum", "alias": "total_price"}]}),
    ("group_by_analysis", {"group_columns": ["product"], "aggregations": [{"column": "quantity", "operation": "sum", "alias": "total_quantity"}]}),
    ("create_calculated_column", {"new_column": "revenue", "operation": "multiply", "left": {"type": "column", "value": "quantity"}, "right": {"type": "column", "value": "price"}}),
    ("correlation_analysis", {"columns": ["quantity", "price"]}),
    ("trend_analysis", {"date_column": "date", "value_column": "price", "frequency": "monthly"}),
    ("detect_outliers", {"columns": ["price"], "method": "iqr"}),
    ("ranking_analysis", {"column": "price", "top_n": 2}),
    ("frequency_analysis", {"column": "region"}),
    ("pivot_table_analysis", {"index": ["product"], "columns": ["region"], "values": ["price"], "aggregation": "sum"}),
]


@pytest.mark.parametrize("operation,parameters", OPERATIONS)
def test_each_analysis_operation_is_available(operation, parameters):
    response = client.post("/api/v1/analysis/preview", json={"filename": "sales.csv", "operations": [{"operation": operation, "parameters": parameters, "result_name": "result"}]})
    assert response.status_code == 200, response.text
    body = response.json()["data"]
    assert "result" in body["named_results"]
    assert body["analysis_history"][0]["operation"] == operation


def test_sequential_preprocessing_analysis_and_named_result():
    response = client.post("/api/v1/analysis/preview", json={
        "filename": "sales_dirty.csv",
        "preprocessing": [
            {"operation": "handle_missing_values", "parameters": {"columns": ["quantity"], "strategy": "median"}},
            {"operation": "handle_missing_values", "parameters": {"columns": ["price"], "strategy": "mean"}},
        ],
        "operations": [
            {"operation": "create_calculated_column", "parameters": {"new_column": "revenue", "operation": "multiply", "left": {"type": "column", "value": "quantity"}, "right": {"type": "column", "value": "price"}}},
            {"operation": "group_by_analysis", "parameters": {"group_columns": ["product"], "aggregations": [{"column": "revenue", "operation": "sum", "alias": "total_revenue"}]}, "result_name": "sales_by_product"},
        ],
    })
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["working_summary"]["total_columns"] == 8
    assert "sales_by_product" in data["named_results"]
    assert [item["operation"] for item in data["preprocessing_history"]] == ["handle_missing_values", "handle_missing_values"]


def test_invalid_parameters_fail_without_filesystem_details():
    response = client.post("/api/v1/analysis/preview", json={"filename": "sales.csv", "operations": [{"operation": "frequency_analysis", "parameters": {"column": "region", "unexpected": True}}]})
    assert response.status_code == 400
    assert "filesystem" not in response.text.lower()


def test_request_isolation_and_original_integrity():
    from pathlib import Path
    path = Path(__file__).parents[2] / "storage/datasets/original/sales.csv"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    first = client.post("/api/v1/analysis/preview", json={"filename": "sales.csv", "operations": [{"operation": "create_calculated_column", "parameters": {"new_column": "temporary", "operation": "multiply", "left": {"type": "column", "value": "quantity"}, "right": {"type": "constant", "value": 2}}}]})
    second = client.post("/api/v1/analysis/preview", json={"filename": "sales.csv", "operations": [{"operation": "descriptive_statistics", "parameters": {}}]})
    assert first.status_code == second.status_code == 200
    assert "temporary" not in second.json()["data"]["working_summary"]["data_types"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
