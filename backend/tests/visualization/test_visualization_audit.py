import json
from pathlib import Path

import pytest

from app.services.preprocessing_context import PreprocessingContext
from app.tools.visualization import create_visualization_tool_registry


def test_all_twelve_tools_and_artifact_response_contract():
    context = PreprocessingContext("sales.csv")
    tools = create_visualization_tool_registry(context)
    calls = [
        ("create_bar_chart", {"x_column":"product","y_column":"quantity"}),
        ("create_horizontal_bar_chart", {"x_column":"product","y_column":"quantity"}),
        ("create_line_chart", {"x_column":"date","y_column":"quantity"}),
        ("create_area_chart", {"x_column":"date","y_column":"quantity"}),
        ("create_pie_chart", {"names_column":"product","values_column":"quantity","aggregation":"sum"}),
        ("create_donut_chart", {"names_column":"product","values_column":"quantity","aggregation":"sum"}),
        ("create_scatter_plot", {"x_column":"quantity","y_column":"price"}),
        ("create_histogram", {"column":"quantity","bins":4}),
        ("create_box_plot", {"value_column":"quantity"}),
        ("create_heatmap", {"columns":["quantity","price"]}),
    ]
    responses = [tools[name].invoke(args) for name, args in calls]
    for response in responses:
        assert response["status"] == "success"
        assert response["chart_id"] in context.get_chart_artifacts()
        json.dumps(response, allow_nan=False)
    updated = tools["update_chart_configuration"].invoke({"chart_id":responses[0]["chart_id"],"chart_config":{"template":"plotly_dark","showlegend":False}})
    assert updated["status"] == "success"
    with pytest.raises(KeyError):
        tools["export_chart"].invoke({"chart_id":"unknown","output_format":"json"})


def test_export_security_and_cleanup():
    context = PreprocessingContext("sales.csv")
    tools = create_visualization_tool_registry(context)
    chart = tools["create_bar_chart"].invoke({"x_column":"product","y_column":"quantity"})
    with pytest.raises(ValueError): tools["export_chart"].invoke({"chart_id":chart["chart_id"],"filename":"../escape.json"})
    exported = tools["export_chart"].invoke({"chart_id":chart["chart_id"],"output_format":"json"})
    path = Path(exported["metadata"]["file_path"])
    try:
        with pytest.raises(FileExistsError): tools["export_chart"].invoke({"chart_id":chart["chart_id"],"filename":exported["metadata"]["filename"],"output_format":"json"})
    finally:
        path.unlink(missing_ok=True)
