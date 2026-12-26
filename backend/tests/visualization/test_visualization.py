import json
from pathlib import Path

import pandas as pd
import pytest

from app.services import visualization_service as service


@pytest.fixture
def df():
    return pd.DataFrame({"category": ["A", "B", "A"], "x": [1.0, 2.0, 3.0], "y": [4.0, 5.0, 6.0], "date": pd.to_datetime(["2025-01-01", "2025-01-02", "2025-01-03"])})


@pytest.mark.parametrize("factory, expected", [
    (lambda d: service.create_bar_chart(d, "category", "x"), "bar"),
    (lambda d: service.create_horizontal_bar_chart(d, "category", "x"), "horizontal_bar"),
    (lambda d: service.create_line_chart(d, "date", "x"), "line"),
    (lambda d: service.create_area_chart(d, "date", "x"), "area"),
    (lambda d: service.create_pie_chart(d, "category", "x", aggregation="sum"), "pie"),
    (lambda d: service.create_donut_chart(d, "category", "x", aggregation="sum"), "donut"),
    (lambda d: service.create_scatter_plot(d, "x", "y"), "scatter"),
    (lambda d: service.create_histogram(d, "x", bins=3), "histogram"),
    (lambda d: service.create_box_plot(d, "x"), "box"),
    (lambda d: service.create_heatmap(d, columns=["x", "y"]), "heatmap"),
])
def test_chart_types_have_plotly_spec_and_strict_json(df, factory, expected):
    original = df.copy(deep=True)
    artifact = factory(df)
    assert artifact["chart_type"] == expected
    assert artifact["data"] and "layout" in artifact and "config" in artifact
    json.dumps(artifact, allow_nan=False)
    pd.testing.assert_frame_equal(df, original)


def test_chart_configuration_validation_and_customization(df):
    artifact = service.create_bar_chart(df, "category", "x", title="Penjualan", chart_config={"template":"plotly_dark", "width":800, "height":500, "x_title":"Produk"})
    assert artifact["config"]["template"] == "plotly_dark"
    assert artifact["config"]["width"] == 800
    with pytest.raises(ValueError): service.create_bar_chart(df, "category", "x", chart_config={"template":"javascript"})
    with pytest.raises(ValueError): service.create_bar_chart(df, "category", "x", chart_config={"width":100})


def test_chart_edge_cases(df):
    with pytest.raises(ValueError): service.create_pie_chart(pd.DataFrame({"c":["a"],"v":[-1]}), "c", "v")
    with pytest.raises(ValueError): service.create_donut_chart(df, "category", "x", hole_size=1)
    with pytest.raises(ValueError): service.create_histogram(df, "x", bins=0)
    with pytest.raises(ValueError): service.create_scatter_plot(pd.DataFrame({"x":[1],"y":[2],"s":[-1]}), "x", "y", size_column="s")
    with pytest.raises(ValueError): service.create_bar_chart(pd.DataFrame(), "a", "b")
    with pytest.raises(ValueError): service.create_bar_chart(pd.DataFrame({"x":["a"],"y":[float("inf")]}), "x", "y")


def test_export_json_and_filename_validation(df):
    artifact = service.create_line_chart(df, "date", "x")
    metadata = service.export_chart(artifact, f"{artifact['chart_id']}.json", "json")
    path = Path(metadata["file_path"])
    try:
        assert path.exists() and path.stat().st_size > 0
        json.loads(path.read_text())
        with pytest.raises(FileExistsError): service.export_chart(artifact, metadata["filename"], "json")
        with pytest.raises(ValueError): service.export_chart(artifact, "../escape.json", "json")
    finally:
        path.unlink(missing_ok=True)
