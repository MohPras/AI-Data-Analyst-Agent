import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

from app.services import analysis_service as service
from app.services.preprocessing_context import PreprocessingContext
from app.services.preprocessing_service import save_processed_dataset
from app.tools.analysis import create_analysis_tool_registry
from app.tools.preprocessing import create_preprocessing_tool_registry


def frame():
    return pd.DataFrame({
        "date": pd.to_datetime(["2025-01-01", "2025-01-02", "2025-02-01", "2025-02-02"]),
        "product": ["A", "A", "B", "B"], "region": ["J", "B", "J", "B"],
        "quantity": [2, 4, 3, 5], "price": [10.0, 10.0, 20.0, 20.0],
    })


def test_group_by_supported_aggregations_and_validation():
    df = pd.DataFrame({"group": ["A", "A", "B"], "value": [1.0, 3.0, 2.0]})
    result = service.group_by_analysis(df, ["group"], [{"column": "value", "operation": op} for op in ["sum", "count", "size", "mean", "median", "min", "max", "std", "var", "nunique", "first", "last"]])
    assert result.loc[result["group"] == "A", "value_sum"].item() == 4
    assert result.loc[result["group"] == "A", "value_count"].item() == 2
    with pytest.raises(ValueError): service.group_by_analysis(df, [], [{"column": "value", "operation": "sum"}])
    with pytest.raises(ValueError): service.group_by_analysis(df, ["group", "group"], [{"column": "value", "operation": "sum"}])
    with pytest.raises(ValueError): service.group_by_analysis(df, ["group"], [{"column": "value", "operation": "bad"}])
    with pytest.raises(ValueError): service.group_by_analysis(df, ["group"], [{"column": "value", "operation": "sum", "alias": "group"}])


@pytest.mark.parametrize("operation", ["add", "subtract", "multiply", "divide", "floor_divide", "modulo", "power", "percentage"])
def test_calculated_column_operations(operation):
    df = pd.DataFrame({"a": [10.0, 20.0], "b": [2.0, 4.0]})
    result = service.create_calculated_column(df, "out", operation, {"type": "column", "value": "a"}, {"type": "column", "value": "b"})
    assert "out" in result and "out" not in df
    assert result["out"].notna().all()


def test_calculated_unary_domain_overwrite_and_division_safety():
    df = pd.DataFrame({"a": [4.0, 0.0, -1.0]})
    assert service.create_calculated_column(df, "abs", "absolute", {"type": "column", "value": "a"})["abs"].tolist() == [4.0, 0.0, 1.0]
    sqrt = service.create_calculated_column(df, "sqrt", "square_root", {"type": "column", "value": "a"})
    assert pd.isna(sqrt.loc[2, "sqrt"])
    divided = service.create_calculated_column(df, "div", "divide", {"type": "column", "value": "a"}, {"type": "constant", "value": 0})
    assert not (divided["div"] == float("inf")).any()
    with pytest.raises(ValueError): service.create_calculated_column(df, "a", "add", {"type": "column", "value": "a"}, {"type": "constant", "value": 1})
    with pytest.raises(ValueError): service.create_calculated_column(df, "x", "eval", {"type": "column", "value": "a"})


def test_correlation_constant_insufficient_and_json_safe():
    df = pd.DataFrame({"a": [1, 2, 3], "b": [2, 4, 6], "constant": [1, 1, 1], "flag": [True, False, True]})
    result = service.correlation_analysis(df, ["a", "b", "constant"])
    assert result["correlation_pairs"][1]["coefficient"] is None
    json.dumps(result, allow_nan=False)
    with pytest.raises(ValueError): service.correlation_analysis(df, ["a"], min_periods=2)
    with pytest.raises(ValueError): service.correlation_analysis(df, ["flag", "a"])


@pytest.mark.parametrize("frequency", ["daily", "weekly", "monthly", "quarterly", "yearly"])
def test_trend_frequencies_and_invalid_dates(frequency):
    df = pd.DataFrame({"date": ["2025-01-01", "invalid", "2025-02-01"], "value": [10, 20, 30]})
    result = service.trend_analysis(df, "date", "value", frequency)
    assert list(result.columns) == ["period", "value", "absolute_change", "percentage_change"]
    expected_periods = 1 if frequency in {"quarterly", "yearly"} else 2
    assert len(result) == expected_periods
    assert pd.isna(result.iloc[0]["percentage_change"])
    if expected_periods > 1:
        assert result.iloc[1]["percentage_change"] == pytest.approx(200.0)
    with pytest.raises(ValueError): service.trend_analysis(df, "date", "value", "hourly")


def test_outlier_bounds_and_unique_rows():
    df = pd.DataFrame({"a": [1, 2, 3, 100], "b": [1, 2, 3, 100]})
    result = service.detect_outliers(df, ["a", "b"], method="iqr")
    assert result["total_outlier_rows"] == 1
    assert result["outlier_summary"]["a"]["outlier_count"] == 1
    with pytest.raises(ValueError): service.detect_outliers(df, ["a"], method="bad")
    with pytest.raises(ValueError): service.detect_outliers(df, ["a"], zscore_threshold=0)


def test_ranking_directions_ties_and_frequency_denominator():
    df = pd.DataFrame({"name": ["a", "b", "c"], "value": [2, 2, 1]})
    assert service.ranking_analysis(df, "value", 1, "top").iloc[0]["value"] == 2
    assert service.ranking_analysis(df, "value", 1, "bottom").iloc[0]["value"] == 1
    frequency = service.frequency_analysis(pd.DataFrame({"x": ["a", "a", "b", None]}), "x", top_n=1)
    assert frequency.iloc[0]["frequency"] == 2
    assert frequency.iloc[0]["percentage"] == pytest.approx(2 / 3 * 100)


def test_pivot_flattening_fill_and_validation():
    df = frame()
    result = service.pivot_table_analysis(df, ["product"], ["region"], ["quantity", "price"], fill_value=0, margins=True)
    assert result.columns.is_unique
    assert any("quantity" in column for column in result.columns)
    with pytest.raises(ValueError): service.pivot_table_analysis(df, ["missing"], ["region"], ["quantity"])


def test_all_tools_schema_named_result_isolation_and_json_safe():
    first = PreprocessingContext("sales_dirty.csv")
    second = PreprocessingContext("sales_dirty.csv")
    registry = create_analysis_tool_registry(first)
    assert len(registry) == 10
    for tool in registry.values():
        assert tool.args_schema.model_json_schema()["type"] == "object"
    response = registry["frequency_analysis"].invoke({"column": "product"})
    json.dumps(response, allow_nan=False)
    assert "frequency_analysis" in first.get_analysis_results()
    assert second.get_analysis_results() == {}
    history_before = first.get_history()
    with pytest.raises(Exception): registry["frequency_analysis"].invoke({"column": "missing"})
    assert first.get_history() == history_before


def test_workflow_a_preprocessing_group_rank_and_save():
    context = PreprocessingContext("sales_dirty.csv")
    preprocessing = create_preprocessing_tool_registry(context)
    analysis = create_analysis_tool_registry(context)
    preprocessing["remove_duplicates"].invoke({})
    preprocessing["handle_missing_values"].invoke({"columns": ["quantity", "price"], "strategy": "median"})
    analysis["create_calculated_column"].invoke({"new_column":"revenue", "operation":"multiply", "left":{"type":"column","value":"quantity"}, "right":{"type":"column","value":"price"}})
    grouped = analysis["group_by_analysis"].invoke({"group_columns":["product"],"aggregations":[{"column":"revenue","operation":"sum","alias":"total_revenue"}]})
    assert grouped["metadata"]["rows"] > 0
    ranked = service.ranking_analysis(context.get_analysis_result("group_by_analysis"), "total_revenue", 5)
    assert len(ranked) <= 5
    csv = save_processed_dataset(ranked, "workflow_a_ranked.csv")
    xlsx = save_processed_dataset(ranked, "workflow_a_ranked.xlsx")
    try:
        assert Path("storage/datasets/processed", csv["filename"]).exists()
        assert Path("storage/datasets/processed", xlsx["filename"]).exists()
        assert pd.read_csv(Path("storage/datasets/processed", csv["filename"])).shape == ranked.shape
        assert pd.read_excel(Path("storage/datasets/processed", xlsx["filename"])).shape == ranked.shape
    finally:
        Path("storage/datasets/processed", csv["filename"]).unlink(missing_ok=True)
        Path("storage/datasets/processed", xlsx["filename"]).unlink(missing_ok=True)


def test_workflows_b_c_d_and_original_hash():
    original_path = Path("storage/datasets/original/sales_dirty.csv")
    digest_before = hashlib.sha256(original_path.read_bytes()).hexdigest()
    context = PreprocessingContext("sales_dirty.csv")
    analysis = create_analysis_tool_registry(context)
    context_df = context.get_dataframe()
    analysis["descriptive_statistics"].invoke({})
    analysis["aggregate_dataset"].invoke({"aggregations":[{"column":"quantity","operation":"sum"}]})
    analysis["correlation_analysis"].invoke({"columns":["quantity","price"]})
    analysis["detect_outliers"].invoke({"columns":["quantity","price"]})
    analysis["frequency_analysis"].invoke({"column":"product"})
    analysis["trend_analysis"].invoke({"date_column":"date","value_column":"price","frequency":"monthly"})
    analysis["pivot_table_analysis"].invoke({"index":["product"],"columns":["region"],"values":["price"]})
    pd.testing.assert_frame_equal(context.get_dataframe(), context_df)
    assert hashlib.sha256(original_path.read_bytes()).hexdigest() == digest_before
