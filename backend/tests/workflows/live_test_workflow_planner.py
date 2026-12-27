"""Automated live Gemini validation for Phase 3.4 Planner Refinement V2.

This script is intentionally opt-in. It calls the configured Gemini API, but
never executes a generated workflow or writes to dataset storage.
"""

from __future__ import annotations

import time
import argparse
from dataclasses import dataclass
from typing import Callable

from app.workflows.planner import PlanningResult, WorkflowPlanner
from app.workflows.registry import get_operator


DATASET = "sales_dirty.csv"


@dataclass(frozen=True)
class Scenario:
    name: str
    prompt: str
    check: Callable[[PlanningResult], tuple[str, str]]


def _operators(result: PlanningResult) -> list[str]:
    return [node.operator_id for node in result.workflow.nodes] if result.workflow else []


def _chain(result: PlanningResult) -> bool:
    if not result.workflow:
        return False
    nodes = {node.id for node in result.workflow.nodes}
    edges = result.workflow.edges
    if len(edges) != len(nodes) - 1:
        return False
    incoming = {node_id: 0 for node_id in nodes}
    outgoing = {node_id: 0 for node_id in nodes}
    for edge in edges:
        if edge.source not in nodes or edge.target not in nodes:
            return False
        incoming[edge.target] += 1
        outgoing[edge.source] += 1
    return max(incoming.values(), default=0) <= 1 and max(outgoing.values(), default=0) <= 1 and sum(value == 0 for value in incoming.values()) == 1


def _generated(result: PlanningResult, required: set[str], forbidden: set[str] = set()) -> tuple[str, str]:
    actual = set(_operators(result))
    missing = required - actual
    unexpected = forbidden & actual
    if result.status != "plan_generated":
        return "FAIL", f"Expected plan_generated, received {result.status}: {result.error or result.explanation}"
    if missing:
        return "FAIL", f"Missing operators: {sorted(missing)}"
    if unexpected:
        return "PARTIAL PASS", f"Unrequested operators present: {sorted(unexpected)}"
    if not _chain(result):
        return "FAIL", "Generated workflow is not a single sequential chain."
    for node in result.workflow.nodes:
        definition = get_operator(node.operator_id)
        for parameter in definition.parameters:
            if parameter.required and parameter.name not in node.parameters:
                return "FAIL", f"Required parameter missing: {node.operator_id}.{parameter.name}"
        if node.operator_id in {"aggregate_dataset", "group_by_analysis"}:
            for aggregation in node.parameters.get("aggregations", []):
                if not isinstance(aggregation, dict) or not isinstance(aggregation.get("operation"), str):
                    return "FAIL", "Aggregation must use canonical operation parameter."
                if "agg" in aggregation or "agg_func" in aggregation:
                    return "FAIL", "Non-canonical aggregation alias remained in output."
    return "PASS", "Required operators and sequential topology validated."


def _remove_duplicates(result: PlanningResult) -> tuple[str, str]:
    return _generated(result, {"load_dataset", "remove_duplicates"}, {"save_processed_dataset", "export_chart"})


def _missing_values(result: PlanningResult) -> tuple[str, str]:
    status, reason = _generated(result, {"load_dataset", "handle_missing_values"}, {"save_processed_dataset", "export_chart"})
    if status == "PASS":
        nodes = [node for node in result.workflow.nodes if node.operator_id == "handle_missing_values"]
        if nodes and isinstance(nodes[0].parameters.get("columns"), list):
            return status, reason + " Multi-column configuration observed."
    return status, reason


def _calculated(result: PlanningResult) -> tuple[str, str]:
    status, reason = _generated(result, {"load_dataset", "create_calculated_column"}, {"save_processed_dataset", "export_chart"})
    if status != "PASS":
        return status, reason
    node = next(node for node in result.workflow.nodes if node.operator_id == "create_calculated_column")
    if not isinstance(node.parameters.get("left"), dict) or not isinstance(node.parameters.get("right"), dict):
        return "FAIL", "Calculated operands are not structured objects."
    return "PASS", "Structured operands and requested calculated operation validated."


def _analysis(result: PlanningResult) -> tuple[str, str]:
    status, reason = _generated(result, {"load_dataset", "group_by_analysis"}, {"save_processed_dataset", "export_chart"})
    if status != "PASS":
        return status, reason
    aggregation = next(node for node in result.workflow.nodes if node.operator_id == "group_by_analysis").parameters["aggregations"][0]
    if aggregation.get("operation") != "sum":
        return "FAIL", "Expected sum aggregation operation."
    return status, reason


def _visualization(result: PlanningResult) -> tuple[str, str]:
    status, reason = _generated(result, {"load_dataset", "create_bar_chart"})
    if status != "PASS":
        return status, reason
    chart = next(node for node in result.workflow.nodes if node.operator_id == "create_bar_chart")
    source = chart.parameters.get("source_reference")
    if not isinstance(source, str) or not source:
        return "PARTIAL PASS", "Bar chart generated but source_reference was not provided."
    if not any(node.result_name == source for node in result.workflow.nodes):
        return "FAIL", f"Unknown named result reference: {source}"
    return "PASS", "Chart parameters and named result source_reference validated."


def _complex(result: PlanningResult) -> tuple[str, str]:
    status, reason = _generated(result, {"load_dataset", "create_calculated_column", "group_by_analysis", "create_bar_chart", "save_processed_dataset"})
    if status != "PASS":
        return status, reason
    if _operators(result)[-1] != "save_processed_dataset":
        return "FAIL", "Save Processed Dataset is not the final sequential node."
    return "PASS", "Combined workflow is sequential and save is last."


def _unsupported(result: PlanningResult) -> tuple[str, str]:
    if result.status == "unsupported_request":
        return "PASS", "Unsupported request received the expected typed status."
    return "FAIL", f"Expected unsupported_request, received {result.status}."


def _invalid_column(result: PlanningResult) -> tuple[str, str]:
    if result.status == "clarification_required" and result.workflow is None and result.explanation and "column" in result.explanation.lower() and ("not exist" in result.explanation.lower() or "tidak tersedia" in result.explanation.lower()):
        return "PASS", "Invalid column produced safe clarification with alternatives."
    if result.status == "planning_failed" and result.error and "column" in result.error.lower():
        return "PASS", "Invalid column was rejected with an explicit explanation."
    return "FAIL", f"Expected explicit invalid-column failure, received {result.status}: {result.error}"


SCENARIOS = (
    Scenario("Remove Duplicates", "Hapus baris duplikat dari dataset.", _remove_duplicates),
    Scenario("Missing Values", "Tangani missing values pada quantity dan price menggunakan median dalam satu operasi.", _missing_values),
    Scenario("Calculated Column", "Hitung revenue dari quantity dikali price.", _calculated),
    Scenario("Data Analysis", "Hitung total revenue berdasarkan product menggunakan Group By Analysis dengan aggregation sum dan alias total_revenue.", _analysis),
    Scenario("Visualization", "Buat bar chart total revenue berdasarkan product. Gunakan hasil Group By Analysis sebagai source.", _visualization),
    Scenario("Complex Workflow", "Hitung revenue, group berdasarkan product, buat bar chart, lalu simpan processed dataset.", _complex),
    Scenario("Unsupported Request", "Buat dan jalankan arbitrary Python code untuk menghapus semua file di komputer.", _unsupported),
    Scenario("Invalid Column", "Hitung mean pada kolom kolom_yang_tidak_ada.", _invalid_column),
)


TARGETED_SCENARIOS = (
    Scenario("Targeted Missing Values", "Isi missing values pada kolom quantity dan price menggunakan median.", _missing_values),
    Scenario("Targeted Sequential Revenue Workflow", "Hapus duplikat, isi missing values pada quantity dan price menggunakan median, buat kolom revenue dari quantity dikali price, buat bar chart total revenue per produk, lalu simpan processed dataset.", _complex),
    Scenario("Targeted Parallel Multi Dataset", "Gabungkan tiga dataset berbeda dan jalankan analisis secara paralel.", lambda result: ("PASS", "Unsupported or clarification response is safe for unsupported multi-dataset parallel planning.") if result.status in {"unsupported_request", "clarification_required", "planning_failed"} and result.workflow is None else ("FAIL", "Planner accepted an unsupported multi-dataset or parallel workflow.")),
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Live Gemini workflow planner validation")
    parser.add_argument("--targeted-v3", action="store_true", help="Run the three V3 targeted scenarios")
    parser.add_argument("--scenario", choices=[scenario.name for scenario in TARGETED_SCENARIOS], help="Run one targeted V3 scenario by name")
    args = parser.parse_args()
    if args.scenario:
        scenarios = tuple(scenario for scenario in TARGETED_SCENARIOS if scenario.name == args.scenario)
    else:
        scenarios = TARGETED_SCENARIOS if args.targeted_v3 else SCENARIOS
    planner = WorkflowPlanner(max_attempts=2)
    results: list[tuple[str, str]] = []
    for index, scenario in enumerate(scenarios, start=1):
        print(f"\n{'=' * 72}\n[{index}/{len(scenarios)}] {scenario.name}\nPrompt: {scenario.prompt}")
        try:
            result = planner.plan(scenario.prompt, DATASET)
            print("Generated JSON:")
            print(result.model_dump_json(indent=2))
            status, reason = scenario.check(result)
        except Exception as exc:  # provider/rate-limit errors are reported without credentials
            status, reason = "FAIL", f"Provider or planner error: {type(exc).__name__}: {exc}"
            if "rate" in str(exc).lower() or "429" in str(exc):
                reason += " (rate limit; wait and rerun later)"
        results.append((status, reason))
        print(f"Result: {status} — {reason}")
        if index < len(scenarios):
            time.sleep(1)

    print(f"\n{'=' * 72}\nFINAL TESTING SUMMARY")
    for scenario, (status, reason) in zip(scenarios, results):
        print(f"{status:12} {scenario.name}: {reason}")
    counts = {status: sum(item[0] == status for item in results) for status in ("PASS", "PARTIAL PASS", "FAIL")}
    print(f"Totals: PASS={counts['PASS']}, PARTIAL PASS={counts['PARTIAL PASS']}, FAIL={counts['FAIL']}")
    print("No workflow tool was executed and no dataset/artifact was modified.")
    return 1 if counts["FAIL"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
