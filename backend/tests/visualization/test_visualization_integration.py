import json
from pathlib import Path

from app.services.preprocessing_context import PreprocessingContext
from app.tools.visualization import create_visualization_tool_registry


def test_visualization_workflows_and_artifact_history():
    context = PreprocessingContext("sales.csv")
    tools = create_visualization_tool_registry(context)
    bar = tools["create_bar_chart"].invoke({"x_column":"product", "y_column":"quantity"})
    line = tools["create_line_chart"].invoke({"x_column":"date", "y_column":"quantity"})
    pie = tools["create_pie_chart"].invoke({"names_column":"product", "values_column":"quantity", "aggregation":"sum"})
    heat = tools["create_heatmap"].invoke({"columns":["quantity", "price"]})
    for response in [bar, line, pie, heat]:
        assert response["status"] == "success"
        json.dumps(response, allow_nan=False)
    assert len(context.get_chart_artifacts()) == 4
    assert len(context.get_history()) == 4
    updated = tools["update_chart_configuration"].invoke({"chart_id":bar["chart_id"],"chart_config":{"template":"plotly_dark"}})
    assert updated["status"] == "success"
    exported = tools["export_chart"].invoke({"chart_id":bar["chart_id"],"output_format":"json"})
    assert exported["metadata"]["format"] == "json"
    Path(exported["metadata"]["file_path"]).unlink(missing_ok=True)
