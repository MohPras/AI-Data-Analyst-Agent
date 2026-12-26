import hashlib
import json
from pathlib import Path

import pandas as pd

from app.services import analysis_service, visualization_service
from app.services.dataset_service import load_dataset
from app.services.preprocessing_context import PreprocessingContext
from app.tools.analysis import create_analysis_tool_registry
from app.tools.preprocessing import create_preprocessing_tool_registry
from app.tools.visualization import create_visualization_tool_registry


def _digest(filename: str) -> str:
    return hashlib.sha256(Path("storage/datasets/original", filename).read_bytes()).hexdigest()


def _assert_chart(response: dict, chart_type: str, expected_x=None, expected_y=None) -> None:
    assert response["status"] == "success"
    assert response["chart_type"] == chart_type
    assert response["chart_id"]
    artifact = response["_artifact"]
    if expected_x is not None:
        assert artifact["data"][0]["x"] == expected_x
    if expected_y is not None:
        assert artifact["data"][0]["y"] == expected_y
    json.dumps(response, allow_nan=False)


def _with_artifact(context, response):
    response = dict(response)
    response["_artifact"] = context.get_chart_artifact(response["chart_id"])
    return response


def test_workflow_a_clean_sales_group_rank_and_export(tmp_path, monkeypatch):
    original_hash = _digest("sales_dirty.csv")
    monkeypatch.setattr(visualization_service, "CHART_DIR", tmp_path)
    context = PreprocessingContext("sales_dirty.csv")
    preprocessing = create_preprocessing_tool_registry(context)
    analysis = create_analysis_tool_registry(context)
    charts = create_visualization_tool_registry(context)

    preprocessing["remove_duplicates"].invoke({})
    preprocessing["handle_missing_values"].invoke({"columns": ["quantity", "price"], "strategy": "median"})
    preprocessing["handle_missing_values"].invoke({"columns": ["region"], "strategy": "mode"})
    analysis["create_calculated_column"].invoke({"new_column":"revenue", "operation":"multiply", "left":{"type":"column","value":"quantity"}, "right":{"type":"column","value":"price"}})
    grouped_response = analysis["group_by_analysis"].invoke({"group_columns":["product"],"aggregations":[{"column":"revenue","operation":"sum","alias":"total_revenue"}]})
    grouped = context.get_analysis_result("group_by_analysis")
    expected = {"Laptop": 25_500_000.0, "Mouse": 2_250_000.0, "Keyboard": 3_150_000.0, "Monitor": 8_400_000.0, "Headset": 2_700_000.0}
    assert grouped_response["metadata"]["rows"] == 5
    assert grouped.set_index("product")["total_revenue"].to_dict() == expected
    ranked = analysis_service.ranking_analysis(grouped, "total_revenue", top_n=5)
    context.save_analysis_result("ranked_products", ranked)
    assert ranked.iloc[0]["product"] == "Laptop"

    bar = _with_artifact(context, charts["create_bar_chart"].invoke({"x_column":"product","y_column":"total_revenue","source_reference":"ranked_products"}))
    horizontal = _with_artifact(context, charts["create_horizontal_bar_chart"].invoke({"x_column":"product","y_column":"total_revenue","source_reference":"ranked_products"}))
    assert bar["_artifact"]["data"][0]["x"] == ranked["product"].tolist()
    assert bar["_artifact"]["data"][0]["y"] == ranked["total_revenue"].tolist()
    assert horizontal["_artifact"]["data"][0]["orientation"] == "h"
    exported = charts["export_chart"].invoke({"chart_id":bar["chart_id"],"output_format":"json","filename":"workflow_a_bar.json"})
    exported_path = tmp_path / exported["metadata"]["filename"]
    assert exported_path.exists()
    assert json.loads(exported_path.read_text())["chart_type"] == "bar"
    assert _digest("sales_dirty.csv") == original_hash


def test_workflow_b_time_series_from_named_trend_result():
    original = _digest("sales.csv")
    context = PreprocessingContext("sales.csv")
    preprocessing = create_preprocessing_tool_registry(context)
    analysis = create_analysis_tool_registry(context)
    charts = create_visualization_tool_registry(context)
    preprocessing["convert_data_type"].invoke({"column":"date","target_type":"datetime"})
    analysis["create_calculated_column"].invoke({"new_column":"revenue","operation":"multiply","left":{"type":"column","value":"quantity"},"right":{"type":"column","value":"price"}})
    trend_response = analysis["trend_analysis"].invoke({"date_column":"date","value_column":"revenue","frequency":"daily"})
    trend = context.get_analysis_result("trend_analysis")
    expected = (context.get_dataframe()["quantity"] * context.get_dataframe()["price"]).tolist()
    assert trend["value"].tolist() == expected
    assert trend["period"].is_monotonic_increasing
    line = _with_artifact(context, charts["create_line_chart"].invoke({"x_column":"period","y_column":"value","source_reference":"trend_analysis"}))
    area = _with_artifact(context, charts["create_area_chart"].invoke({"x_column":"period","y_column":"value","source_reference":"trend_analysis"}))
    assert line["_artifact"]["chart_type"] == "line" and area["_artifact"]["chart_type"] == "area"
    assert line["_artifact"]["data"][0]["y"] == expected
    assert area["_artifact"]["data"][0]["fill"] == "tozeroy"
    assert _digest("sales.csv") == original


def test_workflow_c_category_distribution_from_group_result():
    context = PreprocessingContext("sales.csv")
    analysis = create_analysis_tool_registry(context)
    charts = create_visualization_tool_registry(context)
    analysis["group_by_analysis"].invoke({"group_columns":["category"],"aggregations":[{"column":"quantity","operation":"sum","alias":"total_quantity"}]})
    grouped = context.get_analysis_result("group_by_analysis")
    assert grouped.set_index("category")["total_quantity"].to_dict() == {"Accessories": 30, "Electronics": 8}
    pie = _with_artifact(context, charts["create_pie_chart"].invoke({"names_column":"category","values_column":"total_quantity","source_reference":"group_by_analysis"}))
    donut = _with_artifact(context, charts["create_donut_chart"].invoke({"names_column":"category","values_column":"total_quantity","source_reference":"group_by_analysis","hole_size":0.5}))
    assert pie["_artifact"]["data"][0]["labels"] == ["Accessories", "Electronics"]
    assert pie["_artifact"]["data"][0]["values"] == [30, 8]
    assert donut["_artifact"]["data"][0]["hole"] == 0.5


def test_workflow_d_statistical_visualization():
    context = PreprocessingContext("sales.csv")
    analysis = create_analysis_tool_registry(context)
    charts = create_visualization_tool_registry(context)
    correlation = analysis["correlation_analysis"].invoke({"columns":["quantity","price"]})
    matrix = correlation["result"]["correlation_matrix"]
    assert matrix["quantity"]["quantity"] == 1.0
    heat = _with_artifact(context, charts["create_heatmap"].invoke({"columns":["quantity","price"]}))
    scatter = _with_artifact(context, charts["create_scatter_plot"].invoke({"x_column":"quantity","y_column":"price"}))
    histogram = _with_artifact(context, charts["create_histogram"].invoke({"column":"quantity","bins":5}))
    box = _with_artifact(context, charts["create_box_plot"].invoke({"value_column":"quantity"}))
    assert heat["_artifact"]["chart_type"] == "heatmap"
    assert scatter["_artifact"]["data"][0]["x"] == [2, 5, 3, 2, 4, 1, 10, 3, 6, 2]
    assert histogram["_artifact"]["chart_type"] == "histogram"
    assert box["_artifact"]["chart_type"] == "box"


def test_workflow_e_pivot_result_to_matrix_heatmap():
    context = PreprocessingContext("sales.csv")
    analysis = create_analysis_tool_registry(context)
    charts = create_visualization_tool_registry(context)
    analysis["create_calculated_column"].invoke({"new_column":"revenue","operation":"multiply","left":{"type":"column","value":"quantity"},"right":{"type":"column","value":"price"}})
    analysis["pivot_table_analysis"].invoke({"index":["product"],"columns":["region"],"values":["revenue"],"aggregation":"sum","fill_value":0})
    pivot = context.get_analysis_result("pivot_table_analysis")
    assert len(pivot) == 5 and pivot.columns.is_unique
    assert pivot.filter(like="Jakarta").sum().sum() > 0
    heat = _with_artifact(context, charts["create_heatmap"].invoke({"mode":"matrix","source_reference":"pivot_table_analysis"}))
    assert heat["_artifact"]["chart_type"] == "heatmap"
    json.dumps(heat, allow_nan=False)
    assert len(context.get_chart_artifacts()) == 1
