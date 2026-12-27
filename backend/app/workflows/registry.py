"""Central operator metadata and context-bound tool registry.

This module only describes operators and resolves existing factories. Looking up
metadata never executes a tool or touches dataset storage.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Literal

from app.services import dataset_service
from app.services.preprocessing_context import PreprocessingContext
from app.tools.analysis import create_analysis_tool_registry
from app.tools.preprocessing import create_preprocessing_tool_registry
from app.tools.visualization import create_visualization_tool_registry

Category = Literal["dataset", "preprocessing", "analysis", "visualization", "output"]


@dataclass(frozen=True)
class ParameterDefinition:
    name: str
    type: str
    required: bool = False
    default: Any = None
    allowed_values: tuple[Any, ...] = ()
    description: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "type": self.type,
            "required": self.required,
            "default": self.default,
            "allowed_values": list(self.allowed_values),
            "description": self.description,
        }


@dataclass(frozen=True)
class OperatorDefinition:
    operator_id: str
    display_name: str
    category: Category
    description: str
    parameters: tuple[ParameterDefinition, ...]
    input_kind: str
    output_kind: str
    mutates_working_dataframe: bool = False
    produces_named_result: bool = False
    consumes_named_result: bool = False
    produces_chart_artifact: bool = False
    consumes_chart_artifact: bool = False
    side_effects: tuple[str, ...] = ()
    binding: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "operator_id": self.operator_id,
            "display_name": self.display_name,
            "category": self.category,
            "description": self.description,
            "parameters": [parameter.as_dict() for parameter in self.parameters],
            "input_kind": self.input_kind,
            "output_kind": self.output_kind,
            "mutates_working_dataframe": self.mutates_working_dataframe,
            "produces_named_result": self.produces_named_result,
            "consumes_named_result": self.consumes_named_result,
            "produces_chart_artifact": self.produces_chart_artifact,
            "consumes_chart_artifact": self.consumes_chart_artifact,
            "side_effects": list(self.side_effects),
            "binding": self.binding,
        }


def _p(name: str, type_: str, required: bool = False, default: Any = None, allowed: tuple[Any, ...] = ()) -> ParameterDefinition:
    return ParameterDefinition(name, type_, required, default, allowed)


_COMMON_PREPROCESSING = (
    OperatorDefinition("handle_missing_values", "Handle Missing Values", "preprocessing", "Handle missing values.", (_p("columns", "array[string]", True), _p("strategy", "string", True, allowed=("drop", "mean", "median", "mode", "constant", "ffill", "bfill")), _p("fill_value", "string|number|null")), "working_dataframe", "working_dataframe", True, binding="handle_missing_values"),
    OperatorDefinition("remove_duplicates", "Remove Duplicates", "preprocessing", "Remove duplicate rows.", (_p("columns", "array[string]|null"), _p("keep", "string", default="first", allowed=("first", "last", "all"))), "working_dataframe", "working_dataframe", True, binding="remove_duplicates"),
    OperatorDefinition("convert_data_type", "Convert Data Type", "preprocessing", "Convert a column type.", (_p("column", "string", True), _p("target_type", "string", True, allowed=("integer", "float", "string", "boolean", "datetime")), _p("errors", "string", default="raise", allowed=("raise", "coerce")), _p("date_format", "string|null")), "working_dataframe", "working_dataframe", True, binding="convert_data_type"),
    OperatorDefinition("rename_columns", "Rename Columns", "preprocessing", "Rename columns.", (_p("mapping", "object", True),), "working_dataframe", "working_dataframe", True, binding="rename_columns"),
    OperatorDefinition("select_columns", "Select Columns", "preprocessing", "Select columns in the supplied order.", (_p("columns", "array[string]", True),), "working_dataframe", "working_dataframe", True, binding="select_columns"),
    OperatorDefinition("drop_columns", "Drop Columns", "preprocessing", "Drop columns.", (_p("columns", "array[string]", True),), "working_dataframe", "working_dataframe", True, binding="drop_columns"),
    OperatorDefinition("filter_dataset", "Filter Dataset", "preprocessing", "Filter rows.", (_p("column", "string", True), _p("operator", "string", True, allowed=("eq", "ne", "gt", "gte", "lt", "lte", "contains", "in", "not_in", "is_null", "not_null")), _p("value", "string|integer|number|boolean|array[json]|null")), "working_dataframe", "working_dataframe", True, binding="filter_dataset"),
    OperatorDefinition("sort_dataset", "Sort Dataset", "preprocessing", "Sort rows.", (_p("columns", "array[string]", True), _p("ascending", "boolean|array[boolean]", default=True), _p("na_position", "string", default="last", allowed=("first", "last"))), "working_dataframe", "working_dataframe", True, binding="sort_dataset"),
)

_ANALYSIS = (
    OperatorDefinition("descriptive_statistics", "Descriptive Statistics", "analysis", "Calculate descriptive statistics.", (_p("columns", "array[string]|null"), _p("ddof", "integer", default=0, allowed=(0, 1))), "working_dataframe", "named_analysis_result", produces_named_result=True, binding="descriptive_statistics"),
    OperatorDefinition("aggregate_dataset", "Aggregation Analysis", "analysis", "Run structured aggregations.", (_p("aggregations", "array[object]", True), _p("ddof", "integer", default=0, allowed=(0, 1))), "working_dataframe", "named_analysis_result", produces_named_result=True, binding="aggregate_dataset"),
    OperatorDefinition("group_by_analysis", "Group By Analysis", "analysis", "Group and aggregate.", (_p("group_columns", "array[string]", True), _p("aggregations", "array[object]", True), _p("dropna", "boolean", default=True), _p("sort", "boolean", default=True), _p("ddof", "integer", default=0, allowed=(0, 1))), "working_dataframe", "named_analysis_result", produces_named_result=True, binding="group_by_analysis"),
    OperatorDefinition("create_calculated_column", "Calculated Column", "analysis", "Create a calculated column.", (_p("new_column", "string", True), _p("operation", "string", True, allowed=("add", "subtract", "multiply", "divide", "floor_divide", "modulo", "power", "percentage", "absolute", "round", "square_root", "logarithm")), _p("left", "operand", True), _p("right", "operand|null"), _p("overwrite", "boolean", default=False), _p("decimals", "integer|null")), "working_dataframe", "working_dataframe", True, binding="create_calculated_column"),
    OperatorDefinition("correlation_analysis", "Correlation Analysis", "analysis", "Calculate correlations.", (_p("columns", "array[string]|null"), _p("method", "string", default="pearson", allowed=("pearson", "spearman")), _p("min_periods", "integer", default=2)), "working_dataframe", "named_analysis_result", produces_named_result=True, binding="correlation_analysis"),
    OperatorDefinition("trend_analysis", "Trend Analysis", "analysis", "Aggregate a time trend.", (_p("date_column", "string", True), _p("value_column", "string", True), _p("frequency", "string", True, allowed=("daily", "weekly", "monthly", "quarterly", "yearly")), _p("aggregation", "string", default="sum", allowed=("sum", "mean", "median", "count", "min", "max")), _p("date_format", "string|null"), _p("include_change", "boolean", default=True)), "working_dataframe", "named_analysis_result", produces_named_result=True, binding="trend_analysis"),
    OperatorDefinition("detect_outliers", "Outlier Detection", "analysis", "Detect outliers.", (_p("columns", "array[string]", True), _p("method", "string", default="iqr", allowed=("iqr", "zscore")), _p("iqr_multiplier", "number", default=1.5), _p("zscore_threshold", "number", default=3.0)), "working_dataframe", "named_analysis_result", produces_named_result=True, binding="detect_outliers"),
    OperatorDefinition("ranking_analysis", "Ranking Analysis", "analysis", "Rank values.", (_p("column", "string", True), _p("top_n", "integer", default=10), _p("direction", "string", default="top", allowed=("top", "bottom")), _p("rank_method", "string", default="dense", allowed=("average", "min", "max", "first", "dense")), _p("include_rank", "boolean", default=True)), "working_dataframe", "named_analysis_result", produces_named_result=True, binding="ranking_analysis"),
    OperatorDefinition("frequency_analysis", "Frequency Analysis", "analysis", "Calculate frequencies.", (_p("column", "string", True), _p("dropna", "boolean", default=True), _p("sort", "boolean", default=True), _p("ascending", "boolean", default=False), _p("top_n", "integer|null")), "working_dataframe", "named_analysis_result", produces_named_result=True, binding="frequency_analysis"),
    OperatorDefinition("pivot_table_analysis", "Pivot Table Analysis", "analysis", "Create a pivot table.", (_p("index", "array[string]", True), _p("columns", "array[string]", True), _p("values", "array[string]", True), _p("aggregation", "string", default="sum", allowed=("sum", "mean", "median", "count", "min", "max")), _p("fill_value", "number|null"), _p("margins", "boolean", default=False)), "working_dataframe", "named_analysis_result", produces_named_result=True, binding="pivot_table_analysis"),
)

_CHARTS = (
    ("create_bar_chart", "Bar Chart", (("x_column", "string", True), ("y_column", "string", True), ("aggregation", "string|null", False, None, ("sum", "mean", "median", "count", "min", "max")), ("top_n", "integer|null"))),
    ("create_horizontal_bar_chart", "Horizontal Bar Chart", (("x_column", "string", True), ("y_column", "string", True))),
    ("create_line_chart", "Line Chart", (("x_column", "string", True), ("y_column", "string", True))),
    ("create_area_chart", "Area Chart", (("x_column", "string", True), ("y_column", "string", True))),
    ("create_pie_chart", "Pie Chart", (("names_column", "string", True), ("values_column", "string", True))),
    ("create_donut_chart", "Donut Chart", (("names_column", "string", True), ("values_column", "string", True), ("hole_size", "number", False, 0.5))),
    ("create_scatter_plot", "Scatter Plot", (("x_column", "string", True), ("y_column", "string", True))),
    ("create_histogram", "Histogram", (("column", "string", True), ("bins", "integer|null"))),
    ("create_box_plot", "Box Plot", (("value_column", "string", True), ("group_column", "string|null"))),
    ("create_heatmap", "Heatmap", (("mode", "string", False, "correlation", ("correlation", "matrix")), ("columns", "array[string]|null"))),
)
_VISUALIZATION = tuple(OperatorDefinition(operator_id, label, "visualization", "Create or update a chart.", tuple(_p(*item) for item in params) + (_p("source_reference", "string|null"), _p("title", "string|null"), _p("chart_config", "object|null")), "working_dataframe|named_analysis_result", "chart_artifact", produces_chart_artifact=True, consumes_named_result=True, binding=operator_id) for operator_id, label, params in _CHARTS) + (OperatorDefinition("update_chart_configuration", "Update Chart Configuration", "visualization", "Update an existing chart artifact in place.", (_p("chart_id", "string", True), _p("chart_config", "object", True)), "chart_artifact", "chart_artifact", consumes_chart_artifact=True, binding="update_chart_configuration"),)

OPERATORS = (
    (OperatorDefinition("load_dataset", "Load Dataset", "dataset", "Resolve a stored dataset.", (_p("filename", "stored_filename", True),), "dataset_reference", "working_dataframe", binding="load_dataset"),)
    + _COMMON_PREPROCESSING + _ANALYSIS + _VISUALIZATION
    + (OperatorDefinition("save_processed_dataset", "Save Processed Dataset", "output", "Save the current working dataset.", (_p("filename", "string", True),), "working_dataframe", "processed_file", side_effects=("creates_processed_file",), binding="save_processed_dataset"), OperatorDefinition("export_chart", "Export Chart", "output", "Export a chart artifact.", (_p("chart_id", "string", True), _p("output_format", "string", default="json", allowed=("json", "png")), _p("filename", "string|null")), "chart_artifact", "exported_file", side_effects=("creates_export_file",), binding="export_chart"))
)
_OPERATORS = {item.operator_id: item for item in OPERATORS}


def get_operator(operator_id: str) -> OperatorDefinition:
    try:
        return _OPERATORS[operator_id]
    except KeyError as exc:
        raise ValueError(f"Unknown workflow operator: {operator_id}") from exc


def list_operators(category: Category | None = None) -> list[OperatorDefinition]:
    return [item for item in OPERATORS if category is None or item.category == category]


def has_operator(operator_id: str) -> bool:
    return operator_id in _OPERATORS


def get_parameter_schema(operator_id: str) -> list[dict[str, Any]]:
    return [item.as_dict() for item in get_operator(operator_id).parameters]


def get_operator_metadata(operator_id: str) -> dict[str, Any]:
    return get_operator(operator_id).as_dict()


def planner_catalog() -> list[dict[str, Any]]:
    return [item.as_dict() for item in OPERATORS]


def resolve_tool_binding(operator_id: str, context: PreprocessingContext) -> Callable[..., Any]:
    definition = get_operator(operator_id)
    if definition.category == "dataset":
        if operator_id == "load_dataset":
            return dataset_service.load_dataset
        raise ValueError(f"No dataset binding for {operator_id}")
    registries = {
        "preprocessing": create_preprocessing_tool_registry,
        "analysis": create_analysis_tool_registry,
        "visualization": create_visualization_tool_registry,
    }
    if definition.category == "output":
        registries = {"preprocessing": create_preprocessing_tool_registry, "visualization": create_visualization_tool_registry}
    for factory in registries.values():
        registry = factory(context)
        if definition.binding in registry:
            return registry[definition.binding]
    raise ValueError(f"No tool binding for {operator_id}")
