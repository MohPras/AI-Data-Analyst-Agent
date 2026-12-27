import json

import pytest

from app.agents.data_analyst import create_data_analyst_agent
from app.services.preprocessing_context import PreprocessingContext
from app.tools.analysis import create_analysis_tool_registry
from app.tools.preprocessing import create_preprocessing_tool_registry
from app.tools.visualization import create_visualization_tool_registry
from app.workflows.registry import (
    get_operator,
    get_operator_metadata,
    get_parameter_schema,
    has_operator,
    list_operators,
    planner_catalog,
    resolve_tool_binding,
)


def test_registry_has_exact_operation_inventory():
    operators = list_operators()
    assert len(operators) == 32
    assert len({item.operator_id for item in operators}) == 32
    assert {category: len(list_operators(category)) for category in ("dataset", "preprocessing", "analysis", "visualization", "output")} == {
        "dataset": 1, "preprocessing": 8, "analysis": 10, "visualization": 11, "output": 2,
    }


def test_lookup_categories_and_unknown_operator():
    assert get_operator("load_dataset").category == "dataset"
    assert get_operator("create_calculated_column").binding == "create_calculated_column"
    assert has_operator("export_chart")
    with pytest.raises(ValueError, match="Unknown workflow operator"):
        get_operator("run_arbitrary_code")


def test_metadata_is_json_safe_and_has_no_runtime_objects():
    metadata = get_operator_metadata("create_calculated_column")
    assert json.loads(json.dumps(metadata))["operator_id"] == "create_calculated_column"
    assert not any(callable(value) for value in metadata.values())
    assert {item["name"] for item in get_parameter_schema("create_calculated_column")} >= {"left", "right"}


def test_planner_catalog_is_serializable_and_complete():
    catalog = planner_catalog()
    assert len(catalog) == 32
    assert json.loads(json.dumps(catalog))
    assert next(item for item in catalog if item["operator_id"] == "create_calculated_column")["parameters"][2]["type"] == "operand"


def test_actual_contracts_for_calculation_and_chart_types():
    calculated = get_parameter_schema("create_calculated_column")
    assert next(item for item in calculated if item["name"] == "left")["type"] == "operand"
    assert {item["name"] for item in get_parameter_schema("create_pie_chart")} >= {"names_column", "values_column"}
    assert next(item for item in get_parameter_schema("create_histogram") if item["name"] == "column")["required"]
    assert next(item for item in get_parameter_schema("create_heatmap") if item["name"] == "mode")["allowed_values"] == ["correlation", "matrix"]


def test_registry_parameter_names_and_required_flags_match_actual_tool_schemas():
    context = object.__new__(PreprocessingContext)
    tools = {
        **create_preprocessing_tool_registry(context),
        **create_analysis_tool_registry(context),
        **create_visualization_tool_registry(context),
    }
    for definition in list_operators():
        if definition.operator_id == "load_dataset":
            actual_fields = {"filename": True}
        else:
            model_fields = tools[definition.binding].get_input_schema().model_fields
            actual_fields = {name: field.is_required() for name, field in model_fields.items()}
        registered_fields = {parameter.name: parameter.required for parameter in definition.parameters}
        assert registered_fields == actual_fields, definition.operator_id


def test_context_bound_resolution_and_isolation(monkeypatch):
    context_a = object.__new__(PreprocessingContext)
    context_b = object.__new__(PreprocessingContext)
    tool_a = resolve_tool_binding("remove_duplicates", context_a)
    tool_b = resolve_tool_binding("remove_duplicates", context_b)
    assert tool_a is not tool_b
    assert tool_a.name == tool_b.name == "remove_duplicates"


def test_registry_lookup_does_not_load_data(monkeypatch):
    called = False
    monkeypatch.setattr("app.services.dataset_service.load_dataset", lambda _: (_ for _ in ()).throw(AssertionError("executed")))
    assert get_operator("load_dataset").binding == "load_dataset"
    assert not called


def test_existing_agent_keeps_ten_tools(monkeypatch):
    monkeypatch.setattr("app.agents.data_analyst.get_llm", lambda: object())
    captured = {}

    def fake_create_agent(*, model, tools, system_prompt):
        captured["tools"] = tools
        return object()

    monkeypatch.setattr("app.agents.data_analyst.create_agent", fake_create_agent)
    create_data_analyst_agent()
    assert len(captured["tools"]) == 10
