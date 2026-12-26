import json

import pandas as pd

from app.services.analysis_service import (
    correlation_analysis, create_calculated_column, detect_outliers,
    frequency_analysis, group_by_analysis, pivot_table_analysis,
    ranking_analysis, trend_analysis,
)
from app.services.preprocessing_context import PreprocessingContext
from app.tools.analysis import create_analysis_tool_registry


def sample_frame():
    return pd.DataFrame({
        "date": pd.to_datetime(["2025-01-01", "2025-01-02", "2025-02-01", "2025-02-02"]),
        "product": ["A", "A", "B", "B"], "region": ["J", "B", "J", "B"],
        "quantity": [2, 4, 3, 5], "price": [10.0, 10.0, 20.0, 20.0],
    })


def test_analysis_service_functions_are_immutable_and_json_safe():
    df = sample_frame(); original = df.copy(deep=True)
    calculated = create_calculated_column(df, "revenue", "multiply", {"type":"column","value":"quantity"}, {"type":"column","value":"price"})
    grouped = group_by_analysis(calculated, ["product"], [{"column":"revenue","operation":"sum"}])
    assert grouped["revenue_sum"].tolist() == [60.0, 160.0]
    assert ranking_analysis(grouped, "revenue_sum", 1).iloc[0]["product"] == "B"
    assert correlation_analysis(calculated, ["quantity", "price"])["analysis_type"] == "correlation"
    assert len(trend_analysis(calculated, "date", "revenue", "monthly")) == 2
    assert detect_outliers(calculated, ["revenue"])["total_rows"] == 4
    assert frequency_analysis(calculated, "product")["frequency"].sum() == 4
    pivot = pivot_table_analysis(calculated, ["product"], ["region"], ["revenue"])
    assert not pivot.empty
    pd.testing.assert_frame_equal(df, original)
    json.dumps(correlation_analysis(calculated, ["quantity", "price"]), allow_nan=False)


def test_analysis_registry_has_exactly_ten_tools():
    registry = create_analysis_tool_registry(PreprocessingContext("sales_dirty.csv"))
    assert len(registry) == 10
    assert len({tool.name for tool in registry.values()}) == 10


def test_calculated_column_tool_updates_context_only_on_success():
    context = PreprocessingContext("sales_dirty.csv")
    registry = create_analysis_tool_registry(context)
    before = context.get_dataframe()
    response = registry["create_calculated_column"].invoke({"new_column":"revenue", "operation":"multiply", "left":{"type":"column","value":"quantity"}, "right":{"type":"column","value":"price"}})
    assert response["status"] == "success"
    assert "revenue" in context.get_dataframe().columns
    assert len(context.get_history()) == 1
    try:
        registry["create_calculated_column"].invoke({"new_column":"bad", "operation":"eval", "left":{"type":"column","value":"quantity"}})
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid operation accepted")
    assert len(context.get_history()) == 1
    assert not before.equals(context.get_dataframe())
