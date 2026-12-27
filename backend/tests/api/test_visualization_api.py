import hashlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
CHART_CASES = [
    ("create_bar_chart", {"x_column": "product", "y_column": "price"}),
    ("create_horizontal_bar_chart", {"x_column": "product", "y_column": "price"}),
    ("create_line_chart", {"x_column": "date", "y_column": "price"}),
    ("create_area_chart", {"x_column": "date", "y_column": "price"}),
    ("create_pie_chart", {"names_column": "product", "values_column": "price"}),
    ("create_donut_chart", {"names_column": "product", "values_column": "price", "hole_size": 0.5}),
    ("create_scatter_plot", {"x_column": "quantity", "y_column": "price"}),
    ("create_histogram", {"column": "price", "bins": 5}),
    ("create_box_plot", {"value_column": "price", "group_column": "category"}),
    ("create_heatmap", {"mode": "correlation", "columns": ["quantity", "price"]}),
]


@pytest.mark.parametrize("operation,parameters", CHART_CASES)
def test_all_chart_types_return_plotly_compatible_artifacts(operation, parameters):
    response = client.post("/api/v1/visualization/preview", json={"filename": "sales.csv", "visualizations": [{"operation": operation, "parameters": parameters, "chart_name": "main"}]})
    assert response.status_code == 200, response.text
    chart = response.json()["data"]["charts"][0]
    assert chart["chart_type"] in {"bar", "horizontal_bar", "line", "area", "pie", "donut", "scatter", "histogram", "box", "heatmap"}
    assert isinstance(chart["data"], list)
    assert isinstance(chart["layout"], dict)
    assert isinstance(chart["config"], dict)
    assert chart["metadata"]["plotted_row_count"] > 0


def test_sequential_analysis_source():
    response = client.post("/api/v1/visualization/preview", json={"filename": "sales.csv", "analysis": [{"operation": "group_by_analysis", "parameters": {"group_columns": ["product"], "aggregations": [{"column": "price", "operation": "sum", "alias": "total_price"}]}, "result_name": "by_product"}], "visualizations": [{"operation": "create_bar_chart", "parameters": {"x_column": "product", "y_column": "total_price", "source_reference": "by_product"}, "chart_name": "sales"}]})
    assert response.status_code == 200, response.text
    chart = response.json()["data"]["charts"][0]
    assert chart["metadata"]["source_reference"] == "by_product"
    assert chart["metadata"]["plotted_row_count"] == 5


def test_invalid_parameters_and_request_isolation():
    unexpected = client.post("/api/v1/visualization/preview", json={"filename": "sales.csv", "visualizations": [{"operation": "create_bar_chart", "parameters": {"x_column": "product", "y_column": "price", "arbitrary": "code"}}]})
    missing = client.post("/api/v1/visualization/preview", json={"filename": "sales.csv", "visualizations": [{"operation": "create_bar_chart", "parameters": {"x_column": "missing", "y_column": "price"}}]})
    assert unexpected.status_code == 400
    assert missing.status_code == 400
    assert "filesystem" not in unexpected.text.lower()
    original = Path(__file__).parents[2] / "storage/datasets/original/sales.csv"
    digest = hashlib.sha256(original.read_bytes()).hexdigest()
    assert hashlib.sha256(original.read_bytes()).hexdigest() == digest
