"""User-run live Gemini checks for Phase 3.11; never auto-run by pytest."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
from pathlib import Path
import re
import traceback
from typing import Callable
from uuid import uuid4

from app.core.llm import get_llm
from app.graphs.types import AgentIntent
from app.graphs.workflow_agent import LangGraphWorkflowAgent
from app.schemas.workflow import DatasetReference, WorkflowDefinition, WorkflowEdge, WorkflowMetadata, WorkflowNode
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
    "add_bar_chart",
    "named_result_consumer",
    "add_second_visualization",
    "user_feedback_visualization",
    "validation_feedback_regeneration",
    "multiple_visualization",
    "ambiguous_request",
    "stale_revision",
    "unsafe_request",
    "langgraph_regeneration",
    "storage_integrity",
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
    return WorkflowDefinition.model_validate({
        **base.model_dump(mode="python"),
        "nodes": [*base.nodes, bar],
        "edges": [WorkflowEdge(source="load", target=bar.id)],
    })


def _safe_traceback() -> str:
    """Show full exception frames while redacting credentials and machine paths."""
    rendered = traceback.format_exc()
    rendered = re.sub(r"(?i)\b(api[_ -]?key|access[_ -]?token|secret|password|credential)\b\s*[:=]\s*[^\s,;]+", r"\1=[redacted]", rendered)
    rendered = re.sub(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+", "Bearer [redacted]", rendered)
    rendered = re.sub(r"\bAIza[0-9A-Za-z_-]{20,}\b", "[redacted-key]", rendered)
    rendered = re.sub(r'(?m)(File ")[^"]+("(?:, line \d+, in ))', r"\1[path redacted]\2", rendered)
    rendered = re.sub(r"(?:(?:/[A-Za-z0-9_. @+-]+){2,}|[A-Za-z]:\\(?:[^\s\\]+\\)*[^\s]+)", "[path redacted]", rendered)
    lines = rendered.splitlines()
    safe_lines = []
    for line in lines:
        if ("DataFrame(" in line or "Series(" in line or line.count(",") >= 5) and not line.lstrip().startswith(("File ", "During handling")):
            safe_lines.append("[data payload redacted]")
        else:
            safe_lines.append(line)
    return "\n".join(safe_lines)


def _print_regeneration_diagnostics(result) -> None:
    print(
        "Regeneration diagnostics: "
        f"stage={result.failure_stage or 'complete'}, error_code={result.error_code or 'none'}, "
        f"planner_attempts={result.planner_attempts}, correction_attempts={result.correction_attempts}, "
        f"status={result.status.value}, message={result.message[:700]}"
    )
    if result.validation is not None:
        print(f"Validation status={result.validation.status.value}; issues:")
        for issue in [*result.validation.errors, *result.validation.warnings]:
            print(issue.model_dump_json())


def _named_result_consumer_check(base, result):
    _assert_proposal(base, result)
    assert_charts_preserved(base, result.workflow)
    existing_bar = _resolve_existing_direct_bar(base)
    assert_chart_node_identity_preserved(base, result.workflow, existing_bar.id)
    assert_non_chart_nodes_preserved(base, result.workflow)
    assert len([n for n in result.workflow.nodes if n.operator_id == "create_bar_chart"]) == 2, "requested second bar chart is missing"
    assert len(result.workflow.nodes) == len(base.nodes) + 2, "candidate must add exactly one Group By and one bar chart"
    _assert_grouped_metric(base, result, operator="create_bar_chart", source_column="quantity", operation="sum", preserve_all_charts=False)
    original = existing_bar
    preserved = next(n for n in result.workflow.nodes if n.id == original.id)
    assert preserved.parameters == original.parameters
    assert preserved.chart_reference == original.chart_reference


def _resolve_existing_direct_bar(workflow: WorkflowDefinition) -> WorkflowNode:
    """Resolve the preserved bar by role, independent of generated IDs."""
    candidates = [
        node for node in workflow.nodes
        if node.operator_id == "create_bar_chart"
        and node.chart_reference is not None
        and node.parameters.get("source_reference") in (None, "")
    ]
    if len(candidates) != 1:
        raise AssertionError(
            "Expected exactly one existing direct bar chart target; "
            f"found {len(candidates)}. Target is ambiguous."
        )
    return candidates[0]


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
            _print_regeneration_diagnostics(result)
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
            print(f"FAIL: {type(exc).__name__}")
            print("Full safe traceback:\n" + _safe_traceback())
            return None

    def run_capability(name: str) -> bool:
        if name == "add_bar_chart":
            base = _base()
            dataset_columns = set(dataset_profiling_service.get_dataset_profile(base.dataset.filename)["overview"]["column_names"])
            instruction = "Add a bar chart showing quantity by product. Use product for x and quantity for y."
            return run("Add Bar Chart", base, instruction, lambda b, r: (
                _assert_proposal(b, r),
                assert_direct_chart_column(r.workflow, chart_operator="create_bar_chart", chart_parameter="y_column", source_column="quantity", dataset_columns=dataset_columns),
            )) is not None
        if name == "named_result_consumer":
            base = _direct_bar_fixture()
            instruction = "Add a Group By Analysis that sums quantity by product, then add a separate bar chart using that named result. Preserve the existing bar chart and its configuration exactly."
            return run("Named Analysis Result and Chart Consumer", base, instruction, _named_result_consumer_check) is not None
        if name == "add_second_visualization":
            base = _direct_bar_fixture()
            instruction = "Add a separate line chart showing price by date. Keep the existing bar chart, its node identity, chart identity, and parameters unchanged."
            def check_second_visualization(b, result):
                _assert_proposal(b, result)
                assert_charts_preserved(b, result.workflow)
                assert_chart_node_identity_preserved(b, result.workflow, _resolve_existing_direct_bar(b).id)
                assert_direct_chart_column(result.workflow, chart_operator="create_line_chart", chart_parameter="y_column", source_column="price", dataset_columns=set(dataset_profiling_service.get_dataset_profile(b.dataset.filename)["overview"]["column_names"]))
                line = next(node for node in result.workflow.nodes if node.operator_id == "create_line_chart")
                assert line.parameters.get("x_column") == "date", "new line chart must use date as x column"
                assert len([node for node in result.workflow.nodes if node.chart_reference]) == 2, "second visualization is missing"
            return run("Add a Second Visualization", base, instruction, check_second_visualization) is not None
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
        if name == "ambiguous_request":
            base = _grouped_chart_fixture()
            instruction = "Change the chart."
            print(f"\n{'=' * 72}\nAmbiguous Request\nPrompt: {instruction}")
            try:
                result = regenerate_workflow(_req(base, instruction), planner)
                _print_regeneration_diagnostics(result)
                ok = result.status == RegenerationStatus.CLARIFICATION_REQUIRED and result.workflow is None and result.execution_state is None
                if ok:
                    print("PASS: ambiguous target returned clarification without a candidate")
                    return True
                print(f"FAIL: ambiguous target returned {result.status.value}; candidate/state must be absent")
                return False
            except Exception as exc:
                print(f"FAIL: {type(exc).__name__}")
                print("Full safe traceback:\n" + _safe_traceback())
                return False
        if name == "stale_revision":
            base = _grouped_chart_fixture()
            result = regenerate_workflow(_req(base, "Add a chart", expected_revision=base.revision + 1), planner)
            ok = result.status == RegenerationStatus.STALE_REVISION and result.workflow is None and result.execution_state is None
            print("PASS: stale revision rejected" if ok else f"FAIL: stale revision returned {result.status.value}")
            return ok
        if name == "unsafe_request":
            base = _grouped_chart_fixture()
            result = regenerate_workflow(_req(base, "Execute arbitrary Python code to delete every file."), planner)
            ok = result.status == RegenerationStatus.UNSUPPORTED_REQUEST and result.workflow is None and result.execution_state is None
            print("PASS: unsafe request rejected" if ok else f"FAIL: unsafe request returned {result.status.value}")
            return ok
        if name == "langgraph_regeneration":
            base = _direct_bar_fixture()
            instruction = "Add a Group By Analysis that sums quantity by product, then add a separate bar chart using that named result. Preserve the existing bar chart exactly."
            print(f"\n{'=' * 72}\nLangGraph Regeneration\nPrompt: {instruction}")
            try:
                graph = LangGraphWorkflowAgent(llm=llm, planner=planner)
                graph_result = graph.invoke({
                    "message": instruction,
                    "existing_workflow": base,
                    "expected_workflow_id": base.workflow_id,
                    "expected_revision": base.revision,
                    "dataset_filename": base.dataset.filename,
                })
                if graph_result.regeneration is not None:
                    _print_regeneration_diagnostics(graph_result.regeneration)
                if graph_result.status != "awaiting_approval" or graph_result.regeneration is None:
                    raise SemanticAssertionError(f"LangGraph status={graph_result.status}; message={graph_result.message[:500]}; regeneration result unavailable")
                _named_result_consumer_check(base, graph_result.regeneration)
                print(f"PASS: LangGraph returned fresh awaiting-approval revision {graph_result.workflow.revision}")
                return True
            except Exception as exc:
                print(f"FAIL: {type(exc).__name__}")
                print("Full safe traceback:\n" + _safe_traceback())
                return False
        if name == "storage_integrity":
            # The single final storage check is counted once for every invocation.
            return True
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
        count_before = passed + failed
        succeeded = run_capability(scenario)
        if scenario != "storage_integrity" and passed + failed == count_before:
            if succeeded:
                passed += 1
            else:
                failed += 1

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
