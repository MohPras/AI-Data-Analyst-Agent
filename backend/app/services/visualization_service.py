"""Plotly-based visualization business logic."""

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import json
import math
import re
import base64
import numpy as np

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

CHART_DIR = Path(__file__).resolve().parents[2] / "storage" / "charts"
CHART_TYPES = {"bar", "horizontal_bar", "line", "area", "pie", "donut", "scatter", "histogram", "box", "heatmap"}
AGGREGATIONS = {"sum", "mean", "median", "count", "min", "max"}
TEMPLATES = {"plotly", "plotly_white", "plotly_dark", "ggplot2", "seaborn", "simple_white"}


def validate_chart_data(df: pd.DataFrame) -> None:
    if not isinstance(df, pd.DataFrame) or df.empty:
        raise ValueError("Dataset chart tidak boleh kosong.")
    if not df.columns.is_unique:
        raise ValueError("Nama kolom chart tidak boleh duplikat.")


def validate_chart_columns(df: pd.DataFrame, columns: list[str]) -> None:
    validate_chart_data(df)
    missing = [column for column in columns if column not in df.columns]
    if missing:
        raise KeyError(f"Kolom tidak ditemukan: {missing}")


def validate_chart_type(chart_type: str) -> None:
    if chart_type not in CHART_TYPES:
        raise ValueError(f"Chart type tidak didukung: {chart_type}")


def validate_chart_configuration(config: dict | None) -> dict:
    config = dict(config or {})
    if "template" in config and config["template"] not in TEMPLATES:
        raise ValueError("Template chart tidak didukung.")
    for key in ("width", "height"):
        if key in config and (not isinstance(config[key], int) or not 200 <= config[key] <= 4000):
            raise ValueError(f"{key} chart harus antara 200 dan 4000.")
    for key in ("marker_opacity",):
        if key in config and (not isinstance(config[key], (int, float)) or not 0 <= config[key] <= 1):
            raise ValueError(f"{key} tidak valid.")
    return config


def _finite_numeric(df, column):
    validate_chart_columns(df, [column])
    if not pd.api.types.is_numeric_dtype(df[column]) or pd.api.types.is_bool_dtype(df[column]):
        raise ValueError(f"Kolom '{column}' harus numerik.")
    if not pd.Series(df[column]).replace([math.inf, -math.inf], pd.NA).notna().all():
        raise ValueError(f"Kolom '{column}' memiliki Infinity.")


def _base_config(config):
    config = validate_chart_configuration(config)
    return {"responsive": True, "displaylogo": False, **config}


def _layout(fig, title, config):
    config = validate_chart_configuration(config)
    layout = {"title": title or "DataPilot AI Chart", "template": config.get("template", "plotly_white")}
    for key in ("width", "height", "showlegend", "hovermode"):
        if key in config: layout[key] = config[key]
    if config.get("x_title"): layout.setdefault("xaxis", {})["title"] = config["x_title"]
    if config.get("y_title"): layout.setdefault("yaxis", {})["title"] = config["y_title"]
    fig.update_layout(**layout)
    return fig


def _artifact(fig, chart_type, title, source_reference, df, config=None, selected_columns=None):
    spec = json.loads(fig.to_json())
    def normalize(value):
        if isinstance(value, dict) and {"dtype", "bdata"}.issubset(value):
            dtype = np.dtype(value["dtype"])
            decoded = np.frombuffer(base64.b64decode(value["bdata"]), dtype=dtype)
            return [item.item() if hasattr(item, "item") else item for item in decoded]
        if isinstance(value, dict):
            return {key: normalize(item) for key, item in value.items()}
        if isinstance(value, list):
            return [normalize(item) for item in value]
        return value
    spec = normalize(spec)
    chart_id = f"chart_{uuid4().hex}"
    return {"chart_id": chart_id, "chart_type": chart_type, "title": title or "DataPilot AI Chart", "data": spec["data"], "layout": spec["layout"], "config": _base_config(config), "metadata": {"source_reference": source_reference, "selected_columns": selected_columns or [], "original_row_count": int(len(df)), "plotted_row_count": int(len(df.dropna(how="all"))), "missing_values_handling": "Plotly receives non-null observations where applicable"}}


def _prepare(df, columns):
    validate_chart_columns(df, columns)
    return df.copy(deep=True)


def _aggregate(df, x, y, aggregation):
    if aggregation is None: return df
    if aggregation not in AGGREGATIONS: raise ValueError("Aggregation tidak didukung.")
    return df.groupby(x, dropna=False, sort=False)[y].agg(aggregation).reset_index()


def create_bar_chart(df, x_column, y_column, color_column=None, title=None, aggregation=None, sort=False, top_n=None, chart_config=None):
    data = _prepare(df, [x_column, y_column] + ([color_column] if color_column else [])); _finite_numeric(data, y_column)
    data = _aggregate(data, x_column, y_column, aggregation)
    if sort: data = data.sort_values(y_column, ascending=False, kind="mergesort")
    if top_n is not None:
        if not isinstance(top_n, int) or top_n < 1: raise ValueError("top_n tidak valid.")
        data = data.head(top_n)
    fig = px.bar(data, x=x_column, y=y_column, color=color_column, title=title)
    return _artifact(_layout(fig, title, chart_config), "bar", title, "working_dataframe", data, chart_config, [x_column, y_column, color_column] if color_column else [x_column, y_column])


def create_horizontal_bar_chart(df, x_column, y_column, **kwargs):
    artifact = create_bar_chart(df, x_column, y_column, **kwargs)
    artifact["chart_type"] = "horizontal_bar"
    for trace in artifact["data"]: trace["orientation"] = "h"
    artifact["layout"].setdefault("xaxis", {})["title"] = kwargs.get("title_x", y_column)
    return artifact


def _line_area(df, x_column, y_column, area=False, color_column=None, title=None, sort_by_x=True, show_markers=True, chart_config=None):
    data = _prepare(df, [x_column, y_column] + ([color_column] if color_column else [])); _finite_numeric(data, y_column)
    if sort_by_x: data = data.sort_values(x_column, kind="mergesort")
    fig = px.line(data, x=x_column, y=y_column, color=color_column, markers=show_markers, title=title)
    if area:
        for trace in fig.data: trace.fill = "tozeroy"
    return _artifact(_layout(fig, title, chart_config), "area" if area else "line", title, "working_dataframe", data, chart_config, [x_column, y_column])


def create_line_chart(df, x_column, y_column, color_column=None, title=None, sort_by_x=True, show_markers=True, chart_config=None): return _line_area(df, x_column, y_column, False, color_column, title, sort_by_x, show_markers, chart_config)
def create_area_chart(df, x_column, y_column, color_column=None, title=None, sort_by_x=True, show_markers=True, chart_config=None): return _line_area(df, x_column, y_column, True, color_column, title, sort_by_x, show_markers, chart_config)


def _pie(df, names_column, values_column, donut=False, title=None, aggregation=None, hole_size=0.0, show_percentage=True, show_labels=True, chart_config=None):
    data = _prepare(df, [names_column, values_column]); _finite_numeric(data, values_column)
    if (data[values_column] < 0).any() or data[values_column].sum() <= 0: raise ValueError("Pie values harus non-negative dan tidak seluruhnya nol.")
    if aggregation: data = _aggregate(data, names_column, values_column, aggregation)
    if not 0 <= hole_size < 1: raise ValueError("hole_size harus >= 0 dan < 1.")
    fig = px.pie(data, names=names_column, values=values_column, title=title, hole=hole_size if donut else 0)
    fig.update_traces(textinfo="label+percent" if show_percentage and show_labels else "percent" if show_percentage else "label" if show_labels else "none")
    return _artifact(_layout(fig, title, chart_config), "donut" if donut else "pie", title, "working_dataframe", data, chart_config, [names_column, values_column])


def create_pie_chart(df, names_column, values_column, **kwargs): return _pie(df, names_column, values_column, False, **kwargs)
def create_donut_chart(df, names_column, values_column, hole_size=0.5, **kwargs): return _pie(df, names_column, values_column, True, hole_size=hole_size, **kwargs)


def create_scatter_plot(df, x_column, y_column, color_column=None, size_column=None, hover_columns=None, title=None, chart_config=None):
    columns = [x_column, y_column] + [c for c in [color_column, size_column] if c] + (hover_columns or [])
    data = _prepare(df, columns); _finite_numeric(data, x_column); _finite_numeric(data, y_column)
    if size_column: _finite_numeric(data, size_column); 
    if size_column and (data[size_column] < 0).any(): raise ValueError("Marker size tidak boleh negatif.")
    fig = px.scatter(data, x=x_column, y=y_column, color=color_column, size=size_column, hover_data=hover_columns, title=title)
    return _artifact(_layout(fig, title, chart_config), "scatter", title, "working_dataframe", data, chart_config, columns)


def create_histogram(df, column, bins=None, color_column=None, normalization=None, title=None, chart_config=None):
    data = _prepare(df, [column] + ([color_column] if color_column else [])); _finite_numeric(data, column)
    if bins is not None and (not isinstance(bins, int) or bins < 1): raise ValueError("bins tidak valid.")
    if normalization not in {None, "count", "probability", "percent", "density", "probability_density"}: raise ValueError("normalization tidak valid.")
    histnorm = None if normalization in {None, "count"} else normalization
    fig = px.histogram(data, x=column, color=color_column, nbins=bins, histnorm=histnorm, title=title)
    return _artifact(_layout(fig, title, chart_config), "histogram", title, "working_dataframe", data, chart_config, [column])


def create_box_plot(df, value_column, group_column=None, title=None, show_points=True, orientation="v", chart_config=None):
    data = _prepare(df, [value_column] + ([group_column] if group_column else [])); _finite_numeric(data, value_column)
    if orientation not in {"v", "h"}: raise ValueError("orientation tidak valid.")
    fig = px.box(data, x=group_column if orientation == "v" else value_column, y=value_column if orientation == "v" else group_column, points="all" if show_points else False, title=title)
    return _artifact(_layout(fig, title, chart_config), "box", title, "working_dataframe", data, chart_config, [value_column, group_column] if group_column else [value_column])


def create_heatmap(df, mode="correlation", columns=None, x_column=None, y_column=None, value_column=None, aggregation=None, correlation_method="pearson", color_scale="RdBu", show_values=False, title=None, chart_config=None):
    if mode == "correlation":
        from app.services.analysis_service import correlation_analysis
        result = correlation_analysis(df, columns, correlation_method); matrix = pd.DataFrame(result["correlation_matrix"]); matrix = matrix.apply(pd.to_numeric, errors="coerce")
        fig = px.imshow(matrix, zmin=-1, zmax=1, color_continuous_scale=color_scale, text_auto=show_values, title=title)
        selected = columns or matrix.columns.tolist()
    elif mode == "matrix":
        matrix = df.copy(deep=True); fig = px.imshow(matrix, color_continuous_scale=color_scale, text_auto=show_values, title=title); selected = list(matrix.columns)
    elif mode == "aggregated":
        data = _prepare(df, [x_column, y_column, value_column]); data = _aggregate(data, x_column, value_column, aggregation or "sum"); matrix = data.pivot(index=y_column, columns=x_column, values=value_column); fig = px.imshow(matrix, color_continuous_scale=color_scale, text_auto=show_values, title=title); selected = [x_column, y_column, value_column]
    else: raise ValueError("Heatmap mode tidak valid.")
    return _artifact(_layout(fig, title, chart_config), "heatmap", title, "working_dataframe", df, chart_config, selected)


def update_chart_configuration(artifact, chart_config):
    config = validate_chart_configuration(chart_config); artifact = dict(artifact); artifact["config"] = _base_config(config); return artifact


def export_chart(artifact, filename=None, output_format="json", width=1200, height=700, scale=1):
    if output_format not in {"json", "png"}: raise ValueError("Format export tidak didukung.")
    if not isinstance(width, int) or not 200 <= width <= 4000 or not isinstance(height, int) or not 200 <= height <= 4000 or not isinstance(scale, int) or not 1 <= scale <= 4: raise ValueError("Dimensi export tidak valid.")
    filename = filename or f"{artifact['chart_id']}.{output_format}"
    if not re.fullmatch(r"[A-Za-z0-9_-]+\.(json|png)", filename, re.I): raise ValueError("Nama file export tidak valid.")
    path = CHART_DIR / filename; CHART_DIR.mkdir(parents=True, exist_ok=True)
    if path.exists(): raise FileExistsError("File chart sudah tersedia.")
    try:
        if output_format == "json": path.write_text(json.dumps(artifact, allow_nan=False), encoding="utf-8")
        else:
            fig = go.Figure(data=artifact["data"], layout=artifact["layout"]); fig.write_image(str(path), width=width, height=height, scale=scale)
    except Exception:
        path.unlink(missing_ok=True); raise
    return {"chart_id": artifact["chart_id"], "filename": filename, "file_path": str(path.relative_to(CHART_DIR.parents[1])), "format": output_format, "width": width, "height": height, "file_size_bytes": path.stat().st_size, "created_at": datetime.now(timezone.utc).isoformat()}
