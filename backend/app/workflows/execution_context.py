"""Per-execution runtime resources and JSON-safe state integration.

Initialization creates one existing ``PreprocessingContext`` and does not bind
or invoke any workflow operator. Each call returns a fresh isolated context.
"""

from __future__ import annotations

import json
from threading import Lock
from copy import deepcopy
from uuid import uuid4

import pandas as pd

from app.schemas.workflow import WorkflowDefinition
from app.services import dataset_service
from app.services.preprocessing_context import PreprocessingContext
from app.workflows.execution_state import (
    ApprovalStatus,
    ExecutionDatasetIdentity,
    NodeExecutionState,
    RuntimeArtifactReference,
    RuntimeResultReference,
    ValidationResultReference,
    WorkflowExecutionState,
    WorkflowExecutionStatus,
    progress_for_nodes,
    validation_fingerprint,
    workflow_fingerprint,
    utc_now,
    NodeExecutionStatus,
)
from app.workflows.validation_rules import dataset_identity_fingerprint, inspect_structure
from app.workflows.validation_types import WorkflowValidationResult


class ExecutionContextInitializationError(ValueError):
    """Raised when a workflow cannot safely initialize isolated runtime state."""


class WorkflowExecutionContext:
    """A workflow-bound state snapshot plus non-serializable runtime context."""

    def __init__(self, state: WorkflowExecutionState, runtime_context: PreprocessingContext):
        self._state = state
        self._runtime_context = runtime_context
        self._execution_lock = Lock()
        self._chart_aliases: dict[str, str] = {}

    @property
    def state(self) -> WorkflowExecutionState:
        """Return a detached serializable state snapshot."""
        return WorkflowExecutionState.model_validate_json(self._state.model_dump_json())

    def approve(self, *, authority_id: str = "local-mvp") -> WorkflowExecutionState:
        """Issue a server-side approval bound to this exact revision."""
        from app.workflows.execution_state import ApprovalReference
        if self._state.status != WorkflowExecutionStatus.AWAITING_APPROVAL:
            raise ExecutionContextInitializationError("Only an awaiting-approval workflow can be approved.")
        approval = ApprovalReference(
            approval_id=f"approval_{uuid4().hex}",
            workflow_id=self._state.workflow_id,
            workflow_revision=self._state.workflow_revision,
            validation_sha256=self._state.validation.result_sha256,
            approved_at=utc_now(),
            authority_id=authority_id,
        )
        data = self._state.model_dump(mode="python")
        data.update({"status": WorkflowExecutionStatus.APPROVED, "approval_status": ApprovalStatus.APPROVED, "approval_reference": approval})
        self._state = WorkflowExecutionState.model_validate(data)
        return self.state

    @property
    def runtime_context(self) -> PreprocessingContext:
        """Return this execution's runtime-only existing context.

        This is an internal integration seam for a future executor. Access does
        not execute an operator.
        """
        return self._runtime_context

    def working_summary(self) -> dict:
        return deepcopy(self._runtime_context.get_summary())

    def operation_history(self) -> list[dict]:
        return self._runtime_context.get_history()

    def _claim_running_state(self) -> WorkflowExecutionState:
        """Atomically claim a trusted approved state for one local execution."""
        from app.workflows.state_transitions import InvalidStateTransition, transition_workflow

        with self._execution_lock:
            if self._state.status != WorkflowExecutionStatus.APPROVED:
                raise InvalidStateTransition("Execution context is not in an approved state.")
            self._state = transition_workflow(self._state, WorkflowExecutionStatus.RUNNING)
            return self.state

    def _commit_executor_state(self, state: WorkflowExecutionState) -> None:
        """Commit executor-produced state while preserving immutable bindings."""
        current = self._state
        if (
            state.execution_id != current.execution_id
            or state.workflow_sha256 != current.workflow_sha256
            or state.validation != current.validation
            or state.dataset != current.dataset
        ):
            raise ExecutionContextInitializationError("Execution state binding changed during execution.")
        self._state = state

    def bind_chart_alias(self, *, logical_id: str, artifact_id: str, producer_node_id: str) -> None:
        """Bind a canonical workflow chart ID to the tool-generated runtime ID."""
        node = self._workflow_node(producer_node_id)
        declared = node.chart_reference
        if declared is None or declared.producer_node_id != producer_node_id or declared.chart_id != logical_id:
            raise ExecutionContextInitializationError("Chart alias does not match the workflow producer contract.")
        self._runtime_context.get_chart_artifact(artifact_id)
        existing = self._chart_aliases.get(logical_id)
        if existing is not None and existing != artifact_id:
            raise ExecutionContextInitializationError("Chart alias is already bound to another artifact.")
        self._chart_aliases[logical_id] = artifact_id

    def resolve_chart_id(self, chart_id: str) -> str:
        """Resolve a workflow-visible chart ID to its runtime registry ID."""
        actual = self._chart_aliases.get(chart_id, chart_id)
        self._runtime_context.get_chart_artifact(actual)
        return actual

    def register_named_result(
        self,
        *,
        name: str,
        producer_node_id: str,
        summary: dict | None = None,
    ) -> RuntimeResultReference:
        node = self._workflow_node(producer_node_id)
        self._require_active_producer(producer_node_id)
        if node.result_name != name or node.result_reference is None or node.result_reference.name != name:
            raise ExecutionContextInitializationError("Named result does not match the workflow producer contract.")
        try:
            result = self._runtime_context.get_analysis_result(name)
        except KeyError as exc:
            raise ExecutionContextInitializationError("Named result is not present in this execution context.") from exc
        result_kind = "dataframe" if isinstance(result, pd.DataFrame) else "structured"
        ref = RuntimeResultReference(
            execution_id=self._state.execution_id,
            name=name,
            producer_node_id=producer_node_id,
            result_kind=result_kind,
            summary=_bounded_summary(summary or {}),
        )
        current = [item for item in self._state.result_references if item.name != name]
        self._replace_state({"result_references": [*current, ref]})
        return ref

    def register_chart_artifact(
        self,
        *,
        artifact_id: str,
        producer_node_id: str,
        logical_chart_id: str | None = None,
        media_type: str | None = None,
        metadata: dict | None = None,
    ) -> RuntimeArtifactReference:
        node = self._workflow_node(producer_node_id)
        self._require_active_producer(producer_node_id)
        declared = node.chart_reference
        logical_id = logical_chart_id if logical_chart_id is not None else artifact_id
        if declared is None or declared.producer_node_id != producer_node_id or (declared.chart_id is not None and declared.chart_id != logical_id):
            raise ExecutionContextInitializationError("Chart artifact does not match the workflow producer contract.")
        try:
            self._runtime_context.get_chart_artifact(artifact_id)
        except KeyError as exc:
            raise ExecutionContextInitializationError("Chart artifact is not present in this execution context.") from exc
        ref = RuntimeArtifactReference(
            execution_id=self._state.execution_id,
            artifact_id=artifact_id,
            producer_node_id=producer_node_id,
            artifact_kind="chart",
            media_type=media_type,
            metadata=_bounded_summary({
                **(metadata or {}),
                **({"workflow_chart_id": logical_id} if logical_id else {}),
            }),
        )
        current = [item for item in self._state.artifact_references if item.artifact_id != artifact_id]
        self._replace_state({"artifact_references": [*current, ref]})
        return ref

    def _register_processed_dataset(self, *, producer_node_id: str, filename: str, format: str) -> None:
        node = self._workflow_node(producer_node_id)
        self._require_active_producer(producer_node_id)
        if node.operator_id != "save_processed_dataset":
            raise ExecutionContextInitializationError("Processed dataset must be produced by a save node.")
        from app.workflows.execution_state import ProcessedDatasetReference

        ref = ProcessedDatasetReference(
            execution_id=self._state.execution_id,
            producer_node_id=producer_node_id,
            filename=filename,
            format=format,
        )
        self._replace_state({"processed_datasets": [*self._state.processed_datasets, ref]})

    def register_export_artifact(
        self,
        *,
        producer_node_id: str,
        filename: str,
        output_format: str,
        file_size_bytes: int,
        chart_id: str,
    ) -> RuntimeArtifactReference:
        node = self._workflow_node(producer_node_id)
        self._require_active_producer(producer_node_id)
        if node.operator_id != "export_chart" or self.resolve_chart_id(chart_id) not in {
            item.artifact_id for item in self._state.artifact_references
        }:
            raise ExecutionContextInitializationError("Export must reference a chart owned by this execution.")
        media_type = "image/png" if output_format == "png" else "application/json"
        ref = RuntimeArtifactReference(
            execution_id=self._state.execution_id,
            artifact_id=f"export:{filename}",
            producer_node_id=producer_node_id,
            artifact_kind="export",
            media_type=media_type,
            metadata=_bounded_summary({
                "filename": filename,
                "format": output_format,
                "file_size_bytes": file_size_bytes,
                "source_chart_id": self.resolve_chart_id(chart_id),
            }),
        )
        current = [item for item in self._state.artifact_references if item.artifact_id != ref.artifact_id]
        self._replace_state({"artifact_references": [*current, ref]})
        return ref

    def _replace_state(self, updates: dict) -> None:
        data = self._state.model_dump(mode="python")
        data.update(updates)
        self._state = WorkflowExecutionState.model_validate(data)

    def _require_active_producer(self, node_id: str) -> None:
        node_state = next((item for item in self._state.node_states if item.node_id == node_id), None)
        if self._state.status != WorkflowExecutionStatus.RUNNING or node_state is None or node_state.status != NodeExecutionStatus.RUNNING:
            raise ExecutionContextInitializationError("Runtime references can be registered only while their producer node is running.")

    def _workflow_node(self, node_id: str):
        workflow = WorkflowDefinition.model_validate_json(self._state.workflow_snapshot_json)
        for node in workflow.nodes:
            if node.id == node_id:
                return node
        raise ExecutionContextInitializationError("Producer node is not part of this workflow revision.")


def initialize_execution_context(
    workflow: WorkflowDefinition,
    validation: WorkflowValidationResult,
    *,
    execution_id: str | None = None,
) -> WorkflowExecutionContext:
    """Initialize isolated context only for the exact, statically valid revision."""
    if not validation.is_valid or validation.status.value != "valid":
        raise ExecutionContextInitializationError("A current valid workflow validation result is required.")
    if validation.workflow_id != workflow.workflow_id or validation.revision != workflow.revision:
        raise ExecutionContextInitializationError("Validation result does not match workflow identity and revision.")
    inspection = inspect_structure(workflow)
    if inspection.issues or not inspection.execution_order:
        raise ExecutionContextInitializationError("Workflow topology is not eligible for context initialization.")
    source = [node for node in workflow.nodes if node.operator_id == "load_dataset"]
    if len(source) != 1 or source[0].parameters.get("filename", workflow.dataset.filename) != workflow.dataset.filename:
        raise ExecutionContextInitializationError("Workflow dataset source does not match its dataset identity.")

    try:
        before = dataset_service.get_dataset_metadata(workflow.dataset.filename)
        current_dataset_fingerprint = dataset_identity_fingerprint(before, workflow.dataset.filename)
        if validation.dataset_fingerprint is None or current_dataset_fingerprint != validation.dataset_fingerprint:
            raise ExecutionContextInitializationError("Validation result is stale for the current dataset identity.")
        identity = ExecutionDatasetIdentity(
            filename=workflow.dataset.filename,
            format=before["format"],
            file_size_bytes=before["file_size_bytes"],
            modified_at=before["modified_at"],
        )
        runtime_context = PreprocessingContext(workflow.dataset.filename)
        after = dataset_service.get_dataset_metadata(workflow.dataset.filename)
    except (OSError, ValueError, KeyError) as exc:
        raise ExecutionContextInitializationError("Dataset could not be safely initialized for this execution.") from exc
    if (before["format"], before["file_size_bytes"], before["modified_at"]) != (after["format"], after["file_size_bytes"], after["modified_at"]):
        raise ExecutionContextInitializationError("Dataset identity changed during context initialization.")
    if runtime_context.filename != workflow.dataset.filename:
        raise ExecutionContextInitializationError("Runtime context dataset identity mismatch.")

    order = list(inspection.execution_order)
    node_by_id = {node.id: node for node in workflow.nodes}
    node_states = [
        NodeExecutionState(node_id=node_id, operator_id=node_by_id[node_id].operator_id, execution_order=index)
        for index, node_id in enumerate(order)
    ]
    eid = execution_id or f"exec_{uuid4().hex}"
    state = WorkflowExecutionState(
        execution_id=eid,
        workflow_id=workflow.workflow_id,
        workflow_revision=workflow.revision,
        workflow_snapshot_json=workflow.model_dump_json(),
        workflow_sha256=workflow_fingerprint(workflow),
        dataset=identity,
        validation=ValidationResultReference(
            workflow_id=workflow.workflow_id,
            workflow_revision=workflow.revision,
            status=validation.status,
            result_sha256=validation_fingerprint(validation),
            dataset_fingerprint=validation.dataset_fingerprint,
        ),
        status=WorkflowExecutionStatus.AWAITING_APPROVAL,
        approval_status=ApprovalStatus.REQUIRED,
        execution_order=order,
        node_states=node_states,
        progress=progress_for_nodes(node_states),
        created_at=utc_now(),
    )
    return WorkflowExecutionContext(state, runtime_context)


def _bounded_summary(value: dict) -> dict:
    """Copy small JSON metadata only; reject payload-like/oversized summaries."""
    try:
        copied = json.loads(json.dumps(value, allow_nan=False, default=_reject_non_json))
    except (TypeError, ValueError, RecursionError) as exc:
        raise ExecutionContextInitializationError("Summary metadata must be strict JSON.") from exc
    if not isinstance(copied, dict) or len(copied) > 32 or len(json.dumps(copied).encode("utf-8")) > 8192:
        raise ExecutionContextInitializationError("Summary metadata exceeds the bounded context limit.")
    return copied


def _reject_non_json(value):
    raise TypeError(f"Unsupported metadata type: {type(value).__name__}")
