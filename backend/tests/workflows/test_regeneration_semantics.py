from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.schemas.workflow import DatasetReference, NamedResultReference, WorkflowDefinition, WorkflowEdge, WorkflowMetadata, WorkflowNode
from app.workflows.regeneration import RegenerationStatus
from app.workflows.regeneration import _derive_full_regeneration_contract
from app.workflows.preservation import check_workflow_preservation
from app.workflows.regeneration import WorkflowChangeOperation, WorkflowChangeKind, WorkflowPreservationConstraints, WorkflowChangeContract
from tests.workflows.regeneration_semantics import (
    SemanticAssertionError,
    assert_candidate_and_advance,
    assert_chart_node_identity_preserved,
    assert_charts_preserved,
    assert_direct_chart_column,
    assert_existing_aggregations_preserved,
    assert_grouped_chart_metric,
    assert_non_chart_nodes_preserved,
    chart_parameters_signature,
    resolve_group_column_lineage,
)


def _workflow(nodes, edges, *, workflow_id="wf_semantic", revision=4):
    return WorkflowDefinition(
        schema_version="1.0", workflow_id=workflow_id, revision=revision, origin="ai",
        metadata=WorkflowMetadata(name="Semantic fixture"),
        dataset=DatasetReference(filename="sales_dirty.csv"), nodes=nodes, edges=edges,
    )


def _grouped_workflow(*, source_column="quantity", operation="sum", output_alias=None, chart_y=None, chart_source="group_result", group_columns=None, add_donut=False, revision=4):
    aggregation = {"column": source_column, "operation": operation}
    if output_alias is not None:
        aggregation["alias"] = output_alias
    derived = output_alias or f"{source_column}_{operation}"
    nodes = [
        WorkflowNode(id="load", operator_id="load_dataset", parameters={"filename": "sales_dirty.csv"}),
        WorkflowNode(id="group", operator_id="group_by_analysis", parameters={
            "group_columns": group_columns or ["product"], "aggregations": [aggregation],
        }, result_name="group_result", result_reference={"name": "group_result", "producer_node_id": "group"}),
        WorkflowNode(id="bar", operator_id="create_bar_chart", parameters={
            "x_column": "product", "y_column": chart_y or derived, "source_reference": chart_source, "title": "Metric by product",
        }, chart_name="bar_artifact", chart_reference={"producer_node_id": "bar", "chart_id": "bar_artifact"}),
        WorkflowNode(id="line", operator_id="create_line_chart", parameters={
            "x_column": "date", "y_column": "price", "title": "Price trend",
        }, chart_name="line_artifact", chart_reference={"producer_node_id": "line", "chart_id": "line_artifact"}),
    ]
    if add_donut:
        nodes.append(WorkflowNode(id="donut", operator_id="create_donut_chart", parameters={
            "names_column": "product", "values_column": derived, "source_reference": "group_result", "title": "Quantity share",
        }, chart_name="donut_artifact", chart_reference={"producer_node_id": "donut", "chart_id": "donut_artifact"}))
    edges = [{"source": left.id, "target": right.id} for left, right in zip(nodes, nodes[1:])]
    return _workflow(nodes, edges, revision=revision)


def test_direct_working_dataset_column_reference_is_distinguished():
    base = _workflow([WorkflowNode(id="load", operator_id="load_dataset", parameters={"filename": "sales_dirty.csv"}),
                      WorkflowNode(id="bar", operator_id="create_bar_chart", parameters={"x_column": "product", "y_column": "price"})],
                     [{"source": "load", "target": "bar"}])
    node = assert_direct_chart_column(base, chart_operator="create_bar_chart", chart_parameter="y_column", source_column="price", dataset_columns={"product", "price"})
    assert node.parameters["source_reference"] is None if "source_reference" in node.parameters else True
    with pytest.raises(SemanticAssertionError):
        assert_direct_chart_column(base, chart_operator="create_bar_chart", chart_parameter="y_column", source_column="revenue", dataset_columns={"product", "price"})


def test_correct_named_result_alias_resolves_to_sum_source_and_grouping():
    candidate = _grouped_workflow(source_column="price", operation="sum")
    lineage = resolve_group_column_lineage(candidate, "group_result", "price_sum")
    assert lineage["source_column"] == "price"
    assert lineage["operation"] == "sum"
    assert lineage["group_columns"] == ["product"]
    assert lineage["producer_node_id"] == "group"
    chart = assert_grouped_chart_metric(
        candidate, chart_operator="create_bar_chart", result_group_column="product", chart_group_parameter="x_column",
        result_metric_column="price_sum", chart_metric_parameter="y_column", expected_source_column="price",
        expected_operation="sum", expected_group_columns=["product"],
    )
    assert chart.parameters["source_reference"] == "group_result"


@pytest.mark.parametrize("candidate", [
    _grouped_workflow(source_column="quantity", operation="sum"),
    _grouped_workflow(source_column="price", operation="mean", output_alias="price_sum", chart_y="price_sum"),
    _grouped_workflow(source_column="price", operation="sum", group_columns=["region"]),
])
def test_wrong_source_operation_or_grouping_is_rejected(candidate):
    with pytest.raises(SemanticAssertionError):
        assert_grouped_chart_metric(
            candidate, chart_operator="create_bar_chart", result_group_column="product", chart_group_parameter="x_column",
            result_metric_column="price_sum", chart_metric_parameter="y_column", expected_source_column="price",
            expected_operation="sum", expected_group_columns=["product"],
        )


def test_wrong_result_alias_and_invalid_named_result_reference_are_rejected():
    wrong_alias = _grouped_workflow(source_column="price", operation="sum", chart_y="made_up")
    with pytest.raises(SemanticAssertionError):
        assert_grouped_chart_metric(
            wrong_alias, chart_operator="create_bar_chart", result_group_column="product", chart_group_parameter="x_column",
            result_metric_column="made_up", chart_metric_parameter="y_column", expected_source_column="price",
            expected_operation="sum", expected_group_columns=["product"],
        )
    valid = _grouped_workflow()
    invalid = _workflow([
        valid.nodes[0],
        valid.nodes[1].model_copy(update={"result_reference": NamedResultReference(name="group_result", producer_node_id="bar")}),
        *valid.nodes[2:],
    ], valid.edges)
    with pytest.raises(SemanticAssertionError):
        resolve_group_column_lineage(invalid, "group_result", "quantity_sum")


def test_chart_type_and_exact_existing_chart_parameter_preservation():
    base = _grouped_workflow()
    candidate_nodes = [*base.nodes]
    candidate_nodes.append(WorkflowNode(id="donut", operator_id="create_donut_chart", parameters={
        "names_column": "product", "values_column": "quantity_sum", "source_reference": "group_result",
    }, chart_name="donut_artifact", chart_reference={"producer_node_id": "donut", "chart_id": "donut_artifact"}))
    candidate = _workflow(candidate_nodes, [*base.edges, {"source": "line", "target": "donut"}], revision=5)
    assert_charts_preserved(base, candidate)
    assert len([n for n in candidate.nodes if n.operator_id.startswith("create_")]) == 3
    with pytest.raises(SemanticAssertionError):
        assert_grouped_chart_metric(
            candidate, chart_operator="create_pie_chart", result_group_column="product", chart_group_parameter="names_column",
            result_metric_column="quantity_sum", chart_metric_parameter="values_column", expected_source_column="quantity",
            expected_operation="sum", expected_group_columns=["product"],
        )


def test_existing_aggregation_can_be_preserved_while_adding_a_new_metric():
    base = _grouped_workflow(source_column="price", operation="sum", output_alias="revenue_total", chart_y="revenue_total")
    candidate = _grouped_workflow(source_column="price", operation="sum", output_alias="revenue_total", chart_y="revenue_total", revision=5)
    nodes = list(candidate.nodes)
    group = nodes[1]
    params = dict(group.parameters)
    params["aggregations"] = [*params["aggregations"], {"column": "quantity", "operation": "sum"}]
    nodes[1] = group.model_copy(update={"parameters": params})
    candidate = _workflow(nodes, candidate.edges, revision=5)
    assert_existing_aggregations_preserved(base, candidate)
    assert_non_chart_nodes_preserved(base, candidate, excluding={base.nodes[1].id})


def test_unrequested_chart_replacement_is_rejected():
    base = _grouped_workflow()
    nodes = [base.nodes[0], base.nodes[1], base.nodes[2]]
    candidate = _workflow(nodes, [{"source": "load", "target": "group"}, {"source": "group", "target": "bar"}], revision=5)
    with pytest.raises(SemanticAssertionError):
        assert_charts_preserved(base, candidate)


def test_replacing_the_requested_existing_chart_node_is_rejected():
    base = _grouped_workflow()
    nodes = [base.nodes[0], base.nodes[1], base.nodes[2].model_copy(update={"id": "replacement_bar"}), base.nodes[3]]
    candidate = _workflow(nodes, [
        {"source": "load", "target": "group"},
        {"source": "group", "target": "replacement_bar"},
        {"source": "replacement_bar", "target": "line"},
    ], revision=5)
    with pytest.raises(SemanticAssertionError, match="removed, duplicated, or replaced"):
        assert_chart_node_identity_preserved(base, candidate, "bar")


def test_rejected_semantic_candidate_does_not_advance_accepted_base():
    base = _grouped_workflow()
    candidate = _grouped_workflow(source_column="price", operation="sum", revision=5)
    result = SimpleNamespace(status=RegenerationStatus.REGENERATED, workflow=candidate)

    def reject(_base, _result):
        raise SemanticAssertionError("wrong chart lineage")

    with pytest.raises(SemanticAssertionError):
        assert_candidate_and_advance(base, result, reject)
    assert base.revision == 4
    assert base.nodes[1].parameters["aggregations"][0]["column"] == "quantity"


def test_correct_candidate_advances_identity_once_only_after_assertions():
    base = _grouped_workflow()
    candidate = _grouped_workflow(source_column="price", operation="sum", revision=5)
    result = SimpleNamespace(status=RegenerationStatus.REGENERATED, workflow=candidate)
    advanced = assert_candidate_and_advance(base, result, lambda _base, _result: None)
    assert advanced.workflow_id == base.workflow_id
    assert advanced.revision == base.revision + 1
    assert chart_parameters_signature(advanced.nodes[2]) != chart_parameters_signature(base.nodes[2])


def test_donut_can_use_new_group_producer_while_preserving_price_chart():
    from tests.workflows.live_test_workflow_regeneration import _multiple_visualization_check
    base = _grouped_workflow(source_column="price", output_alias="total_price")
    group = WorkflowNode(id="quantity_group", operator_id="group_by_analysis", parameters={
        "group_columns": ["product"], "aggregations": [{"column": "quantity", "operation": "sum", "alias": "quantity_total"}],
    }, result_name="quantity_result", result_reference={"name": "quantity_result", "producer_node_id": "quantity_group"})
    donut = WorkflowNode(id="donut", operator_id="create_donut_chart", parameters={
        "names_column": "product", "values_column": "quantity_total", "source_reference": "quantity_result",
    }, chart_name="donut_artifact", chart_reference={"producer_node_id": "donut", "chart_id": "donut_artifact"})
    nodes = [*base.nodes, group, donut]
    candidate = _workflow(nodes, [{"source": a.id, "target": b.id} for a, b in zip(nodes, nodes[1:])], revision=5)
    result = SimpleNamespace(status=RegenerationStatus.REGENERATED, workflow=candidate,
        validation=SimpleNamespace(is_valid=True), execution_state=SimpleNamespace(
            status=SimpleNamespace(value="awaiting_approval"), approval_reference=None, result_references=[], artifact_references=[]))
    _multiple_visualization_check(base, result)
    wrong = donut.model_copy(update={"parameters": {**donut.parameters, "source_reference": "group_result"}})
    result.workflow = candidate.model_copy(update={"nodes": [*nodes[:-1], wrong]})
    with pytest.raises(AssertionError):
        _multiple_visualization_check(base, result)


def test_live_capability_fixtures_are_independent_and_meet_preconditions():
    from tests.workflows.live_test_workflow_regeneration import _direct_bar_fixture, _grouped_chart_fixture

    direct = _direct_bar_fixture()
    grouped_feedback = _grouped_chart_fixture()
    grouped_validation = _grouped_chart_fixture()
    grouped_donut = _grouped_chart_fixture()
    assert direct.workflow_id != grouped_feedback.workflow_id
    assert direct.workflow_id != grouped_validation.workflow_id
    assert direct.workflow_id != grouped_donut.workflow_id
    assert [node.operator_id for node in direct.nodes].count("create_bar_chart") == 1
    assert not any(node.operator_id == "group_by_analysis" for node in direct.nodes)
    for fixture in (grouped_feedback, grouped_validation, grouped_donut):
        assert any(node.operator_id == "group_by_analysis" and node.result_reference for node in fixture.nodes)
        assert any(node.operator_id == "create_bar_chart" and node.parameters.get("source_reference") for node in fixture.nodes)
        assert any(node.operator_id == "create_line_chart" for node in fixture.nodes)
    assert len({grouped_feedback.workflow_id, grouped_validation.workflow_id, grouped_donut.workflow_id}) == 3


def test_named_result_harness_resolves_generated_chart_id_by_role():
    from tests.workflows.live_test_workflow_regeneration import _direct_bar_fixture, _named_result_consumer_check
    from app.workflows.execution_context import initialize_execution_context
    from app.workflows.validator import validate_workflow

    source = _direct_bar_fixture()
    generated_bar = WorkflowNode.model_validate({
        **source.nodes[1].model_dump(mode="python"),
        "id": "node_bar_chart_product_quantity",
        "chart_name": "chart_product_quantity",
        "chart_reference": {
            "producer_node_id": "node_bar_chart_product_quantity",
            "chart_id": "chart_product_quantity",
        },
    })
    base = WorkflowDefinition.model_validate({**source.model_dump(mode="python"),
        "nodes": [
            source.nodes[0],
            generated_bar,
        ],
        "edges": [WorkflowEdge(source="load", target="node_bar_chart_product_quantity")],
    })
    group = WorkflowNode(id="node_group_quantity", operator_id="group_by_analysis", parameters={
        "group_columns": ["product"], "aggregations": [{"column": "quantity", "operation": "sum"}],
    }, result_name="quantity_result", result_reference={"name": "quantity_result", "producer_node_id": "node_group_quantity"})
    chart = WorkflowNode(id="node_bar_grouped_quantity", operator_id="create_bar_chart", parameters={
        "x_column": "product", "y_column": "quantity_sum", "source_reference": "quantity_result",
    }, chart_name="chart_grouped_quantity", chart_reference={"producer_node_id": "node_bar_grouped_quantity", "chart_id": "chart_grouped_quantity"})
    candidate_nodes = [*base.nodes, group, chart]
    candidate = WorkflowDefinition.model_validate({**base.model_dump(mode="python"),
        "revision": base.revision + 1,
        "nodes": candidate_nodes,
        "edges": [WorkflowEdge(source=left.id, target=right.id) for left, right in zip(candidate_nodes, candidate_nodes[1:])],
    })
    validation = validate_workflow(candidate)
    assert validation.is_valid, [issue.message for issue in validation.errors]
    execution_context = initialize_execution_context(candidate, validation)
    result = SimpleNamespace(
        status=RegenerationStatus.REGENERATED,
        workflow=candidate,
        validation=validation,
        execution_state=execution_context.state,
        message="fixture proposal",
    )
    _named_result_consumer_check(base, result)


def test_scope_resolution_targets_grouped_bar_and_dependency_only():
    base = _grouped_workflow()
    contract = _derive_full_regeneration_contract(
        base,
        "Change only the existing grouped bar chart consuming the current Group By result: "
        "replace SUM(quantity) with SUM(price), keep product grouping and SUM, and update its title.",
    )
    preservation = contract.preservation
    assert set(preservation.modifiable_node_ids) == {"bar", "group"}
    assert set(preservation.preserve_node_ids) == {"load", "line"}
    assert preservation.preserve_chart_ids == ["bar_artifact", "line_artifact"]
    assert preservation.preserve_named_result_names == ["group_result"]


def test_scope_resolution_does_not_authorize_unrelated_chart_or_shared_values():
    base = _grouped_workflow()
    contract = _derive_full_regeneration_contract(base, "Change the grouped bar chart to use price.")
    assert set(contract.preservation.modifiable_node_ids) == {"bar", "group"}
    assert "line" not in contract.preservation.modifiable_node_ids


def test_authorized_chart_and_producer_configuration_changes_pass_preservation():
    base = _grouped_workflow()
    contract = _derive_full_regeneration_contract(base, "Change the existing grouped bar chart to use price.")
    group = base.nodes[1].model_copy(update={
        "parameters": {"group_columns": ["product"], "aggregations": [{"column": "price", "operation": "sum"}]}
    })
    bar = base.nodes[2].model_copy(update={
        "parameters": {"x_column": "product", "y_column": "price_sum", "source_reference": "group_result", "title": "Price by product"}
    })
    candidate = base.model_copy(update={"revision": base.revision + 1, "nodes": [base.nodes[0], group, bar, base.nodes[3]]})
    result = check_workflow_preservation(base, contract, candidate)
    assert result.is_valid, [issue.message for issue in result.errors]


def test_authorized_modification_cannot_be_a_semantic_noop():
    base = _grouped_workflow()
    contract = _derive_full_regeneration_contract(base, "Change the existing grouped bar chart to use price.")
    result = check_workflow_preservation(base, contract, base.model_copy(update={"revision": base.revision + 1}))
    assert "REGEN.REQUIRED_MODIFICATION_MISSING" in {issue.code for issue in result.errors}


def test_unchanged_in_add_instruction_does_not_authorize_existing_nodes():
    base = _grouped_workflow()
    contract = _derive_full_regeneration_contract(
        base,
        "Add a donut chart for quantity by product, keeping all existing charts unchanged.",
    )
    assert contract.operations[0].kind == WorkflowChangeKind.REGENERATE
    assert contract.preservation.modifiable_node_ids == []
    assert set(contract.preservation.preserve_node_ids) == {"load", "group", "bar", "line"}


def test_explicit_grouped_bar_change_still_authorizes_dependency():
    base = _grouped_workflow()
    contract = _derive_full_regeneration_contract(
        base,
        "Change only the existing grouped bar chart to use price and keep every unrelated node unchanged.",
    )
    assert set(contract.preservation.modifiable_node_ids) == {"bar", "group"}
    assert "line" in contract.preservation.preserve_node_ids
