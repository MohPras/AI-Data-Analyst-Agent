"""Pure lifecycle transitions for workflow and node execution metadata.

Transitions update state only; they never dispatch operators. Approval cannot be
created here. An approved state can only be supplied by a future trusted approval
boundary, which is outside this module and Phase 3.6.
"""

from __future__ import annotations

from datetime import datetime

from app.workflows.execution_state import (
    ApprovalStatus,
    NodeExecutionState,
    NodeExecutionStatus,
    StructuredExecutionError,
    WorkflowExecutionState,
    WorkflowExecutionStatus,
    progress_for_nodes,
    utc_now,
)
from app.workflows.validation_types import ValidationStatus


class InvalidStateTransition(ValueError):
    """Raised when a requested metadata transition violates lifecycle rules."""


def transition_workflow(
    state: WorkflowExecutionState,
    target: WorkflowExecutionStatus,
    *,
    now: datetime | None = None,
    error: StructuredExecutionError | None = None,
) -> WorkflowExecutionState:
    at = now or utc_now()
    allowed = {
        WorkflowExecutionStatus.DRAFT: {WorkflowExecutionStatus.VALIDATED, WorkflowExecutionStatus.CANCELLED},
        WorkflowExecutionStatus.VALIDATED: {WorkflowExecutionStatus.AWAITING_APPROVAL, WorkflowExecutionStatus.CANCELLED},
        WorkflowExecutionStatus.AWAITING_APPROVAL: {WorkflowExecutionStatus.CANCELLED},
        WorkflowExecutionStatus.APPROVED: {WorkflowExecutionStatus.RUNNING, WorkflowExecutionStatus.CANCELLED},
        WorkflowExecutionStatus.RUNNING: {WorkflowExecutionStatus.COMPLETED, WorkflowExecutionStatus.FAILED, WorkflowExecutionStatus.CANCELLED},
        WorkflowExecutionStatus.COMPLETED: set(),
        WorkflowExecutionStatus.FAILED: set(),
        WorkflowExecutionStatus.CANCELLED: set(),
    }
    if target not in allowed[state.status]:
        if target == WorkflowExecutionStatus.APPROVED:
            raise InvalidStateTransition("Approval must be recorded by a future trusted approval boundary.")
        raise InvalidStateTransition(f"Cannot transition workflow from {state.status.value} to {target.value}.")
    if target == WorkflowExecutionStatus.VALIDATED and state.validation.status != ValidationStatus.VALID:
        raise InvalidStateTransition("Only a current valid validation result can mark workflow validated.")
    if target == WorkflowExecutionStatus.AWAITING_APPROVAL and state.validation.status != ValidationStatus.VALID:
        raise InvalidStateTransition("Invalid, incomplete, or pending validation cannot enter approval queue.")
    if target == WorkflowExecutionStatus.RUNNING:
        if state.approval_status != ApprovalStatus.APPROVED:
            raise InvalidStateTransition("Workflow cannot run without externally recorded approval.")
        if any(node.status != NodeExecutionStatus.PENDING for node in state.node_states):
            raise InvalidStateTransition("A workflow with existing node execution state cannot start again.")
    if target == WorkflowExecutionStatus.COMPLETED:
        if any(node.status != NodeExecutionStatus.COMPLETED for node in state.node_states):
            raise InvalidStateTransition("Workflow cannot complete until all nodes are completed.")
    if target == WorkflowExecutionStatus.FAILED and error is None:
        raise InvalidStateTransition("Failed workflow requires a structured error.")
    if target != WorkflowExecutionStatus.FAILED and error is not None:
        raise InvalidStateTransition("Only failed workflow can receive a workflow error.")

    if target == WorkflowExecutionStatus.CANCELLED:
        nodes = [
            node.model_copy(update={"status": NodeExecutionStatus.SKIPPED, "started_at": None, "duration_ms": None, "error": None, "completed_at": at})
            if node.status in {NodeExecutionStatus.PENDING, NodeExecutionStatus.RUNNING} else node
            for node in state.node_states
        ]
        approval_status = ApprovalStatus.INVALIDATED if state.approval_status == ApprovalStatus.APPROVED else state.approval_status
        return _validated_copy(state, {
            "status": target,
            "approval_status": approval_status,
            "approval_reference": None,
            "node_states": nodes,
            "progress": progress_for_nodes(nodes),
            "completed_at": at,
            "duration_ms": max(0, int((at - state.started_at).total_seconds() * 1000)) if state.started_at is not None else None,
        })

    updates: dict[str, object] = {"status": target}
    if target == WorkflowExecutionStatus.VALIDATED:
        updates["approval_status"] = ApprovalStatus.NOT_APPROVED
    elif target == WorkflowExecutionStatus.AWAITING_APPROVAL:
        updates["approval_status"] = ApprovalStatus.REQUIRED
    elif target == WorkflowExecutionStatus.RUNNING:
        updates["started_at"] = at
    elif target in {WorkflowExecutionStatus.COMPLETED, WorkflowExecutionStatus.FAILED, WorkflowExecutionStatus.CANCELLED}:
        updates["completed_at"] = at
        if state.started_at is not None:
            updates["duration_ms"] = max(0, int((at - state.started_at).total_seconds() * 1000))
        updates["error"] = error
    return _validated_copy(state, updates)


def start_node(state: WorkflowExecutionState, node_id: str, *, now: datetime | None = None) -> WorkflowExecutionState:
    if state.status != WorkflowExecutionStatus.RUNNING:
        raise InvalidStateTransition("Nodes can start only while workflow state is running.")
    nodes = list(state.node_states)
    index = _node_index(nodes, node_id)
    node = nodes[index]
    if node.status != NodeExecutionStatus.PENDING:
        raise InvalidStateTransition("Only a pending node can start.")
    if any(item.status != NodeExecutionStatus.COMPLETED for item in nodes[:index]):
        raise InvalidStateTransition("Sequential execution requires all upstream nodes to complete first.")
    if any(item.status == NodeExecutionStatus.RUNNING for item in nodes):
        raise InvalidStateTransition("Only one node may run at a time.")
    nodes[index] = node.model_copy(update={"status": NodeExecutionStatus.RUNNING, "started_at": now or utc_now()})
    return _state_with_nodes(state, nodes)


def complete_node(
    state: WorkflowExecutionState,
    node_id: str,
    *,
    input_metadata: dict | None = None,
    output_metadata: dict | None = None,
    result_reference: str | None = None,
    artifact_references: list[str] | None = None,
    now: datetime | None = None,
) -> WorkflowExecutionState:
    if state.status != WorkflowExecutionStatus.RUNNING:
        raise InvalidStateTransition("Nodes can complete only while workflow state is running.")
    nodes = list(state.node_states)
    index = _node_index(nodes, node_id)
    node = nodes[index]
    if node.status != NodeExecutionStatus.RUNNING or node.started_at is None:
        raise InvalidStateTransition("Only a running node can complete.")
    at = now or utc_now()
    nodes[index] = node.model_copy(update={
        "status": NodeExecutionStatus.COMPLETED,
        "completed_at": at,
        "duration_ms": max(0, int((at - node.started_at).total_seconds() * 1000)),
        "input_metadata": input_metadata if input_metadata is not None else node.input_metadata,
        "output_metadata": output_metadata if output_metadata is not None else node.output_metadata,
        "result_reference": result_reference,
        "artifact_references": artifact_references if artifact_references is not None else [],
    })
    updated = _state_with_nodes(state, nodes)
    if all(item.status == NodeExecutionStatus.COMPLETED for item in nodes):
        updated = transition_workflow(updated, WorkflowExecutionStatus.COMPLETED, now=at)
    return updated


def fail_node(
    state: WorkflowExecutionState,
    node_id: str,
    error: StructuredExecutionError,
    *,
    now: datetime | None = None,
) -> WorkflowExecutionState:
    if state.status != WorkflowExecutionStatus.RUNNING:
        raise InvalidStateTransition("Nodes can fail only while workflow state is running.")
    nodes = list(state.node_states)
    index = _node_index(nodes, node_id)
    node = nodes[index]
    if node.status != NodeExecutionStatus.RUNNING or node.started_at is None:
        raise InvalidStateTransition("Only a running node can fail.")
    at = now or utc_now()
    nodes[index] = node.model_copy(update={
        "status": NodeExecutionStatus.FAILED,
        "completed_at": at,
        "duration_ms": max(0, int((at - node.started_at).total_seconds() * 1000)),
        "error": error,
    })
    for later in range(index + 1, len(nodes)):
        if nodes[later].status != NodeExecutionStatus.PENDING:
            raise InvalidStateTransition("Downstream nodes must remain pending after an upstream failure.")
        nodes[later] = nodes[later].model_copy(update={"status": NodeExecutionStatus.SKIPPED, "completed_at": at})
    duration = max(0, int((at - state.started_at).total_seconds() * 1000)) if state.started_at is not None else 0
    return _validated_copy(state, {
        "status": WorkflowExecutionStatus.FAILED,
        "node_states": nodes,
        "progress": progress_for_nodes(nodes),
        "completed_at": at,
        "duration_ms": duration,
        "error": error,
    })


def _node_index(nodes: list[NodeExecutionState], node_id: str) -> int:
    for index, node in enumerate(nodes):
        if node.node_id == node_id:
            return index
    raise InvalidStateTransition("Node is not part of this execution.")


def _state_with_nodes(state: WorkflowExecutionState, nodes: list[NodeExecutionState]) -> WorkflowExecutionState:
    return _validated_copy(state, {"node_states": nodes, "progress": progress_for_nodes(nodes)})


def _validated_copy(state: WorkflowExecutionState, updates: dict[str, object]) -> WorkflowExecutionState:
    data = state.model_dump(mode="python")
    data.update(updates)
    return WorkflowExecutionState.model_validate(data)
