from __future__ import annotations

import json
import hashlib
from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from app.schemas.workflow import WorkflowDefinition
from app.workflows.execution_state import (
    ApprovalStatus,
    ExecutionDatasetIdentity,
    ExecutionProgress,
    NodeExecutionState,
    NodeExecutionStatus,
    StructuredExecutionError,
    ValidationResultReference,
    WorkflowExecutionState,
    WorkflowExecutionStatus,
    progress_for_nodes,
    workflow_fingerprint,
)
from app.workflows.validation_types import ValidationStatus


def workflow() -> WorkflowDefinition:
    return WorkflowDefinition.model_validate({
        "schema_version": "1.0", "workflow_id": "wf_state", "revision": 3,
        "origin": "manual", "metadata": {"name": "State test"},
        "dataset": {"filename": "state.csv"},
        "nodes": [
            {"id": "load", "operator_id": "load_dataset", "parameters": {"filename": "state.csv"}},
            {"id": "clean", "operator_id": "remove_duplicates", "parameters": {}},
        ],
        "edges": [{"source": "load", "target": "clean"}],
    })


def make_state(**updates) -> WorkflowExecutionState:
    value = workflow()
    dataset = {"filename": "state.csv", "format": "csv", "file_size_bytes": 19, "modified_at": datetime.now(timezone.utc)}
    dataset_payload = {"filename": dataset["filename"], "format": dataset["format"], "file_size_bytes": dataset["file_size_bytes"], "modified_at": dataset["modified_at"].isoformat()}
    dataset_fingerprint = hashlib.sha256(json.dumps(dataset_payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    nodes = [
        NodeExecutionState(node_id="load", operator_id="load_dataset", execution_order=0),
        NodeExecutionState(node_id="clean", operator_id="remove_duplicates", execution_order=1),
    ]
    payload = {
        "execution_id": "exec_123",
        "workflow_id": value.workflow_id,
        "workflow_revision": value.revision,
        "workflow_snapshot_json": value.model_dump_json(),
        "workflow_sha256": workflow_fingerprint(value),
        "dataset": dataset,
        "validation": {"workflow_id": value.workflow_id, "workflow_revision": value.revision, "status": "valid", "result_sha256": "a" * 64, "dataset_fingerprint": dataset_fingerprint},
        "status": WorkflowExecutionStatus.AWAITING_APPROVAL,
        "approval_status": ApprovalStatus.REQUIRED,
        "execution_order": ["load", "clean"],
        "node_states": nodes,
        "progress": progress_for_nodes(nodes),
        "created_at": datetime.now(timezone.utc),
    }
    payload.update(updates)
    return WorkflowExecutionState.model_validate(payload)


def test_workflow_state_json_round_trip_keeps_snapshot_and_identity():
    state = make_state()
    restored = WorkflowExecutionState.model_validate_json(state.model_dump_json())
    assert restored == state
    assert json.loads(restored.workflow_snapshot_json)["revision"] == 3
    assert restored.status == WorkflowExecutionStatus.AWAITING_APPROVAL


@pytest.mark.parametrize("updates", [
    {"workflow_revision": 2},
    {"workflow_sha256": "b" * 64},
    {"validation": {"workflow_id": "wf_state", "workflow_revision": 2, "status": "valid", "result_sha256": "a" * 64, "dataset_fingerprint": "d" * 64}},
    {"execution_order": ["clean", "load"]},
    {"progress": ExecutionProgress(total_nodes=2, pending_nodes=1, running_nodes=0, completed_nodes=1, failed_nodes=0, skipped_nodes=0, percent=50)},
    {"status": "running", "approval_status": "required", "started_at": datetime.now(timezone.utc)},
    {"status": "completed", "approval_status": "approved", "completed_at": datetime.now(timezone.utc)},
])
def test_state_rejects_stale_or_contradictory_combinations(updates):
    with pytest.raises(ValidationError):
        make_state(**updates)


def test_state_rejects_invalid_dataset_and_node_identity():
    with pytest.raises(ValidationError):
        ExecutionDatasetIdentity(filename="../state.csv", format="csv", file_size_bytes=1, modified_at=datetime.now(timezone.utc))
    nodes = [NodeExecutionState(node_id="load", operator_id="load_dataset", execution_order=0)]
    with pytest.raises(ValidationError):
        make_state(node_states=nodes, progress=progress_for_nodes(nodes))


def test_node_state_contract_and_structured_error():
    error = StructuredExecutionError(code="NODE.TOOL_FAILED", message="Operator gagal.", node_id="clean", operator_id="remove_duplicates")
    failed = NodeExecutionState(
        node_id="clean", operator_id="remove_duplicates", execution_order=1,
        status=NodeExecutionStatus.FAILED,
        started_at=datetime.now(timezone.utc), completed_at=datetime.now(timezone.utc),
        duration_ms=0, error=error,
    )
    assert NodeExecutionState.model_validate_json(failed.model_dump_json()) == failed
    with pytest.raises(ValidationError):
        NodeExecutionState(node_id="clean", operator_id="remove_duplicates", execution_order=1, status="failed")


def test_reference_ownership_and_bounded_summary_are_serializable():
    state = make_state()
    assert state.model_dump(mode="json")["result_references"] == []
    with pytest.raises(ValidationError):
        make_state(result_references=[{"execution_id": "other", "name": "r", "producer_node_id": "clean", "result_kind": "structured"}])


def test_progress_uses_terminal_node_states():
    now = datetime.now(timezone.utc)
    nodes = [
        NodeExecutionState(node_id="load", operator_id="load_dataset", execution_order=0,
                           status="completed", started_at=now, completed_at=now, duration_ms=0),
        NodeExecutionState(node_id="clean", operator_id="remove_duplicates", execution_order=1,
                           status="skipped", completed_at=now),
    ]
    result = progress_for_nodes(nodes)
    assert (result.completed_nodes, result.skipped_nodes, result.percent) == (1, 1, 100)

