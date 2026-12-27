import math

import pytest
from pydantic import ValidationError

from app.schemas.workflow import WorkflowDefinition


def valid(origin="manual"):
    return {
        "schema_version": "1.0",
        "workflow_id": "sales-flow",
        "revision": 1,
        "origin": origin,
        "metadata": {"name": "Sales"},
        "dataset": {"filename": "sales.csv"},
        "nodes": [
            {"id": "load", "operator_id": "load_dataset", "parameters": {"filename": "sales.csv"}},
            {"id": "calc", "operator_id": "create_calculated_column",
             "parameters": {"new_column": "revenue", "operation": "multiply",
                            "left": {"type": "column", "value": "quantity"},
                            "right": {"type": "column", "value": "price"}}},
            {"id": "group", "operator_id": "group_by_analysis",
             "parameters": {"group_columns": ["product", "region"],
                            "aggregations": [{"column": "revenue", "function": "sum", "alias": "total"}]},
             "result_name": "sales_by_product"},
            {"id": "chart", "operator_id": "create_bar_chart",
             "parameters": {"x_column": "product", "y_column": "total"},
             "result_reference": {"name": "sales_by_product", "producer_node_id": "group"}},
            {"id": "export", "operator_id": "export_chart",
             "parameters": {"output_format": "json"},
             "chart_reference": {"producer_node_id": "chart"}},
        ],
        "edges": [{"source": "load", "target": "calc"},
                  {"source": "calc", "target": "group"},
                  {"source": "group", "target": "chart"},
                  {"source": "chart", "target": "export"}],
        "presentation": {"nodes": {"chart": {"x": 320.0, "y": 140.0}}},
    }


@pytest.mark.parametrize("origin", ["manual", "ai"])
def test_shared_contract_roundtrip(origin):
    workflow = WorkflowDefinition.model_validate(valid(origin))
    assert workflow.origin == origin
    assert WorkflowDefinition.model_validate_json(workflow.model_dump_json()) == workflow
    assert workflow.nodes[1].parameters["left"] == {"type": "column", "value": "quantity"}
    assert workflow.nodes[2].parameters["group_columns"] == ["product", "region"]
    assert workflow.nodes[3].result_reference.name == "sales_by_product"
    assert workflow.nodes[4].chart_reference.producer_node_id == "chart"
    assert "presentation" not in workflow.nodes[3].model_dump()


@pytest.mark.parametrize("path,value", [
    (("schema_version",), "2.0"), (("revision",), 0),
    (("revision",), True), (("origin",), "hybrid"),
    (("workflow_id",), ""), (("dataset", "filename"), ""),
    (("nodes", 0, "operator_id"), ""),
    (("nodes", 1, "parameters"), {"x": {1, 2}}),
    (("nodes", 1, "parameters"), {"x": math.inf}),
    (("nodes", 1, "parameters"), {"x": {"nested": math.nan}}),
])
def test_invalid_fields(path, value):
    data = valid()
    cursor = data
    for key in path[:-1]:
        cursor = cursor[key]
    cursor[path[-1]] = value
    with pytest.raises(ValidationError):
        WorkflowDefinition.model_validate(data)


def test_duplicate_nodes_and_edge_reference():
    data = valid()
    data["nodes"][1]["id"] = "load"
    with pytest.raises(ValidationError, match="Duplicate node"):
        WorkflowDefinition.model_validate(data)
    data = valid()
    data["edges"][0]["target"] = "missing"
    with pytest.raises(ValidationError, match="unknown node"):
        WorkflowDefinition.model_validate(data)


def test_unexpected_fields_and_missing_required():
    data = valid()
    data["runtime_state"] = "running"
    with pytest.raises(ValidationError):
        WorkflowDefinition.model_validate(data)
    data = valid()
    del data["dataset"]
    with pytest.raises(ValidationError):
        WorkflowDefinition.model_validate(data)


def test_incomplete_draft_is_not_execution_readiness():
    data = valid()
    data["nodes"][1]["parameters"] = {}
    data["edges"] = []
    workflow = WorkflowDefinition.model_validate(data)
    assert workflow.nodes[1].parameters == {}
    assert workflow.edges == []
