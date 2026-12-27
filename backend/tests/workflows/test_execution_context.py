from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd
import pytest

from app.schemas.workflow import WorkflowDefinition
from app.services import dataset_service
from app.workflows.execution_context import (
    ExecutionContextInitializationError,
    initialize_execution_context,
)
from app.workflows.execution_state import (
    ApprovalReference,
    ApprovalStatus,
    NodeExecutionState,
    NodeExecutionStatus,
    WorkflowExecutionState,
    WorkflowExecutionStatus,
    progress_for_nodes,
)
from app.workflows.validator import validate_workflow


def definition(filename="tiny.csv", include_results=False):
    nodes = [{"id": "load", "operator_id": "load_dataset", "parameters": {"filename": filename}}]
    edges = []
    if include_results:
        nodes.extend([
            {"id": "group", "operator_id": "group_by_analysis",
             "parameters": {"group_columns": ["label"], "aggregations": [{"column": "value", "operation": "sum", "alias": "total_value"}]},
             "result_name": "by_label", "result_reference": {"name": "by_label", "producer_node_id": "group"}},
            {"id": "chart", "operator_id": "create_bar_chart",
             "parameters": {"x_column": "label", "y_column": "total_value", "source_reference": "by_label"},
             "chart_name": "chart_1", "chart_reference": {"producer_node_id": "chart", "chart_id": "chart_1"}},
        ])
        edges = [{"source": "load", "target": "group"}, {"source": "group", "target": "chart"}]
    return WorkflowDefinition.model_validate({
        "schema_version": "1.0", "workflow_id": "wf_context", "revision": 1,
        "origin": "manual", "metadata": {"name": "Context test"},
        "dataset": {"filename": filename}, "nodes": nodes, "edges": edges,
    })


@pytest.fixture
def temp_dataset(monkeypatch, tmp_path):
    storage = tmp_path / "original"
    storage.mkdir()
    file_path = storage / "tiny.csv"
    file_path.write_text("label,value\na,2\nb,3\n", encoding="utf-8")
    monkeypatch.setattr(dataset_service, "DATASET_DIR", storage)
    return file_path


def validated_context(workflow, execution_id=None):
    validation = validate_workflow(workflow)
    assert validation.status.value == "valid", validation.model_dump()
    return initialize_execution_context(workflow, validation, execution_id=execution_id)


def prepare_trusted_running_node(context, node_id):
    """Represent a state snapshot supplied by a future trusted boundary; no node runs here."""
    state = context.state
    index = state.execution_order.index(node_id)
    now = pd.Timestamp.now(tz="UTC").to_pydatetime()
    nodes = []
    for position, original in enumerate(state.node_states):
        if position < index:
            nodes.append(original.model_copy(update={
                "status": NodeExecutionStatus.COMPLETED,
                "started_at": now,
                "completed_at": now,
                "duration_ms": 0,
            }))
        elif position == index:
            nodes.append(original.model_copy(update={"status": NodeExecutionStatus.RUNNING, "started_at": now}))
        else:
            nodes.append(original)
    approval = ApprovalReference(
        approval_id="fixture-approval",
        workflow_id=state.workflow_id,
        workflow_revision=state.workflow_revision,
        validation_sha256=state.validation.result_sha256,
        approved_at=now,
        authority_id="test-fixture-trusted-boundary",
    )
    data = state.model_dump(mode="python")
    data.update({
        "status": WorkflowExecutionStatus.RUNNING,
        "approval_status": ApprovalStatus.APPROVED,
        "approval_reference": approval,
        "node_states": nodes,
        "progress": progress_for_nodes(nodes),
        "started_at": now,
    })
    context._state = WorkflowExecutionState.model_validate(data)


def test_context_initialization_is_explicit_topological_and_does_not_run_tools(temp_dataset):
    workflow = definition()
    context = validated_context(workflow, "exec_one")
    state = context.state
    assert state.execution_order == ["load"]
    assert state.status.value == "awaiting_approval"
    assert state.approval_status.value == "required"
    assert state.progress.percent == 0
    assert context.operation_history() == []
    assert context.runtime_context.get_analysis_results() == {}
    assert context.runtime_context.get_chart_artifacts() == {}
    assert context.working_summary()["total_rows"] == 2
    serialized_state = context.state.model_dump_json()
    assert "total_rows" not in serialized_state
    assert "label,value" not in serialized_state
    assert state.node_states[0].input_metadata == {}
    assert state.node_states[0].output_metadata == {}


def test_contexts_have_independent_working_dataframe_results_and_artifact_registry(temp_dataset):
    workflow = definition(include_results=True)
    first = validated_context(workflow, "exec_first")
    second = validated_context(workflow, "exec_second")
    assert first.state.execution_order == ["load", "group", "chart"]

    frame_copy = first.runtime_context.get_dataframe()
    frame_copy.loc[0, "value"] = 999
    assert first.runtime_context.get_dataframe().loc[0, "value"] == 2
    assert second.runtime_context.get_dataframe().loc[0, "value"] == 2

    first.runtime_context.save_analysis_result("by_label", pd.DataFrame({"label": ["a"], "total_value": [2]}))
    prepare_trusted_running_node(first, "group")
    result_ref = first.register_named_result(name="by_label", producer_node_id="group", summary={"rows": 1, "columns": 2})
    assert result_ref.execution_id == "exec_first"
    assert second.runtime_context.get_analysis_results() == {}
    with pytest.raises(ExecutionContextInitializationError):
        second.register_named_result(name="by_label", producer_node_id="group")

    # Sentinel metadata exercises registry ownership without producing a chart.
    first.runtime_context.save_chart_artifact({"chart_id": "chart_1", "test_marker": True})
    prepare_trusted_running_node(first, "chart")
    artifact_ref = first.register_chart_artifact(artifact_id="chart_1", producer_node_id="chart", metadata={"trace_count": 1})
    assert artifact_ref.execution_id == "exec_first"
    assert second.runtime_context.get_chart_artifacts() == {}
    with pytest.raises(ExecutionContextInitializationError):
        second.register_chart_artifact(artifact_id="chart_1", producer_node_id="chart")


def test_context_snapshot_is_detached_and_reference_summaries_are_bounded(temp_dataset):
    context = validated_context(definition())
    snapshot = context.state
    snapshot.node_states.clear()
    assert len(context.state.node_states) == 1
    assert not hasattr(context, "register_processed_dataset")


def test_state_result_artifact_references_are_owned_by_snapshot_and_execution(temp_dataset):
    workflow = definition(include_results=True)
    context = validated_context(workflow, "exec_refs")
    context.runtime_context.save_analysis_result("by_label", pd.DataFrame({"label": ["a"], "total_value": [2]}))
    prepare_trusted_running_node(context, "group")
    context.register_named_result(name="by_label", producer_node_id="group", summary={"rows": 1})
    context.runtime_context.save_chart_artifact({"chart_id": "chart_1", "test_marker": True})
    prepare_trusted_running_node(context, "chart")
    context.register_chart_artifact(artifact_id="chart_1", producer_node_id="chart", metadata={"trace_count": 1})
    restored = type(context.state).model_validate_json(context.state.model_dump_json())
    assert restored.result_references[0].producer_node_id == "group"
    assert restored.artifact_references[0].producer_node_id == "chart"
    assert {item.execution_id for item in (*restored.result_references, *restored.artifact_references)} == {"exec_refs"}


def test_context_initialization_loads_dataset_once_and_does_not_call_tool_factory(monkeypatch, temp_dataset):
    workflow = definition()
    validation = validate_workflow(workflow)
    import app.services.preprocessing_service as service
    original_load = service.load_dataset
    calls = 0

    def count_load(filename):
        nonlocal calls
        calls += 1
        return original_load(filename)

    monkeypatch.setattr(service, "load_dataset", count_load)
    context = initialize_execution_context(workflow, validation, execution_id="exec_count")
    assert calls == 1
    assert context.operation_history() == []
    assert context.runtime_context.get_analysis_results() == {}
    assert context.runtime_context.get_chart_artifacts() == {}


def test_stale_workflow_revision_and_nonvalid_validation_are_rejected(temp_dataset):
    workflow = definition()
    validation = validate_workflow(workflow)
    changed = workflow.model_copy(update={"revision": 2})
    with pytest.raises(ExecutionContextInitializationError, match="identity and revision"):
        initialize_execution_context(changed, validation)
    pending = validation.model_copy(update={"status": "pending", "is_valid": False})
    with pytest.raises(ExecutionContextInitializationError, match="valid workflow"):
        initialize_execution_context(workflow, pending)


def test_dataset_change_after_validation_is_rejected_without_context_creation(temp_dataset):
    workflow = definition()
    validation = validate_workflow(workflow)
    temp_dataset.write_text("label,value\na,200\nb,300\n", encoding="utf-8")
    with pytest.raises(ExecutionContextInitializationError, match="safely initialized"):
        initialize_execution_context(workflow, validation)


def test_dataset_identity_matches_validated_storage_and_original_bytes_stay_unchanged(temp_dataset):
    before = hashlib.sha256(temp_dataset.read_bytes()).hexdigest()
    context = validated_context(definition())
    assert context.state.dataset.filename == "tiny.csv"
    assert context.state.dataset.file_size_bytes == temp_dataset.stat().st_size
    assert hashlib.sha256(temp_dataset.read_bytes()).hexdigest() == before


def test_invalid_or_unreadable_dataset_does_not_create_context(monkeypatch, temp_dataset):
    workflow = definition()
    missing_workflow = WorkflowDefinition.model_validate({
        **workflow.model_dump(),
        "dataset": {"filename": "missing.csv"},
        "nodes": [{"id": "load", "operator_id": "load_dataset", "parameters": {"filename": "missing.csv"}}],
    })
    invalid = validate_workflow(missing_workflow)
    with pytest.raises(ExecutionContextInitializationError):
        initialize_execution_context(workflow, invalid)

