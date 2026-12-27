from __future__ import annotations

import csv
import hashlib
import json
import statistics
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pytest

from app.schemas.workflow import (
    ChartArtifactReference,
    DatasetReference,
    NamedResultReference,
    WorkflowDefinition,
    WorkflowEdge,
    WorkflowMetadata,
    WorkflowNode,
)
from app.services import dataset_service, preprocessing_service, visualization_service
from app.services.preprocessing_context import PreprocessingContext
from app.workflows.execution_context import WorkflowExecutionContext, initialize_execution_context
from app.workflows.execution_state import (
    ApprovalReference,
    ApprovalStatus,
    WorkflowExecutionState,
    WorkflowExecutionStatus,
    validation_fingerprint,
)
from app.workflows.executor import (
    ExecutionAuthorizationError,
    OperatorExecutionAdapter,
    SequentialWorkflowExecutor,
    execute_workflow,
)
from app.workflows.registry import list_operators, resolve_tool_binding
from app.workflows.validator import validate_workflow


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SALES_DIRTY = PROJECT_ROOT / "storage" / "datasets" / "original" / "sales_dirty.csv"


class _TestOnlyAuthorization:
    """Fixture-only trusted boundary; deliberately not shipped as a provider."""

    def verify(self, state, validation) -> bool:
        return (
            state.status == WorkflowExecutionStatus.APPROVED
            and state.approval_reference is not None
            and state.validation.result_sha256 == validation_fingerprint(validation)
        )


def _workflow(origin: str = "manual", *, reverse_node_storage: bool = False) -> WorkflowDefinition:
    nodes = [
        WorkflowNode(id="load", operator_id="load_dataset", parameters={"filename": "sales_dirty.csv"}),
        WorkflowNode(id="dedupe", operator_id="remove_duplicates", parameters={}),
        WorkflowNode(
            id="missing",
            operator_id="handle_missing_values",
            parameters={"columns": ["quantity", "price"], "strategy": "median"},
        ),
        WorkflowNode(
            id="revenue",
            operator_id="create_calculated_column",
            parameters={
                "new_column": "revenue",
                "operation": "multiply",
                "left": {"type": "column", "value": "quantity"},
                "right": {"type": "column", "value": "price"},
                "overwrite": False,
            },
        ),
        WorkflowNode(
            id="group",
            operator_id="group_by_analysis",
            parameters={
                "group_columns": ["product"],
                "aggregations": [{"column": "revenue", "operation": "sum", "alias": "total_revenue"}],
            },
            result_reference=NamedResultReference(name="product_revenue", producer_node_id="group"),
            result_name="product_revenue",
        ),
        WorkflowNode(
            id="chart",
            operator_id="create_bar_chart",
            parameters={
                "x_column": "product",
                "y_column": "total_revenue",
                "source_reference": "product_revenue",
                "title": "Revenue by Product",
            },
            chart_reference=ChartArtifactReference(producer_node_id="chart", chart_id="revenue_chart"),
            chart_name="revenue_chart",
        ),
        WorkflowNode(
            id="export",
            operator_id="export_chart",
            parameters={"chart_id": "revenue_chart", "output_format": "json", "filename": "revenue-chart.json"},
        ),
        WorkflowNode(
            id="save",
            operator_id="save_processed_dataset",
            parameters={"filename": "sales_processed.csv"},
        ),
    ]
    if reverse_node_storage:
        nodes = list(reversed(nodes))
    ids = ["load", "dedupe", "missing", "revenue", "group", "chart", "export", "save"]
    edges = [WorkflowEdge(source=left, target=right) for left, right in zip(ids, ids[1:])]
    return WorkflowDefinition(
        schema_version="1.0",
        workflow_id=f"wf_executor_{origin}",
        revision=1,
        origin=origin,
        metadata=WorkflowMetadata(name="Executor E2E", description="Actual sequential operator run"),
        dataset=DatasetReference(filename="sales_dirty.csv"),
        nodes=nodes,
        edges=edges,
    )


def _isolated_storage(monkeypatch, tmp_path):
    original_dir = tmp_path / "original"
    original_dir.mkdir()
    source = original_dir / "sales_dirty.csv"
    source.write_bytes(SALES_DIRTY.read_bytes())
    processed = tmp_path / "processed"
    charts = tmp_path / "charts"
    monkeypatch.setattr(dataset_service, "DATASET_DIR", original_dir)
    monkeypatch.setattr(preprocessing_service, "BACKEND_DIR", tmp_path)
    monkeypatch.setattr(preprocessing_service, "PROCESSED_DATASET_DIR", processed)
    monkeypatch.setattr(visualization_service, "CHART_DIR", charts)
    return source, processed, charts


def _approved_context(workflow, validation):
    unapproved = initialize_execution_context(workflow, validation)
    data = unapproved.state.model_dump(mode="python")
    data.update(
        status=WorkflowExecutionStatus.APPROVED,
        approval_status=ApprovalStatus.APPROVED,
        approval_reference=ApprovalReference(
            approval_id="pytest-only-approval",
            workflow_id=workflow.workflow_id,
            workflow_revision=workflow.revision,
            validation_sha256=validation_fingerprint(validation),
            approved_at=datetime.now(timezone.utc),
            authority_id="pytest-fixture",
        ),
    )
    approved = WorkflowExecutionState.model_validate(data)
    return WorkflowExecutionContext(approved, unapproved.runtime_context)


def _independent_expected_sales(source: Path):
    with source.open(newline="", encoding="utf-8") as handle:
        raw_rows = list(csv.DictReader(handle))
    seen = set()
    rows = []
    duplicate_count = 0
    for row in raw_rows:
        key = tuple(row.values())
        if key in seen:
            duplicate_count += 1
            continue
        seen.add(key)
        rows.append(dict(row))
    quantities = [float(row["quantity"]) for row in rows if row["quantity"] != ""]
    prices = [float(row["price"]) for row in rows if row["price"] != ""]
    quantity_median = statistics.median(quantities)
    price_median = statistics.median(prices)
    totals: dict[str, float] = {}
    revenue_values: list[float] = []
    for row in rows:
        quantity = quantity_median if row["quantity"] == "" else float(row["quantity"])
        price = price_median if row["price"] == "" else float(row["price"])
        revenue = quantity * price
        revenue_values.append(revenue)
        totals[row["product"]] = totals.get(row["product"], 0.0) + revenue
    return {
        "source_rows": len(raw_rows),
        "deduplicated_rows": len(rows),
        "duplicate_rows": duplicate_count,
        "quantity_median": quantity_median,
        "price_median": price_median,
        "revenue_values": revenue_values,
        "grouped": dict(sorted(totals.items())),
    }


@pytest.mark.parametrize("origin", ["ai", "manual"])
def test_actual_sequential_workflow_end_to_end(origin, monkeypatch, tmp_path):
    source, processed_dir, charts_dir = _isolated_storage(monkeypatch, tmp_path)
    original_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    expected = _independent_expected_sales(source)
    workflow = _workflow(origin=origin, reverse_node_storage=True)
    validation = validate_workflow(workflow)
    assert validation.is_valid, validation.errors
    context = _approved_context(workflow, validation)

    result = execute_workflow(
        context,
        validation,
        authorization_verifier=_TestOnlyAuthorization(),
    )

    state = result.state
    assert state.status == WorkflowExecutionStatus.COMPLETED, state.error.model_dump() if state.error else state.status
    assert state.execution_order == ["load", "dedupe", "missing", "revenue", "group", "chart", "export", "save"]
    assert all(node.status.value == "completed" for node in state.node_states)
    assert state.progress.completed_nodes == 8 and state.progress.percent == 100
    assert state.node_states[1].output_metadata["working_rows"] == expected["deduplicated_rows"]
    assert state.node_states[2].output_metadata["working_rows"] == expected["deduplicated_rows"]
    history = result.operation_history()
    dedupe_entry = next(entry for entry in history if entry["operation"] == "remove_duplicates")
    actual_duplicate_count = dedupe_entry["before"]["duplicate_rows"] - dedupe_entry["after"]["duplicate_rows"]
    assert actual_duplicate_count == expected["duplicate_rows"]

    working = result.runtime_context.get_dataframe()
    assert len(working) == expected["deduplicated_rows"]
    assert int(working["quantity"].isna().sum()) == 0
    assert int(working["price"].isna().sum()) == 0
    assert working["revenue"].tolist() == pytest.approx(expected["revenue_values"])

    grouped = result.runtime_context.get_analysis_result("product_revenue")
    actual_grouped = {
        str(row.product): float(row.total_revenue)
        for row in grouped.itertuples(index=False)
    }
    assert actual_grouped == pytest.approx(expected["grouped"])
    chart_ref = next(ref for ref in state.artifact_references if ref.artifact_kind == "chart")
    chart = result.runtime_context.get_chart_artifact(chart_ref.artifact_id)
    actual_chart = dict(zip(chart["data"][0]["x"], chart["data"][0]["y"]))
    assert actual_chart == pytest.approx(expected["grouped"])

    assert len(state.processed_datasets) == 1
    saved = processed_dir / state.processed_datasets[0].filename
    reloaded = pd.read_csv(saved)
    pd.testing.assert_frame_equal(reloaded, working, check_dtype=False)
    export_path = charts_dir / "revenue-chart.json"
    exported = json.loads(export_path.read_text(encoding="utf-8"))
    assert exported["chart_type"] == "bar"
    assert dict(zip(exported["data"][0]["x"], exported["data"][0]["y"])) == pytest.approx(expected["grouped"])
    export_ref = next(ref for ref in state.artifact_references if ref.artifact_kind == "export")
    assert export_ref.producer_node_id == "export"
    assert export_ref.metadata["source_chart_id"] == chart_ref.artifact_id
    assert [entry["operation"] for entry in result.operation_history()]
    assert hashlib.sha256(source.read_bytes()).hexdigest() == original_hash

    print(json.dumps({
        "origin": origin,
        "execution_status": state.status.value,
        "execution_order": state.execution_order,
        "expected": expected,
        "actual": {
            "node_statuses": [
                {
                    "node_id": node.node_id,
                    "operator_id": node.operator_id,
                    "status": node.status.value,
                }
                for node in state.node_states
            ],
            "dataset_summary": result.working_summary(),
            "rows_after_deduplication": len(working),
            "duplicates_removed": actual_duplicate_count,
            "remaining_quantity_missing": int(working["quantity"].isna().sum()),
            "remaining_price_missing": int(working["price"].isna().sum()),
            "quantity_median": float(working["quantity"].median()),
            "price_median": float(working["price"].median()),
            "grouped_revenue": actual_grouped,
            "named_result_references": [item.model_dump(mode="json") for item in state.result_references],
            "chart_references": [
                item.model_dump(mode="json")
                for item in state.artifact_references
                if item.artifact_kind == "chart"
            ],
            "export_references": [
                item.model_dump(mode="json")
                for item in state.artifact_references
                if item.artifact_kind == "export"
            ],
            "processed_filename": saved.name,
            "processed_dataset_references": [
                item.model_dump(mode="json") for item in state.processed_datasets
            ],
            "chart_export_bytes": export_path.stat().st_size,
        },
    }, indent=2, sort_keys=True))


def test_executor_preserves_multiple_charts_named_results_updates_and_exports(monkeypatch, tmp_path):
    _, _, charts_dir = _isolated_storage(monkeypatch, tmp_path)
    nodes = [
        WorkflowNode(id="load", operator_id="load_dataset", parameters={"filename": "sales_dirty.csv"}),
        WorkflowNode(
            id="group",
            operator_id="group_by_analysis",
            parameters={
                "group_columns": ["product"],
                "aggregations": [{"column": "price", "operation": "sum", "alias": "total_price"}],
            },
            result_reference=NamedResultReference(name="product_prices", producer_node_id="group"),
            result_name="product_prices",
        ),
        WorkflowNode(
            id="bar_one", operator_id="create_bar_chart",
            parameters={"x_column": "product", "y_column": "total_price", "source_reference": "product_prices", "title": "Bar One"},
            chart_reference=ChartArtifactReference(producer_node_id="bar_one", chart_id="logical_bar_one"),
            chart_name="logical_bar_one",
        ),
        WorkflowNode(
            id="horizontal", operator_id="create_horizontal_bar_chart",
            parameters={"x_column": "product", "y_column": "total_price", "source_reference": "product_prices", "title": "Horizontal"},
            chart_reference=ChartArtifactReference(producer_node_id="horizontal", chart_id="logical_horizontal"),
            chart_name="logical_horizontal",
        ),
        WorkflowNode(
            id="bar_two", operator_id="create_bar_chart",
            parameters={"x_column": "product", "y_column": "total_price", "source_reference": "product_prices", "title": "Bar Two"},
            chart_reference=ChartArtifactReference(producer_node_id="bar_two", chart_id="logical_bar_two"),
            chart_name="logical_bar_two",
        ),
        WorkflowNode(
            id="update_one", operator_id="update_chart_configuration",
            parameters={"chart_id": "logical_bar_one", "chart_config": {"template": "plotly_dark"}},
        ),
        WorkflowNode(
            id="export_horizontal", operator_id="export_chart",
            parameters={"chart_id": "logical_horizontal", "output_format": "json", "filename": "horizontal-only.json"},
        ),
        WorkflowNode(
            id="export_bar_two", operator_id="export_chart",
            parameters={"chart_id": "logical_bar_two", "output_format": "json", "filename": "bar-two-only.json"},
        ),
    ]
    edges = [
        WorkflowEdge(source=source, target=target)
        for source, target in zip(
            ["load", "group", "bar_one", "horizontal", "bar_two", "update_one", "export_horizontal"],
            ["group", "bar_one", "horizontal", "bar_two", "update_one", "export_horizontal", "export_bar_two"],
        )
    ]
    workflow = WorkflowDefinition(
        schema_version="1.0", workflow_id="wf_multiple_charts", revision=1, origin="manual",
        metadata=WorkflowMetadata(name="Multiple chart execution", description="Chart registry isolation"),
        dataset=DatasetReference(filename="sales_dirty.csv"), nodes=nodes, edges=edges,
    )
    validation = validate_workflow(workflow)
    assert validation.is_valid, validation.errors
    context = _approved_context(workflow, validation)
    original_working = context.runtime_context.get_dataframe().copy(deep=True)

    result = execute_workflow(context, validation, authorization_verifier=_TestOnlyAuthorization())

    assert result.state.status == WorkflowExecutionStatus.COMPLETED
    charts = [item for item in result.state.artifact_references if item.artifact_kind == "chart"]
    assert len(charts) == 3
    assert len({item.artifact_id for item in charts}) == 3
    assert {item.producer_node_id for item in charts} == {"bar_one", "horizontal", "bar_two"}
    logical_to_runtime = {
        item.metadata["workflow_chart_id"]: item.artifact_id for item in charts
    }
    assert set(logical_to_runtime) == {"logical_bar_one", "logical_horizontal", "logical_bar_two"}
    assert len(result.runtime_context.get_chart_artifacts()) == 3

    bar_one = result.runtime_context.get_chart_artifact(logical_to_runtime["logical_bar_one"])
    horizontal = result.runtime_context.get_chart_artifact(logical_to_runtime["logical_horizontal"])
    bar_two = result.runtime_context.get_chart_artifact(logical_to_runtime["logical_bar_two"])
    assert bar_one["chart_type"] == "bar"
    assert horizontal["chart_type"] == "horizontal_bar"
    assert bar_two["chart_type"] == "bar"
    assert bar_one["config"]["template"] == "plotly_dark"
    assert horizontal["config"].get("template") != "plotly_dark"
    assert bar_two["config"].get("template") != "plotly_dark"
    assert bar_one["chart_id"] != bar_two["chart_id"]

    exported_horizontal = json.loads((charts_dir / "horizontal-only.json").read_text(encoding="utf-8"))
    exported_bar_two = json.loads((charts_dir / "bar-two-only.json").read_text(encoding="utf-8"))
    assert exported_horizontal["chart_id"] == logical_to_runtime["logical_horizontal"]
    assert exported_horizontal["chart_type"] == "horizontal_bar"
    assert exported_bar_two["chart_id"] == logical_to_runtime["logical_bar_two"]
    assert exported_bar_two["chart_type"] == "bar"
    exports = [item for item in result.state.artifact_references if item.artifact_kind == "export"]
    assert {item.metadata["source_chart_id"] for item in exports} == {
        logical_to_runtime["logical_horizontal"], logical_to_runtime["logical_bar_two"]
    }
    pd.testing.assert_frame_equal(result.runtime_context.get_dataframe(), original_working)
    assert result.state.result_references[0].name == "product_prices"
    assert result.state.result_references[0].producer_node_id == "group"
    assert result.state.node_states[1].result_reference == "product_prices"
    assert result.state.node_states[2].artifact_references == [logical_to_runtime["logical_bar_one"]]
    assert set(result.state.node_states[3].artifact_references) == {logical_to_runtime["logical_horizontal"]}
    assert set(result.state.node_states[4].artifact_references) == {logical_to_runtime["logical_bar_two"]}
    assert len(result.state.artifact_references) == 5

    print(json.dumps({
        "execution_status": result.state.status.value,
        "node_statuses": [
            {"node_id": item.node_id, "operator_id": item.operator_id, "status": item.status.value}
            for item in result.state.node_states
        ],
        "named_results": [item.model_dump(mode="json") for item in result.state.result_references],
        "chart_references": [item.model_dump(mode="json") for item in charts],
        "export_references": [item.model_dump(mode="json") for item in exports],
        "working_dataframe_unchanged": True,
    }, indent=2, sort_keys=True))


def test_independent_execution_contexts_do_not_share_runtime_mutation(monkeypatch, tmp_path):
    _isolated_storage(monkeypatch, tmp_path)
    workflow = _workflow()
    validation = validate_workflow(workflow)
    left = _approved_context(workflow, validation)
    right = _approved_context(workflow, validation)
    executor = SequentialWorkflowExecutor(_TestOnlyAuthorization())

    executor.execute(left, validation)

    assert left.state.status == WorkflowExecutionStatus.COMPLETED
    assert right.state.status == WorkflowExecutionStatus.APPROVED
    assert "revenue" not in right.runtime_context.get_dataframe().columns
    assert right.runtime_context.get_chart_artifacts() == {}


def test_all_registered_operators_have_registry_backed_adapter_coverage(monkeypatch, tmp_path):
    _isolated_storage(monkeypatch, tmp_path)
    context = PreprocessingContext("sales_dirty.csv")
    operators = list_operators()
    assert len(operators) == 32
    adapter = OperatorExecutionAdapter()
    assert callable(adapter.execute)
    for definition in operators:
        binding = resolve_tool_binding(definition.operator_id, context)
        if definition.operator_id == "load_dataset":
            assert callable(binding)
        else:
            assert hasattr(binding, "invoke"), definition.operator_id


def test_execution_denies_missing_or_negative_authorization_before_operator_call(monkeypatch, tmp_path):
    _isolated_storage(monkeypatch, tmp_path)
    workflow = _workflow()
    validation = validate_workflow(workflow)
    context = initialize_execution_context(workflow, validation)
    history_before = context.operation_history()
    with pytest.raises(ExecutionAuthorizationError):
        execute_workflow(context, validation)
    assert context.state.status == WorkflowExecutionStatus.AWAITING_APPROVAL
    assert context.operation_history() == history_before

    approved = _approved_context(workflow, validation)
    with pytest.raises(ExecutionAuthorizationError):
        execute_workflow(approved, validation, authorization_verifier=type("Deny", (), {"verify": lambda *_: False})())
    assert approved.state.status == WorkflowExecutionStatus.APPROVED
    assert approved.operation_history() == []


def test_dataset_identity_change_after_approval_is_rejected(monkeypatch, tmp_path):
    source, processed_dir, _ = _isolated_storage(monkeypatch, tmp_path)
    workflow = _workflow()
    validation = validate_workflow(workflow)
    context = _approved_context(workflow, validation)
    source.write_text(source.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(ExecutionAuthorizationError, match="Dataset changed"):
        execute_workflow(context, validation, authorization_verifier=_TestOnlyAuthorization())
    assert context.state.status == WorkflowExecutionStatus.APPROVED
    assert not processed_dir.exists()


def test_stale_validation_revision_is_rejected_before_execution(monkeypatch, tmp_path):
    _isolated_storage(monkeypatch, tmp_path)
    workflow = _workflow()
    validation = validate_workflow(workflow)
    context = _approved_context(workflow, validation)
    stale_validation = validation.model_copy(update={"revision": workflow.revision + 1})
    with pytest.raises(ExecutionAuthorizationError, match="stale"):
        execute_workflow(context, stale_validation, authorization_verifier=_TestOnlyAuthorization())
    assert context.state.status == WorkflowExecutionStatus.APPROVED
    assert context.operation_history() == []


def test_invalid_workflow_validation_is_rejected_before_execution(monkeypatch, tmp_path):
    _isolated_storage(monkeypatch, tmp_path)
    workflow = _workflow()
    validation = validate_workflow(workflow)
    context = _approved_context(workflow, validation)
    invalid_workflow = workflow.model_copy(
        update={
            "revision": workflow.revision + 1,
            "nodes": [WorkflowNode(id="dangling", operator_id="descriptive_statistics")],
            "edges": [],
        }
    )
    invalid_validation = validate_workflow(invalid_workflow)
    assert invalid_validation.status.value == "invalid"
    with pytest.raises(ExecutionAuthorizationError, match="valid workflow validation"):
        execute_workflow(context, invalid_validation, authorization_verifier=_TestOnlyAuthorization())
    assert context.state.status == WorkflowExecutionStatus.APPROVED
    assert context.operation_history() == []


def test_runtime_operator_failure_skips_downstream_without_running_them(monkeypatch, tmp_path):
    _isolated_storage(monkeypatch, tmp_path)
    workflow = _workflow()
    validation = validate_workflow(workflow)
    context = _approved_context(workflow, validation)

    class _FailAtCalculatedColumn(OperatorExecutionAdapter):
        def execute(self, node, workflow, execution_context):
            if node.operator_id == "create_calculated_column":
                raise ValueError("internal failure details must be sanitized")
            return super().execute(node, workflow, execution_context)

    executor = SequentialWorkflowExecutor(_TestOnlyAuthorization())
    executor._operator_adapter = _FailAtCalculatedColumn()
    result = executor.execute(context, validation)
    state = result.state
    assert state.status == WorkflowExecutionStatus.FAILED
    assert state.node_states[0].status.value == "completed"
    assert state.node_states[1].status.value == "completed"
    assert state.node_states[2].status.value == "completed"
    assert state.node_states[3].status.value == "failed"
    assert all(node.status.value == "skipped" for node in state.node_states[4:])
    assert "internal failure details" not in state.error.message


def test_downstream_failure_preserves_prior_real_chart_artifacts(monkeypatch, tmp_path):
    _, _, charts_dir = _isolated_storage(monkeypatch, tmp_path)
    workflow = _workflow()
    validation = validate_workflow(workflow)
    context = _approved_context(workflow, validation)

    class _FailAtSave(OperatorExecutionAdapter):
        def execute(self, node, workflow, execution_context):
            if node.operator_id == "save_processed_dataset":
                raise ValueError("isolated test failure")
            return super().execute(node, workflow, execution_context)

    executor = SequentialWorkflowExecutor(_TestOnlyAuthorization())
    executor._operator_adapter = _FailAtSave()
    failed = executor.execute(context, validation)

    assert failed.state.status == WorkflowExecutionStatus.FAILED
    assert failed.state.node_states[-1].status.value == "failed"
    assert (charts_dir / "revenue-chart.json").is_file()
    assert any(item.artifact_kind == "chart" for item in failed.state.artifact_references)
    assert any(item.artifact_kind == "export" for item in failed.state.artifact_references)
    assert failed.state.processed_datasets == []


def test_duplicate_execution_claim_is_rejected(monkeypatch, tmp_path):
    _isolated_storage(monkeypatch, tmp_path)
    workflow = _workflow()
    validation = validate_workflow(workflow)
    context = _approved_context(workflow, validation)
    executor = SequentialWorkflowExecutor(_TestOnlyAuthorization())
    completed = executor.execute(context, validation)
    assert completed.state.status == WorkflowExecutionStatus.COMPLETED, completed.state.error.model_dump() if completed.state.error else completed.state.status
    with pytest.raises(ExecutionAuthorizationError):
        executor.execute(completed, validation)

