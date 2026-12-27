from datetime import datetime, timedelta, timezone
import hashlib
import json

import pytest

from app.workflows.execution_state import (
    ApprovalReference,
    ApprovalStatus,
    NodeExecutionStatus,
    StructuredExecutionError,
    WorkflowExecutionState,
    WorkflowExecutionStatus,
)
from app.workflows.state_transitions import (
    InvalidStateTransition,
    complete_node,
    fail_node,
    start_node,
    transition_workflow,
)
from app.schemas.workflow import WorkflowDefinition
from app.workflows.execution_state import NodeExecutionState, progress_for_nodes, workflow_fingerprint


def make_state(**updates):
    workflow = WorkflowDefinition.model_validate({
        "schema_version": "1.0", "workflow_id": "wf_state", "revision": 3,
        "origin": "manual", "metadata": {"name": "State test"}, "dataset": {"filename": "state.csv"},
        "nodes": [
            {"id": "load", "operator_id": "load_dataset", "parameters": {"filename": "state.csv"}},
            {"id": "clean", "operator_id": "remove_duplicates", "parameters": {}},
        ], "edges": [{"source": "load", "target": "clean"}],
    })
    nodes = [NodeExecutionState(node_id="load", operator_id="load_dataset", execution_order=0), NodeExecutionState(node_id="clean", operator_id="remove_duplicates", execution_order=1)]
    dataset = {"filename": "state.csv", "format": "csv", "file_size_bytes": 19, "modified_at": datetime.now(timezone.utc)}
    dataset_payload = {"filename": dataset["filename"], "format": dataset["format"], "file_size_bytes": dataset["file_size_bytes"], "modified_at": dataset["modified_at"].isoformat()}
    dataset_fingerprint = hashlib.sha256(json.dumps(dataset_payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    data = {
        "execution_id": "exec_123", "workflow_id": workflow.workflow_id, "workflow_revision": workflow.revision,
        "workflow_snapshot_json": workflow.model_dump_json(), "workflow_sha256": workflow_fingerprint(workflow),
        "dataset": dataset,
        "validation": {"workflow_id": workflow.workflow_id, "workflow_revision": workflow.revision, "status": "valid", "result_sha256": "a" * 64, "dataset_fingerprint": dataset_fingerprint},
        "status": WorkflowExecutionStatus.AWAITING_APPROVAL, "approval_status": ApprovalStatus.REQUIRED,
        "execution_order": ["load", "clean"], "node_states": nodes, "progress": progress_for_nodes(nodes),
        "created_at": datetime.now(timezone.utc),
    }
    data.update(updates)
    return WorkflowExecutionState.model_validate(data)


def trusted_running_state():
    state = make_state(
        status="approved",
        approval_status=ApprovalStatus.APPROVED,
        approval_reference=ApprovalReference(
            approval_id="approval_external", workflow_id="wf_state", workflow_revision=3,
            validation_sha256="a" * 64, approved_at=datetime.now(timezone.utc), authority_id="trusted-test-boundary",
        ),
    )
    state = transition_workflow(state, WorkflowExecutionStatus.RUNNING, now=datetime.now(timezone.utc))
    return state


def test_validated_to_approval_queue_is_not_approval():
    state = make_state(status="validated", approval_status=ApprovalStatus.NOT_APPROVED)
    next_state = transition_workflow(state, WorkflowExecutionStatus.AWAITING_APPROVAL)
    assert next_state.status == WorkflowExecutionStatus.AWAITING_APPROVAL
    assert next_state.approval_status == ApprovalStatus.REQUIRED


def test_invalid_or_pending_validation_cannot_be_marked_validated():
    state = make_state()
    pending_validation = state.validation.model_copy(update={"status": "pending"})
    state = state.model_copy(update={"status": WorkflowExecutionStatus.DRAFT, "approval_status": ApprovalStatus.NOT_APPROVED, "validation": pending_validation})
    with pytest.raises(InvalidStateTransition):
        transition_workflow(state, WorkflowExecutionStatus.VALIDATED)


def test_no_approval_transition_or_implicit_run_path():
    state = make_state()
    with pytest.raises(InvalidStateTransition, match="trusted approval"):
        transition_workflow(state, WorkflowExecutionStatus.APPROVED)
    with pytest.raises(InvalidStateTransition):
        transition_workflow(state, WorkflowExecutionStatus.RUNNING)


def test_nodes_transition_in_sequential_order_and_progress_is_derived():
    state = trusted_running_state()
    with pytest.raises(InvalidStateTransition, match="upstream"):
        start_node(state, "clean")
    started = start_node(state, "load")
    assert started.node_states[0].status == NodeExecutionStatus.RUNNING
    now = started.node_states[0].started_at + timedelta(seconds=1)
    first = complete_node(started, "load", output_metadata={"rows": 3}, now=now)
    second = start_node(first, "clean", now=now)
    completed = complete_node(second, "clean", now=now + timedelta(seconds=2))
    assert completed.status == WorkflowExecutionStatus.COMPLETED
    assert completed.progress.percent == 100
    assert completed.progress.completed_nodes == 2


def test_failed_node_marks_downstream_skipped_and_never_completed():
    state = start_node(trusted_running_state(), "load")
    error = StructuredExecutionError(code="NODE.DATA_ERROR", message="Input tidak dapat diproses.", node_id="load", operator_id="load_dataset")
    failed = fail_node(state, "load", error)
    assert failed.status == WorkflowExecutionStatus.FAILED
    assert failed.node_states[0].status == NodeExecutionStatus.FAILED
    assert failed.node_states[1].status == NodeExecutionStatus.SKIPPED
    assert failed.progress.completed_nodes == 0


def test_terminal_states_cannot_restart_or_be_rewritten():
    state = trusted_running_state()
    started = start_node(state, "load")
    failed = fail_node(started, "load", StructuredExecutionError(code="NODE.FAIL", message="Failed"))
    with pytest.raises(InvalidStateTransition):
        transition_workflow(failed, WorkflowExecutionStatus.RUNNING)
    with pytest.raises(InvalidStateTransition):
        start_node(failed, "clean")


def test_cancellation_skips_unfinished_nodes_and_invalidates_prior_approval():
    state = start_node(trusted_running_state(), "load")
    cancelled = transition_workflow(state, WorkflowExecutionStatus.CANCELLED)
    assert cancelled.status == WorkflowExecutionStatus.CANCELLED
    assert cancelled.approval_status == ApprovalStatus.INVALIDATED
    assert cancelled.approval_reference is None
    assert all(node.status == NodeExecutionStatus.SKIPPED for node in cancelled.node_states)

