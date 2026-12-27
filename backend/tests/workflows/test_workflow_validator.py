from copy import deepcopy

import pandas as pd
import pytest

from app.schemas.workflow import DatasetReference, WorkflowDefinition, WorkflowEdge, WorkflowMetadata, WorkflowNode
from app.services import dataset_service
from app.workflows.validator import validate_workflow
from app.workflows.registry import list_operators


def workflow(nodes=None, edges=None, filename="sales.csv"):
    payload = {
        "schema_version": "1.0", "workflow_id": "wf_test", "revision": 1,
        "origin": "manual", "metadata": {"name": "Test"},
        "dataset": {"filename": filename},
        "nodes": nodes if nodes is not None else [{"id": "load", "operator_id": "load_dataset", "parameters": {"filename": filename}}],
        "edges": edges or [],
    }
    try:
        return WorkflowDefinition.model_validate(payload)
    except Exception:
        # Malformed drafts are tested at the validator boundary; canonical model
        # validation normally rejects these before invocation.
        return WorkflowDefinition.model_construct(
            schema_version="1.0", workflow_id="wf_test", revision=1, origin="manual",
            metadata=WorkflowMetadata(name="Test"),
            dataset=DatasetReference(filename=filename),
            nodes=[WorkflowNode.model_construct(**item) for item in payload["nodes"]],
            edges=[WorkflowEdge.model_construct(**item) for item in payload["edges"]],
            presentation=None,
        )


def node(node_id, operator="descriptive_statistics", params=None):
    return {"id": node_id, "operator_id": operator, "parameters": params or {}}


def install_dataset(monkeypatch, tmp_path, frame=None):
    path = tmp_path / "sales.csv"
    path.write_text("id,value\n1,2\n", encoding="utf-8")
    monkeypatch.setattr(dataset_service, "get_dataset_path", lambda _: path)
    monkeypatch.setattr(dataset_service, "get_dataset_metadata", lambda _: {"format": "csv"})
    monkeypatch.setattr(dataset_service, "load_dataset", lambda _: frame if frame is not None else pd.DataFrame({"id": [1], "label": ["a"], "value": [2]}))


def test_valid_single_and_sequential_workflows_are_valid_but_not_approved(monkeypatch, tmp_path):
    install_dataset(monkeypatch, tmp_path)
    one = validate_workflow(workflow())
    assert one.status == "valid" and one.is_valid
    two = workflow([node("load", "load_dataset", {"filename": "sales.csv"}), node("stats")], [{"source": "load", "target": "stats"}])
    assert validate_workflow(two).status == "valid"
    assert any(issue.code == "EXECUTION.APPROVAL_REQUIRED" for issue in validate_workflow(two).warnings)


@pytest.mark.parametrize("nodes,edges,code", [
    ([], [], "STRUCT.EMPTY_WORKFLOW"),
    ([node("load", "load_dataset", {"filename": "sales.csv"}), node("load")], [], "STRUCT.DUPLICATE_NODE_ID"),
    ([node("load", "load_dataset", {"filename": "sales.csv"})], [{"source": "missing", "target": "load"}], "STRUCT.INVALID_EDGE_SOURCE"),
    ([node("load", "load_dataset", {"filename": "sales.csv"}), node("a")], [{"source": "load", "target": "a"}, {"source": "load", "target": "a"}], "STRUCT.DUPLICATE_EDGE"),
    ([node("load", "load_dataset", {"filename": "sales.csv"})], [{"source": "load", "target": "load"}], "STRUCT.SELF_LOOP"),
    ([node("load", "load_dataset", {"filename": "sales.csv"}), node("a")], [{"source": "load", "target": "a"}, {"source": "a", "target": "load"}], "STRUCT.CYCLE_DETECTED"),
    ([node("load", "load_dataset", {"filename": "sales.csv"}), node("a"), node("b")], [{"source": "load", "target": "a"}, {"source": "load", "target": "b"}], "STRUCT.BRANCHING_NOT_SUPPORTED"),
    ([node("load", "load_dataset", {"filename": "sales.csv"}), node("a"), node("b")], [{"source": "load", "target": "a"}], "STRUCT.DISCONNECTED_NODES"),
    ([node("a")], [], "STRUCT.MISSING_DATASET_SOURCE"),
    ([node("load1", "load_dataset", {"filename": "sales.csv"}), node("load2", "load_dataset", {"filename": "sales.csv"})], [{"source": "load1", "target": "load2"}], "STRUCT.MULTIPLE_DATASET_SOURCES"),
    ([node("a"), node("load", "load_dataset", {"filename": "sales.csv"})], [{"source": "a", "target": "load"}], "STRUCT.INVALID_DATASET_SOURCE_POSITION"),
])
def test_structural_failures(monkeypatch, tmp_path, nodes, edges, code):
    install_dataset(monkeypatch, tmp_path)
    result = validate_workflow(workflow(nodes, edges))
    assert result.status == "invalid"
    assert code in {item.code for item in result.errors}


def test_node_array_order_does_not_define_execution_order(monkeypatch, tmp_path):
    install_dataset(monkeypatch, tmp_path)
    draft = workflow([node("tail"), node("load", "load_dataset", {"filename": "sales.csv"}), node("middle")], [{"source": "load", "target": "middle"}, {"source": "middle", "target": "tail"}])
    result = validate_workflow(draft)
    assert result.status == "valid"  # topology derived from edges; load is graph root


def test_dataset_not_found_unsafe_format_mismatch_empty_and_unreadable(monkeypatch, tmp_path):
    monkeypatch.setattr(dataset_service, "get_dataset_path", lambda _: (_ for _ in ()).throw(FileNotFoundError()))
    assert "DATASET.NOT_FOUND" in {i.code for i in validate_workflow(workflow()).errors}
    monkeypatch.setattr(dataset_service, "get_dataset_path", lambda _: (_ for _ in ()).throw(ValueError("Nama dataset tidak valid.")))
    assert "DATASET.UNSAFE_REFERENCE" in {i.code for i in validate_workflow(workflow(filename="../x.csv")).errors}
    install_dataset(monkeypatch, tmp_path, pd.DataFrame())
    assert "DATASET.EMPTY" in {i.code for i in validate_workflow(workflow()).errors}
    monkeypatch.setattr(dataset_service, "load_dataset", lambda _: (_ for _ in ()).throw(ValueError("Dataset content is invalid or unreadable.")))
    assert "DATASET.UNREADABLE" in {i.code for i in validate_workflow(workflow()).errors}


def test_dataset_reference_mismatch_resource_limits_and_no_internal_path(monkeypatch, tmp_path):
    install_dataset(monkeypatch, tmp_path)
    draft = workflow([node("load", "load_dataset", {"filename": "other.csv"})])
    result = validate_workflow(draft)
    assert "DATASET.REFERENCE_MISMATCH" in {i.code for i in result.errors}
    monkeypatch.setattr(dataset_service, "load_dataset", lambda _: (_ for _ in ()).throw(ValueError("Dataset contains too many rows.")))
    result = validate_workflow(workflow())
    assert "DATASET.RESOURCE_LIMIT" in {i.code for i in result.errors}
    assert str(tmp_path) not in str(result.model_dump())


def test_deterministic_multiple_issues_and_immutability(monkeypatch, tmp_path):
    install_dataset(monkeypatch, tmp_path)
    draft = workflow([node("load", "load_dataset", {"filename": "sales.csv"}), node("bad")], [{"source": "missing", "target": "bad"}])
    before = deepcopy(draft.model_dump())
    result1, result2 = validate_workflow(draft), validate_workflow(draft)
    assert result1.model_dump() == result2.model_dump()
    assert draft.model_dump() == before
    assert result1.status == "invalid"
    assert result1.summary.error_count == len(result1.errors)


def test_dataset_is_loaded_once_for_validation_and_is_not_mutated(monkeypatch, tmp_path):
    frame = pd.DataFrame({"id": [1], "value": [2]})
    before = frame.copy(deep=True)
    calls = 0
    path = tmp_path / "sales.csv"
    path.write_text("id,value\n1,2\n", encoding="utf-8")
    monkeypatch.setattr(dataset_service, "get_dataset_path", lambda _: path)
    monkeypatch.setattr(dataset_service, "get_dataset_metadata", lambda _: {"format": "csv"})

    def load(_):
        nonlocal calls
        calls += 1
        return frame

    monkeypatch.setattr(dataset_service, "load_dataset", load)
    result = validate_workflow(workflow())
    assert result.status == "valid"
    assert calls == 1
    pd.testing.assert_frame_equal(frame, before)


@pytest.mark.parametrize("definition", list_operators(), ids=lambda item: item.operator_id)
def test_all_registered_operators_are_covered_by_registry_validation(definition):
    assert definition.operator_id
    assert definition.parameters is not None


def test_missing_required_parameter_is_incomplete(monkeypatch, tmp_path):
    install_dataset(monkeypatch, tmp_path)
    draft = workflow([node("load", "load_dataset", {"filename": "sales.csv"}), node("sort", "sort_dataset", {})], [{"source": "load", "target": "sort"}])
    result = validate_workflow(draft)
    assert result.status == "incomplete"
    assert any(issue.code == "PARAMETER.REQUIRED_MISSING" for issue in result.warnings)


def test_unknown_parameter_and_invalid_type_rejected(monkeypatch, tmp_path):
    install_dataset(monkeypatch, tmp_path)
    draft = workflow([node("load", "load_dataset", {"filename": "sales.csv"}), node("sort", "sort_dataset", {"columns": "value", "mystery": 1})], [{"source": "load", "target": "sort"}])
    result = validate_workflow(draft)
    codes = {item.code for item in result.errors}
    assert "PARAMETER.TYPE_MISMATCH" in codes
    assert "PARAMETER.UNKNOWN" in codes


def test_schema_propagation_and_numeric_type_issue(monkeypatch, tmp_path):
    install_dataset(monkeypatch, tmp_path, pd.DataFrame({"label": ["a"], "x": ["q"]}))
    draft = workflow([
        node("load", "load_dataset", {"filename": "sales.csv"}),
        node("calc", "create_calculated_column", {"new_column": "revenue", "operation": "multiply", "left": {"type": "column", "value": "x"}, "right": {"type": "constant", "value": 2}}),
        node("group", "group_by_analysis", {"group_columns": ["label"], "aggregations": [{"column": "revenue", "operation": "sum"}]}),
    ], [{"source": "load", "target": "calc"}, {"source": "calc", "target": "group"}])
    result = validate_workflow(draft)
    assert any(issue.code == "TYPE.NUMERIC_REQUIRED" for issue in result.errors)


def test_named_result_and_chart_reference_validation(monkeypatch, tmp_path):
    install_dataset(monkeypatch, tmp_path)
    draft = workflow([
        node("load", "load_dataset", {"filename": "sales.csv"}),
        {"id": "agg", "operator_id": "group_by_analysis", "parameters": {"group_columns": ["id"], "aggregations": [{"column": "value", "operation": "sum"}]}, "result_name": "result", "result_reference": {"name": "wrong", "producer_node_id": "load"}},
        node("chart", "create_bar_chart", {"x_column": "id", "y_column": "value", "source_reference": "missing"}),
    ], [{"source": "load", "target": "agg"}, {"source": "agg", "target": "chart"}])
    result = validate_workflow(draft)
    codes = {item.code for item in result.errors}
    assert "RESULT.PRODUCER_MISMATCH" in codes
    assert "RESULT.UNKNOWN_REFERENCE" in codes


def test_output_filename_and_readiness(monkeypatch, tmp_path):
    install_dataset(monkeypatch, tmp_path)
    draft = workflow([
        node("load", "load_dataset", {"filename": "sales.csv"}),
        node("save", "save_processed_dataset", {"filename": "../unsafe.csv"}),
    ], [{"source": "load", "target": "save"}])
    result = validate_workflow(draft)
    assert result.status == "invalid"
    assert "OUTPUT.UNSAFE_FILENAME" in {item.code for item in result.errors}


def result_node(node_id="group", name="grouped", params=None):
    return {
        "id": node_id,
        "operator_id": "group_by_analysis",
        "parameters": params or {"group_columns": ["label"], "aggregations": [{"column": "value", "operation": "sum", "alias": "total_value"}]},
        "result_name": name,
        "result_reference": {"name": name, "producer_node_id": node_id},
    }


def chart_node(params=None):
    return {
        "id": "chart", "operator_id": "create_bar_chart",
        "parameters": params or {"x_column": "label", "y_column": "total_value", "source_reference": "grouped"},
        "chart_name": "chart_artifact",
        "chart_reference": {"producer_node_id": "chart", "chart_id": "chart_artifact"},
    }


def test_named_result_chart_uses_groupby_result_schema(monkeypatch, tmp_path):
    install_dataset(monkeypatch, tmp_path)
    draft = workflow([
        node("load", "load_dataset", {"filename": "sales.csv"}),
        result_node(),
        chart_node(),
    ], [{"source": "load", "target": "group"}, {"source": "group", "target": "chart"}])
    result = validate_workflow(draft)
    assert result.status == "valid"
    assert not any(issue.code == "SCHEMA.COLUMN_NOT_FOUND" for issue in result.errors)


def test_named_result_chart_rejects_unknown_reference_without_working_schema_fallback(monkeypatch, tmp_path):
    install_dataset(monkeypatch, tmp_path)
    draft = workflow([
        node("load", "load_dataset", {"filename": "sales.csv"}),
        result_node(),
        chart_node({"x_column": "id", "y_column": "value", "source_reference": "missing_result"}),
    ], [{"source": "load", "target": "group"}, {"source": "group", "target": "chart"}])
    result = validate_workflow(draft)
    codes = {issue.code for issue in result.errors}
    assert "RESULT.UNKNOWN_REFERENCE" in codes
    assert "SCHEMA.COLUMN_NOT_FOUND" not in codes


def test_named_result_chart_rejects_column_not_in_result_even_if_in_working_frame(monkeypatch, tmp_path):
    install_dataset(monkeypatch, tmp_path)
    draft = workflow([
        node("load", "load_dataset", {"filename": "sales.csv"}),
        result_node(),
        chart_node({"x_column": "label", "y_column": "value", "source_reference": "grouped"}),
    ], [{"source": "load", "target": "group"}, {"source": "group", "target": "chart"}])
    result = validate_workflow(draft)
    assert any(issue.code == "SCHEMA.COLUMN_NOT_FOUND" and issue.parameter_path == "y_column" for issue in result.errors)


def test_named_result_forward_reference_is_rejected(monkeypatch, tmp_path):
    install_dataset(monkeypatch, tmp_path)
    draft = workflow([
        node("load", "load_dataset", {"filename": "sales.csv"}),
        chart_node(),
        result_node(),
    ], [{"source": "load", "target": "chart"}, {"source": "chart", "target": "group"}])
    result = validate_workflow(draft)
    assert any(issue.code == "RESULT.FORWARD_REFERENCE" for issue in result.errors)


def test_analysis_named_result_schema_does_not_replace_working_dataframe_schema(monkeypatch, tmp_path):
    install_dataset(monkeypatch, tmp_path)
    draft = workflow([
        node("load", "load_dataset", {"filename": "sales.csv"}),
        result_node(),
        {"id": "chart", "operator_id": "create_bar_chart", "parameters": {"x_column": "id", "y_column": "total_value"}},
    ], [{"source": "load", "target": "group"}, {"source": "group", "target": "chart"}])
    result = validate_workflow(draft)
    assert any(issue.code == "SCHEMA.COLUMN_NOT_FOUND" and issue.node_id == "chart" and issue.parameter_path == "y_column" for issue in result.errors)


def test_pivot_result_schema_is_pending_instead_of_invented(monkeypatch, tmp_path):
    install_dataset(monkeypatch, tmp_path)
    draft = workflow([
        node("load", "load_dataset", {"filename": "sales.csv"}),
        {"id": "pivot", "operator_id": "pivot_table_analysis", "parameters": {"index": ["id"], "columns": ["label"], "values": ["value"]}, "result_name": "pivoted", "result_reference": {"name": "pivoted", "producer_node_id": "pivot"}},
        {"id": "chart", "operator_id": "create_bar_chart", "parameters": {"x_column": "id", "y_column": "dynamic_label", "source_reference": "pivoted"}},
    ], [{"source": "load", "target": "pivot"}, {"source": "pivot", "target": "chart"}])
    result = validate_workflow(draft)
    assert result.status == "pending"
    assert any(issue.code == "RESULT.SCHEMA_PENDING" for issue in result.warnings)
    assert not any(issue.code == "SCHEMA.COLUMN_NOT_FOUND" for issue in result.errors)


@pytest.mark.parametrize("definition", list_operators(), ids=lambda item: item.operator_id)
def test_registered_operator_required_parameters_are_checked(definition, monkeypatch, tmp_path):
    install_dataset(monkeypatch, tmp_path)
    nodes = [node("load", "load_dataset", {"filename": "sales.csv"}), node("operation", definition.operator_id)]
    result = validate_workflow(workflow(nodes, [{"source": "load", "target": "operation"}]))
    missing = {issue.parameter_path for issue in result.warnings if issue.code == "PARAMETER.REQUIRED_MISSING" and issue.node_id == "operation"}
    expected = {parameter.name for parameter in definition.parameters if parameter.required}
    if definition.operator_id == "load_dataset":
        expected.discard("filename")
    assert missing == expected


def test_nested_aggregation_contract_and_conditional_parameters(monkeypatch, tmp_path):
    install_dataset(monkeypatch, tmp_path)
    draft = workflow([
        node("load", "load_dataset", {"filename": "sales.csv"}),
        node("group", "group_by_analysis", {"group_columns": ["id"], "aggregations": [{"column": "value", "agg_func": "sum"}]}),
        node("filter", "filter_dataset", {"column": "id", "operator": "eq"}),
    ], [{"source": "load", "target": "group"}, {"source": "group", "target": "filter"}])
    result = validate_workflow(draft)
    codes = {(issue.code, issue.parameter_path) for issue in result.errors + result.warnings}
    assert ("PARAMETER.REQUIRED_NESTED", "aggregations[0].operation") in codes
    assert ("PARAMETER.UNKNOWN", "aggregations[0].agg_func") in codes
    assert ("PARAMETER.CONDITIONAL_REQUIRED", "value") in codes


def test_chart_artifact_reference_and_export_readiness(monkeypatch, tmp_path):
    install_dataset(monkeypatch, tmp_path)
    chart = chart_node({"x_column": "label", "y_column": "value"})
    export = node("export", "export_chart", {"chart_id": "chart_artifact", "output_format": "json"})
    result = validate_workflow(workflow([
        node("load", "load_dataset", {"filename": "sales.csv"}), chart, export,
    ], [{"source": "load", "target": "chart"}, {"source": "chart", "target": "export"}]))
    assert result.status == "valid"


@pytest.mark.parametrize("chart_id,expected_code", [
    ("missing_chart", "CHART.UNKNOWN_REFERENCE"),
    ("future_chart", "CHART.FORWARD_REFERENCE"),
])
def test_chart_export_rejects_unknown_or_forward_artifact(monkeypatch, tmp_path, chart_id, expected_code):
    install_dataset(monkeypatch, tmp_path)
    chart = chart_node({"x_column": "label", "y_column": "value"})
    if chart_id == "future_chart":
        chart["chart_name"] = "future_chart"
        chart["chart_reference"]["chart_id"] = "future_chart"
    export = node("export", "export_chart", {"chart_id": chart_id, "output_format": "json"})
    nodes = [node("load", "load_dataset", {"filename": "sales.csv"}), export, chart] if chart_id == "future_chart" else [node("load", "load_dataset", {"filename": "sales.csv"}), export]
    edges = [{"source": "load", "target": "export"}, {"source": "export", "target": "chart"}] if chart_id == "future_chart" else [{"source": "load", "target": "export"}]
    result = validate_workflow(workflow(nodes, edges))
    assert expected_code in {issue.code for issue in result.errors}


def test_structured_analysis_result_cannot_be_chart_source(monkeypatch, tmp_path):
    install_dataset(monkeypatch, tmp_path)
    aggregate = {
        "id": "aggregate", "operator_id": "aggregate_dataset",
        "parameters": {"aggregations": [{"column": "value", "operation": "sum", "alias": "total"}]},
        "result_name": "summary", "result_reference": {"name": "summary", "producer_node_id": "aggregate"},
    }
    result = validate_workflow(workflow([
        node("load", "load_dataset", {"filename": "sales.csv"}), aggregate,
        chart_node({"x_column": "id", "y_column": "total", "source_reference": "summary"}),
    ], [{"source": "load", "target": "aggregate"}, {"source": "aggregate", "target": "chart"}]))
    assert any(issue.code == "RESULT.NOT_TABULAR" for issue in result.errors)


def test_parameter_shape_and_cross_field_validation_do_not_raise(monkeypatch, tmp_path):
    install_dataset(monkeypatch, tmp_path)
    draft = workflow([
        node("load", "load_dataset", {"filename": "sales.csv"}),
        node("sort", "sort_dataset", {"columns": ["value", 1], "ascending": [True], "na_position": "middle"}),
        node("filter", "filter_dataset", {"column": "id", "operator": "in", "value": "not-an-array"}),
        node("chart", "create_donut_chart", {"names_column": "label", "values_column": "value", "hole_size": 1.2}),
    ], [{"source": "load", "target": "sort"}, {"source": "sort", "target": "filter"}, {"source": "filter", "target": "chart"}])
    result = validate_workflow(draft)
    assert result.status == "invalid"
    codes = {issue.code for issue in result.errors}
    assert {"PARAMETER.TYPE_MISMATCH", "PARAMETER.VALUE_NOT_ALLOWED", "PARAMETER.FILTER_VALUE_TYPE", "PARAMETER.NUMERIC_CONSTRAINT"} <= codes


def test_save_configuration_uses_actual_processed_file_filename_contract(monkeypatch, tmp_path):
    install_dataset(monkeypatch, tmp_path)
    save = node("save", "save_processed_dataset", {"filename": "bad name.csv"})
    result = validate_workflow(workflow([
        node("load", "load_dataset", {"filename": "sales.csv"}), save,
    ], [{"source": "load", "target": "save"}]))
    assert "OUTPUT.UNSAFE_FILENAME" in {issue.code for issue in result.errors}
