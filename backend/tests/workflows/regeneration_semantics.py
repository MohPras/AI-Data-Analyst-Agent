"""Reusable source-aware semantic assertions for regeneration tests/harness."""

from __future__ import annotations

from collections import Counter
import json
from typing import Callable

from app.schemas.workflow import WorkflowDefinition, WorkflowNode
from app.workflows.validation_rules import inspect_structure


class SemanticAssertionError(AssertionError):
    """A candidate is structurally valid but does not match requested semantics."""


def chart_parameters_signature(node: WorkflowNode) -> tuple[str, str]:
    if not node.operator_id.startswith("create_"):
        raise SemanticAssertionError(f"{node.operator_id} is not a chart producer")
    return node.operator_id, json.dumps(node.parameters, sort_keys=True, separators=(",", ":"))


def chart_signature_counts(workflow: WorkflowDefinition) -> Counter[tuple[str, str]]:
    return Counter(chart_parameters_signature(node) for node in workflow.nodes if node.operator_id.startswith("create_"))


def assert_charts_preserved(base: WorkflowDefinition, candidate: WorkflowDefinition, *, excluding: set[str] | None = None) -> None:
    """Require every non-targeted chart's exact operator/parameters to remain."""
    excluding = excluding or set()
    expected = Counter(
        chart_parameters_signature(node)
        for node in base.nodes
        if node.operator_id.startswith("create_") and node.id not in excluding
    )
    observed = chart_signature_counts(candidate)
    missing = expected - observed
    if missing:
        raise SemanticAssertionError(f"Existing chart configurations were changed or removed: {list(missing)}")


def assert_chart_node_identity_preserved(base: WorkflowDefinition, candidate: WorkflowDefinition, node_id: str) -> WorkflowNode:
    """Require an edited chart to remain the same workflow node."""
    original = next((node for node in base.nodes if node.id == node_id), None)
    updated = [node for node in candidate.nodes if node.id == node_id]
    if original is None or not original.operator_id.startswith("create_"):
        raise SemanticAssertionError(f"Target node {node_id!r} is not an existing chart")
    if len(updated) != 1 or updated[0].operator_id != original.operator_id:
        raise SemanticAssertionError(f"Target chart node {node_id!r} was removed, duplicated, or replaced")
    return updated[0]


def assert_non_chart_nodes_preserved(base: WorkflowDefinition, candidate: WorkflowDefinition, *, excluding: set[str] | None = None) -> None:
    excluding = excluding or set()
    signature = lambda node: (node.operator_id, json.dumps(node.parameters, sort_keys=True, separators=(",", ":")))
    expected = Counter(signature(node) for node in base.nodes if not node.operator_id.startswith("create_") and node.id not in excluding)
    observed = Counter(signature(node) for node in candidate.nodes if not node.operator_id.startswith("create_"))
    missing = expected - observed
    if missing:
        raise SemanticAssertionError(f"Existing non-chart operator configuration changed or was removed: {list(missing)}")


def assert_existing_aggregations_preserved(base: WorkflowDefinition, candidate: WorkflowDefinition) -> None:
    """Require every base Group By aggregation and key to remain in candidate."""
    base_groups = [node for node in base.nodes if node.operator_id == "group_by_analysis"]
    candidate_groups = [node for node in candidate.nodes if node.operator_id == "group_by_analysis"]
    if not base_groups:
        return
    for base_group in base_groups:
        matching = [node for node in candidate_groups if node.id == base_group.id and node.result_name == base_group.result_name and node.parameters.get("group_columns") == base_group.parameters.get("group_columns")]
        if len(matching) != 1:
            raise SemanticAssertionError("Existing Group By keys were removed, duplicated, or changed")
        candidate_items = matching[0].parameters.get("aggregations", [])
        for item in base_group.parameters.get("aggregations", []):
            base_alias = item.get("alias", f"{item.get('column')}_{item.get('operation')}")
            if not any(
                other.get("column") == item.get("column")
                and other.get("operation") == item.get("operation")
                and other.get("alias", f"{other.get('column')}_{other.get('operation')}") == base_alias
                for other in candidate_items
            ):
                raise SemanticAssertionError("An existing Group By aggregation or its output alias was changed")


def _result_producer(workflow: WorkflowDefinition, reference_name: str) -> WorkflowNode:
    matches = [node for node in workflow.nodes if node.result_reference and node.result_reference.name == reference_name]
    if len(matches) != 1:
        raise SemanticAssertionError(f"Named result {reference_name!r} must resolve to exactly one producer")
    producer = matches[0]
    if producer.result_reference.producer_node_id != producer.id:
        raise SemanticAssertionError("Named result producer_node_id does not match its producer node")
    if producer.result_name != reference_name:
        raise SemanticAssertionError("Named result field and reference name disagree")
    return producer


def _assert_chart_reference_owner(workflow: WorkflowDefinition, chart: WorkflowNode) -> None:
    reference = chart.chart_reference
    if reference is None or reference.producer_node_id != chart.id:
        raise SemanticAssertionError("Chart reference producer_node_id does not match chart node")
    chart_ids = [node.chart_reference.chart_id for node in workflow.nodes if node.chart_reference]
    if reference.chart_id is None or chart_ids.count(reference.chart_id) != 1:
        raise SemanticAssertionError("Chart reference ID is missing or duplicated")


def resolve_group_column_lineage(workflow: WorkflowDefinition, result_name: str, output_column: str) -> dict[str, object]:
    """Resolve a Group By output column to its grouping key or aggregation input."""
    producer = _result_producer(workflow, result_name)
    if producer.operator_id != "group_by_analysis":
        raise SemanticAssertionError(f"Named result producer is {producer.operator_id}, expected group_by_analysis")
    group_columns = producer.parameters.get("group_columns")
    aggregations = producer.parameters.get("aggregations")
    if not isinstance(group_columns, list) or not all(isinstance(item, str) for item in group_columns):
        raise SemanticAssertionError("Group By has invalid group_columns")
    if not isinstance(aggregations, list) or not all(isinstance(item, dict) for item in aggregations):
        raise SemanticAssertionError("Group By has invalid aggregations")
    if output_column in group_columns:
        return {"kind": "group_key", "output_column": output_column, "group_columns": list(group_columns), "producer_node_id": producer.id, "result_name": result_name}

    matched: list[dict[str, object]] = []
    for aggregation in aggregations:
        source_column = aggregation.get("column")
        operation = aggregation.get("operation")
        if not isinstance(source_column, str) or not isinstance(operation, str):
            raise SemanticAssertionError("Aggregation lacks canonical column/operation contract")
        # Match the backend's actual default alias contract when alias is omitted.
        alias = aggregation.get("alias", f"{source_column}_{operation}")
        if alias == output_column:
            matched.append({
                "kind": "aggregation",
                "output_column": output_column,
                "source_column": source_column,
                "operation": operation,
                "alias": alias,
                "group_columns": list(group_columns),
                "producer_node_id": producer.id,
                "result_name": result_name,
            })
    if len(matched) != 1:
        raise SemanticAssertionError(f"Result column {output_column!r} does not uniquely resolve to a Group By output")
    return matched[0]


def assert_grouped_chart_metric(
    workflow: WorkflowDefinition,
    *,
    chart_operator: str,
    result_group_column: str,
    chart_group_parameter: str,
    result_metric_column: str,
    chart_metric_parameter: str,
    expected_source_column: str,
    expected_operation: str,
    expected_group_columns: list[str],
) -> WorkflowNode:
    charts = [node for node in workflow.nodes if node.operator_id == chart_operator]
    for chart in charts:
        params = chart.parameters
        result_name = params.get("source_reference")
        if not isinstance(result_name, str) or not result_name:
            continue
        try:
            _assert_chart_reference_owner(workflow, chart)
        except SemanticAssertionError:
            continue
        producer = _result_producer(workflow, result_name)
        structure = inspect_structure(workflow)
        positions = {node_id: index for index, node_id in enumerate(structure.execution_order)}
        if producer.id not in positions or chart.id not in positions or positions[producer.id] >= positions[chart.id]:
            continue
        if params.get(chart_group_parameter) != result_group_column:
            continue
        if params.get(chart_metric_parameter) != result_metric_column:
            continue
        group_lineage = resolve_group_column_lineage(workflow, result_name, result_group_column)
        if group_lineage.get("kind") != "group_key" or group_lineage.get("group_columns") != expected_group_columns:
            continue
        lineage = resolve_group_column_lineage(workflow, result_name, result_metric_column)
        if lineage.get("kind") != "aggregation":
            continue
        if lineage.get("source_column") != expected_source_column:
            continue
        if lineage.get("operation") != expected_operation:
            continue
        if lineage.get("group_columns") != expected_group_columns:
            continue
        return chart
    raise SemanticAssertionError(
        f"No {chart_operator} consumes a named Group By result with {expected_operation}({expected_source_column}) "
        f"grouped by {expected_group_columns}; checked chart parameters through source_reference lineage"
    )


def assert_direct_chart_column(
    workflow: WorkflowDefinition,
    *,
    chart_operator: str,
    chart_parameter: str,
    source_column: str,
    dataset_columns: set[str],
) -> WorkflowNode:
    for node in workflow.nodes:
        if node.operator_id != chart_operator:
            continue
        if node.parameters.get("source_reference") not in (None, ""):
            continue
        if node.parameters.get(chart_parameter) == source_column and source_column in dataset_columns:
            return node
    raise SemanticAssertionError(f"No direct working-dataset {chart_operator}.{chart_parameter} references {source_column!r}")


def assert_candidate_and_advance(
    base: WorkflowDefinition,
    result,
    check: Callable[[WorkflowDefinition, object], None],
) -> WorkflowDefinition:
    """Return candidate only after every semantic and identity assertion succeeds."""
    if result.status.value != "regenerated" or result.workflow is None:
        raise SemanticAssertionError(f"Candidate not regenerated: {result.status.value}")
    check(base, result)
    if result.workflow.workflow_id != base.workflow_id or result.workflow.revision != base.revision + 1:
        raise SemanticAssertionError("Candidate identity/revision does not extend the accepted base")
    return result.workflow
