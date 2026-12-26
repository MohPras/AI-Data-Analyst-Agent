import json

import pytest

from app.services.preprocessing_context import PreprocessingContext
from app.tools.visualization import create_visualization_tool_registry


def test_visualization_registry_schema_and_context_isolation():
    first = PreprocessingContext("sales.csv")
    second = PreprocessingContext("sales.csv")
    registry = create_visualization_tool_registry(first)
    assert len(registry) == 12
    for tool in registry.values():
        assert tool.args_schema.model_json_schema()["type"] == "object"
    response = registry["create_bar_chart"].invoke({"x_column":"product", "y_column":"quantity"})
    json.dumps(response, allow_nan=False)
    assert response["status"] == "success"
    chart_id = response["chart_id"]
    assert chart_id in first.get_chart_artifacts()
    assert second.get_chart_artifacts() == {}
    updated = registry["update_chart_configuration"].invoke({"chart_id":chart_id,"chart_config":{"template":"plotly_dark"}})
    assert updated["status"] == "success"
    assert first.get_chart_artifact(chart_id)["config"]["template"] == "plotly_dark"
    with pytest.raises(KeyError): registry["export_chart"].invoke({"chart_id":"missing"})


def test_named_result_source_and_failed_operation_atomicity():
    context = PreprocessingContext("sales.csv")
    context.save_analysis_result("ranked", context.get_dataframe().loc[:, ["product", "quantity"]])
    registry = create_visualization_tool_registry(context)
    response = registry["create_bar_chart"].invoke({"x_column":"product", "y_column":"quantity", "source_reference":"ranked"})
    assert response["source_reference"] == "working_dataframe"
    count = len(context.get_chart_artifacts())
    with pytest.raises(Exception): registry["create_pie_chart"].invoke({"names_column":"product", "values_column":"quantity", "source_reference":"missing"})
    assert len(context.get_chart_artifacts()) == count
