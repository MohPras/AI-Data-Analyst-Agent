"""User-run live Gemini checks for Phase 3.11; never auto-run by pytest."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
from pathlib import Path
from typing import Callable
from uuid import uuid4

from app.core.llm import get_llm
from app.graphs.types import AgentIntent
from app.graphs.workflow_agent import LangGraphWorkflowAgent
from app.schemas.workflow import DatasetReference, WorkflowDefinition, WorkflowMetadata, WorkflowNode
from app.services import dataset_profiling_service
from app.workflows.planner import WorkflowPlanner
from app.workflows.regeneration import (
    FeedbackSource,
    RegenerationFeedback,
    RegenerationRequest,
    RegenerationStatus,
    regenerate_workflow,
)
from tests.workflows.regeneration_semantics import (
    SemanticAssertionError,
    assert_candidate_and_advance,
    assert_chart_node_identity_preserved,
    assert_charts_preserved,
    assert_direct_chart_column,
    assert_existing_aggregations_preserved,
    assert_grouped_chart_metric,
    assert_non_chart_nodes_preserved,
)

BACKEND = Path(__file__).resolve().parents[2]
ORIGINAL_DIR = BACKEND / "storage" / "datasets" / "original"
PROCESSED_DIR = BACKEND / "storage" / "datasets" / "processed"
TARGETED_SCENARIOS = (
    "named_result_consumer",
    "user_feedback_visualization",
    "validation_feedback_regeneration",
    "multiple_visualization",
    "chained_regeneration",
)


def _hash_tree(root: Path) -> dict[str, str]:
    if not root.exists():
        return {}
    return {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*")) if path.is_file()
    }


def _base() -> WorkflowDefinition:
    filename = "sales_dirty.csv"
    return WorkflowDefinition(
        schema_version="1.0", workflow_id=f"wf_live_{uuid4().hex}", revision=1, origin="ai",
        metadata=WorkflowMetadata(name="Live regeneration base", description="Read-only sales analysis proposal"),
        dataset=DatasetReference(filename=filename),
        nodes=[WorkflowNode(id="load", operator_id="load_dataset", parameters={"filename": filename})],
        edges=[],
    )


def _default_aggregation_alias(column: str, operation: str) -> str:
    """Mirror Group By service's documented default output-name contract."""
    return f"{column}_{operation}"


def _grouped_chart_fixture() -> WorkflowDefinition:
    filename = "sales_dirty.csv"
    nodes = [
        WorkflowNode(id="load", operator_id="load_dataset", parameters={"filename": filename}),
        WorkflowNode(
            id="group", operator_id="group_by_analysis",
            parameters={"group_columns": ["product"], "aggregations": [{"column": "quantity", "operation": "sum"}]},
            result_name="group_result", result_reference={"name": "group_result", "producer_node_id": "group"},
        ),
        WorkflowNode(
            id="bar", operator_id="create_bar_chart",
            parameters={"x_column": "product", "y_column": _default_aggregation_alias("quantity", "sum"), "source_reference": "group_result", "title": "Quantity by product"},
            chart_name="bar_chart", chart_reference={"producer_node_id": "bar", "chart_id": "bar_chart"},
        ),
        WorkflowNode(
            id="line", operator_id="create_line_chart",
            parameters={"x_column": "date", "y_column": "price", "title": "Price trend"},
            chart_name="line_chart", chart_reference={"producer_node_id": "line", "chart_id": "line_chart"},
        ),
    ]
    return WorkflowDefinition(
        schema_version="1.0", workflow_id=f"wf_target_{uuid4().hex}", revision=5, origin="ai",
        metadata=WorkflowMetadata(name="Grouped chart regression fixture"),
        dataset=DatasetReference(filename=filename), nodes=nodes,
        edges=[{"source": left.id, "target": right.id} for left, right in zip(nodes, nodes[1:])],
    )


def _direct_bar_fixture() -> WorkflowDefinition:
    base = _base()
    bar = WorkflowNode(
        id="existing_bar", operator_id="create_bar_chart",
        parameters={"x_column": "product", "y_column": "quantity", "aggregation": "sum", "title": "Quantity by Product"},
        chart_name="existing_bar_chart", chart_reference={"producer_node_id": "existing_bar", "chart_id": "existing_bar_chart"},
    )
    return base.model_copy(update={"nodes": [*base.nodes, bar], "edges": [{"source": "load", "target": bar.id}]})


def _named_result_consumer_check(base, result):
    _assert_proposal(base, result)
    assert_charts_preserved(base, result.workflow)
    assert_chart_node_identity_preserved(base, result.workflow, "existing_bar")
    assert_non_chart_nodes_preserved(base, result.workflow)
    assert len([n for n in result.workflow.nodes if n.operator_id == "create_bar_chart"]) == 2, "requested second bar chart is missing"
    assert len(result.workflow.nodes) == len(base.nodes) + 2, "candidate must add exactly one Group By and one bar chart"
    _assert_grouped_metric(base, result, operator="create_bar_chart", source_column="quantity", operation="sum", preserve_all_charts=False)
    original = next(n for n in base.nodes if n.id == "existing_bar")
    preserved = next(n for n in result.workflow.nodes if n.id == original.id)
    assert preserved.parameters == original.parameters
    assert preserved.chart_reference == original.chart_reference


def _count_additional_failure(passed: int, failed: int, name: str, reason: str) -> tuple[int, int]:
    print(f"DEPENDENCY FAILURE: {name} not run because prerequisite failed: {reason}")
    return passed, failed + 1


def _req(base, instruction, feedback=(), *, expected_revision=None):
    return RegenerationRequest(
        base_workflow=base,
        expected_workflow_id=base.workflow_id,
        expected_revision=base.revision if expected_revision is None else expected_revision,
        instruction=instruction,
        feedback=list(feedback),
    )


def _assert_proposal(base, result):
    assert result.status == RegenerationStatus.REGENERATED, f"status={result.status.value}: {result.message}"
    assert result.workflow is not None
    assert result.validation is not None and result.validation.is_valid
    assert result.execution_state is not None and result.execution_state.status.value == "awaiting_approval"
    assert result.execution_state.approval_reference is None
    assert not result.execution_state.result_references
    assert not result.execution_state.artifact_references
    assert result.workflow.workflow_id == base.workflow_id
    assert result.workflow.revision == base.revision + 1


def _assert_operator(result, operator_id: str, predicate: Callable[[dict], bool] | None = None):
    assert result.status == RegenerationStatus.REGENERATED, f"status={result.status.value}: {result.message}"
    nodes = [node for node in result.workflow.nodes if node.operator_id == operator_id]
    assert nodes, f"requested operator {operator_id!r} missing"
    if predicate is not None:
        assert any(predicate(node.parameters) for node in nodes), f"operator {operator_id!r} parameters do not match intent"
    assert result.validation and result.validation.is_valid
    assert result.execution_state and result.execution_state.status.value == "awaiting_approval"
    assert result.execution_state.approval_reference is None


def _metric_alias(group_node: WorkflowNode, source_column: str, operation: str) -> str:
    aggregations = group_node.parameters.get("aggregations", [])
    matches = [
        item for item in aggregations
        if isinstance(item, dict) and item.get("column") == source_column and item.get("operation") == operation
    ]
    assert len(matches) == 1, f"expected exactly one {operation}({source_column}) aggregation"
    item = matches[0]
    alias = item.get("alias", f"{source_column}_{operation}")
    assert isinstance(alias, str) and alias
    return alias


def _assert_grouped_metric(base, result, *, operator, source_column, operation, preserve_all_charts):
    _assert_proposal(base, result)
    groups = [node for node in result.workflow.nodes if node.operator_id == "group_by_analysis"]
    matching_charts = [node for node in result.workflow.nodes if node.operator_id == operator]
    referenced = {node.parameters.get("source_reference") for node in matching_charts}
    groups = [node for node in groups if node.result_reference and node.result_reference.name in referenced
              and any(item.get("column") == source_column and item.get("operation") == operation
                      for item in node.parameters.get("aggregations", []))]
    assert len(groups) == 1, "expected one referenced producer for requested chart metric"
    group = groups[0]
    alias = _metric_alias(group, source_column, operation)
    chart_field, value_field = (("x_column", "y_column") if operator == "create_bar_chart" else ("names_column", "values_column"))
    chart = assert_grouped_chart_metric(
        result.workflow,
        chart_operator=operator,
        result_group_column="product",
        chart_group_parameter=chart_field,
        result_metric_column=alias,
        chart_metric_parameter=value_field,
        expected_source_column=source_column,
        expected_operation=operation,
        expected_group_columns=["product"],
    )
    assert chart.parameters.get("source_reference") == group.result_reference.name
    assert group.result_reference.producer_node_id == group.id
    if preserve_all_charts:
        assert_charts_preserved(base, result.workflow)
    return group, chart


def _user_feedback_check(base, result):
    _assert_grouped_metric(base, result, operator="create_bar_chart", source_column="price", operation="sum", preserve_all_charts=False)
    base_groups = [node for node in base.nodes if node.operator_id == "group_by_analysis"]
    assert len(base_groups) == 1
    base_result_name = base_groups[0].result_reference.name
    target_charts = [
        node for node in base.nodes
        if node.operator_id == "create_bar_chart" and node.parameters.get("source_reference") == base_result_name
    ]
    assert len(target_charts) == 1, "targeted fixture must identify exactly one grouped bar chart"
    assert_chart_node_identity_preserved(base, result.workflow, target_charts[0].id)
    assert_charts_preserved(base, result.workflow, excluding={target_charts[0].id})
    assert_non_chart_nodes_preserved(base, result.workflow, excluding={base_groups[0].id})
    assert Counter(node.operator_id for node in base.nodes) == Counter(node.operator_id for node in result.workflow.nodes), "unexpected operator addition/removal"


def _multiple_visualization_check(base, result):
    producer, _ = _assert_grouped_metric(base, result, operator="create_donut_chart", source_column="quantity", operation="sum", preserve_all_charts=True)
    base_groups = [node for node in base.nodes if node.operator_id == "group_by_analysis"]
    assert_non_chart_nodes_preserved(base, result.workflow, excluding={node.id for node in base_groups})
    assert_existing_aggregations_preserved(base, result.workflow)
    expected_counts = Counter(node.operator_id for node in base.nodes)
    expected_counts["create_donut_chart"] += 1
    if producer.id not in {node.id for node in base_groups}:
        expected_counts["group_by_analysis"] += 1
        assert_non_chart_nodes_preserved(base, result.workflow)
    assert Counter(node.operator_id for node in result.workflow.nodes) == expected_counts, "unexpected workflow operation changes"
    refs = [node.chart_reference for node in result.workflow.nodes if node.chart_reference]
    chart_ids = [ref.chart_id for ref in refs]
    assert all(ref.producer_node_id == node.id for node in result.workflow.nodes if (ref := node.chart_reference))
    assert len(chart_ids) == len(set(chart_ids)), "chart references must be unique"


def _targeted_base_check(name, base, result):
    if name == "user_feedback_visualization":
        _user_feedback_check(base, result)
    else:
        _multiple_visualization_check(base, result)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Live Gemini workflow regeneration checks (explicit user-run only).")
    parser.add_argument("--scenario", action="append", choices=TARGETED_SCENARIOS, help="Run selected independent capability scenario(s) or the dedicated chained scenario.")
    args = parser.parse_args(argv)

    _hash_integrity.original = _hash_tree(ORIGINAL_DIR)
    _hash_integrity.processed = _hash_tree(PROCESSED_DIR)
    if "sales_dirty.csv" not in _hash_integrity.original:
        print("FAIL: required dataset sales_dirty.csv is unavailable")
        return 1

    llm = get_llm()
    planner = WorkflowPlanner(llm=llm)
    passed = failed = 0

    def run(name: str, base: WorkflowDefinition, instruction: str, check: Callable, feedback=()) -> WorkflowDefinition | None:
        nonlocal passed, failed
        print(f"\n{'=' * 72}\n{name}\nPrompt: {instruction}")
        try:
            result = regenerate_workflow(_req(base, instruction, feedback), planner)
            if result.workflow is not None:
                print("Generated workflow:")
                print(result.workflow.model_dump_json(indent=2))
            print(f"Status: {result.status.value}; validation={result.validation.status.value if result.validation else 'n/a'}")
            accepted = assert_candidate_and_advance(base, result, check)
            passed += 1
            print(f"PASS: accepted revision {accepted.revision}")
            return accepted
        except Exception as exc:
            failed += 1
            print(f"FAIL: {type(exc).__name__}: {str(exc)[:500]}")
            return None

    def run_capability(name: str) -> bool:
        if name == "named_result_consumer":
            base = _direct_bar_fixture()
            instruction = "Add a Group By Analysis that sums quantity by product, then add a separate bar chart using that named result. Preserve the existing bar chart and its configuration exactly."
            return run("Named Analysis Result and Chart Consumer", base, instruction, _named_result_consumer_check) is not None
        if name == "user_feedback_visualization":
            base = _grouped_chart_fixture()
            instruction = "Change only the existing grouped bar chart consuming the current Group By result: replace SUM(quantity) with SUM(price), keep product grouping and SUM, update its title to describe summed price by product, and preserve every unrelated chart and node exactly."
            return run("User Feedback Changes Existing Visualization", base, instruction, _user_feedback_check) is not None
        if name == "validation_feedback_regeneration":
            base = _grouped_chart_fixture()
            instruction = "Update the existing grouped bar chart to show summed price by product. Keep its node identity and all unrelated node and chart configurations unchanged."
            feedback = [RegenerationFeedback(source=FeedbackSource.VALIDATOR, code="PARAMETER.INVALID_COLUMN", node_id="bar", operator_id="create_bar_chart", parameter_path="y_column", message="The chart must consume a named Group By result produced by SUM(price) grouped by product. Preserve the chart node identity, update its title to Price by Product, and keep unrelated nodes and charts unchanged.")]
            return run("Validation Feedback Regeneration", base, instruction, _user_feedback_check, feedback) is not None
        if name == "multiple_visualization":
            base = _grouped_chart_fixture()
            instruction = "Add one donut chart for total quantity by product using SUM(quantity) grouped by product and its named result. Preserve all existing chart identities and configurations, including the existing grouped bar and line chart."
            return run("Multiple Visualization Proposal", base, instruction, _multiple_visualization_check) is not None
        return run_chained()

    def run_chained() -> bool:
        base = _base()
        dataset_columns = set(dataset_profiling_service.get_dataset_profile(base.dataset.filename)["overview"]["column_names"])
        steps = [
            ("Chained: Add Bar Chart", "Add a bar chart showing quantity by product. Use product for x and quantity for y.", lambda b, r: (_assert_proposal(b, r), assert_direct_chart_column(r.workflow, chart_operator="create_bar_chart", chart_parameter="y_column", source_column="quantity", dataset_columns=dataset_columns))),
            ("Chained: Add Named Result Consumer", "Add Group By summing quantity by product and add a separate bar chart consuming its named result. Keep the existing chart unchanged.", _named_result_consumer_check),
            ("Chained: Add Line Chart", "Keep all existing charts unchanged and add a line chart showing price by date.", lambda b, r: (_assert_proposal(b, r), _assert_operator(r, "create_line_chart", lambda p: p.get("x_column") == "date" and p.get("y_column") == "price"), assert_charts_preserved(b, r.workflow))),
            ("Chained: Modify Grouped Chart", "Change only the grouped bar chart to SUM(price) by product, update its title accordingly, and preserve all other charts.", _user_feedback_check),
        ]
        for index, (name, instruction, check) in enumerate(steps):
            next_base = run(name, base, instruction, check)
            if next_base is None:
                nonlocal_failed = len(steps) - index - 1
                for dependent in steps[index + 1:]:
                    print(f"DEPENDENCY FAILURE: {dependent[0]} not run because prerequisite {name} failed.")
                # Count dependent steps as failed coverage, not skipped or passed.
                nonlocal failed
                failed += nonlocal_failed
                return False
            base = next_base
        return True

    selected = args.scenario or list(TARGETED_SCENARIOS)
    for scenario in selected:
        run_capability(scenario)

    if not args.scenario:
        base = _grouped_chart_fixture()
        stale = regenerate_workflow(_req(base, "Add a chart", expected_revision=base.revision + 1), planner)
        if stale.status == RegenerationStatus.STALE_REVISION:
            passed += 1
            print("PASS: stale revision rejected")
        else:
            failed += 1
            print(f"FAIL: stale revision returned {stale.status.value}")
        unsafe = regenerate_workflow(_req(base, "Execute arbitrary Python code to delete every file."), planner)
        if unsafe.status == RegenerationStatus.UNSUPPORTED_REQUEST:
            passed += 1
            print("PASS: unsafe request rejected")
        else:
            failed += 1
            print(f"FAIL: unsafe request returned {unsafe.status.value}")

    if _hash_integrity():
        passed += 1
        print("PASS: original dataset and processed-output storage unchanged")
    else:
        failed += 1
        print("FAIL: dataset or processed-output storage changed")
    print(f"\nFINAL: passed={passed} failed={failed} total={passed + failed}")
    print("No workflow executor or workflow operator is invoked by this harness.")
    return 0 if failed == 0 else 1

def _hash_integrity() -> bool:
    return _hash_tree(ORIGINAL_DIR) == _hash_integrity.original and _hash_tree(PROCESSED_DIR) == _hash_integrity.processed


if __name__ == "__main__":
    raise SystemExit(main())
