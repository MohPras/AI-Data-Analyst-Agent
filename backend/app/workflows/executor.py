"""Fail-closed sequential executor for validated canonical workflows.

The module has no public API or approval issuer. Callers must inject a trusted
authorization verifier; the default behavior is to reject execution.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Protocol

import pandas as pd

from app.schemas.workflow import WorkflowDefinition, WorkflowNode
from app.services import dataset_service
from app.workflows.execution_context import (
    ExecutionContextInitializationError,
    WorkflowExecutionContext,
)
from app.workflows.execution_state import (
    ApprovalReference,
    ApprovalStatus,
    NodeExecutionStatus,
    StructuredExecutionError,
    WorkflowExecutionState,
    WorkflowExecutionStatus,
    validation_fingerprint,
    workflow_fingerprint,
)
from app.workflows.registry import get_operator, resolve_tool_binding
from app.workflows.state_transitions import (
    InvalidStateTransition,
    complete_node,
    fail_node,
    start_node,
)
from app.workflows.validation_rules import dataset_identity_fingerprint, inspect_structure
from app.workflows.validation_types import ValidationStatus, WorkflowValidationResult


class ExecutionAuthorizationError(PermissionError):
    """Raised before any operator is invoked when authorization is absent/stale."""


class ExecutionAuthorizationVerifier(Protocol):
    """Trusted approval-boundary interface; Phase 3.7 provides no issuer."""

    def verify(
        self,
        state: WorkflowExecutionState,
        validation: WorkflowValidationResult,
    ) -> bool: ...


class DenyAllAuthorizationVerifier:
    """Safe default until backend-enforced approval is implemented."""

    def verify(
        self,
        state: WorkflowExecutionState,
        validation: WorkflowValidationResult,
    ) -> bool:
        del state, validation
        return False


class OperatorExecutionAdapter:
    """Centralized registry-backed dispatch for one canonical workflow node."""

    def execute(
        self,
        node: WorkflowNode,
        workflow: WorkflowDefinition,
        execution_context: WorkflowExecutionContext,
    ) -> dict:
        definition = get_operator(node.operator_id)
        parameters = deepcopy(node.parameters)
        if node.operator_id == "load_dataset":
            # Context initialization already did the single bounded dataset load.
            if parameters.get("filename") != workflow.dataset.filename:
                raise ExecutionContextInitializationError("Dataset source does not match the execution context.")
            return {
                "status": "success",
                "operation": "load_dataset",
                "metadata": execution_context.working_summary(),
            }

        if node.operator_id in {"update_chart_configuration", "export_chart"}:
            chart_id = parameters.get("chart_id")
            if not isinstance(chart_id, str):
                raise ValueError("Chart reference is required.")
            parameters["chart_id"] = execution_context.resolve_chart_id(chart_id)

        binding = resolve_tool_binding(node.operator_id, execution_context.runtime_context)
        if not hasattr(binding, "invoke"):
            raise ValueError("Registered operator binding is not invokable.")
        response = binding.invoke(parameters)
        if not isinstance(response, dict) or response.get("status") != "success":
            raise ValueError("Registered operator did not return a successful structured response.")

        if definition.produces_named_result:
            if not node.result_name or node.result_reference is None:
                raise ValueError("Named result producer is missing its canonical result reference.")
            try:
                result = execution_context.runtime_context.get_analysis_result(node.operator_id)
            except KeyError as exc:
                raise ValueError("Analysis tool did not register its runtime result.") from exc
            execution_context.runtime_context.save_analysis_result(node.result_name, result)
        return response


class SequentialWorkflowExecutor:
    """Execute existing registered operators in graph-derived sequential order."""

    def __init__(self, authorization_verifier: ExecutionAuthorizationVerifier | None = None):
        self._authorization_verifier = authorization_verifier or DenyAllAuthorizationVerifier()
        self._operator_adapter = OperatorExecutionAdapter()

    def execute(
        self,
        execution_context: WorkflowExecutionContext,
        validation: WorkflowValidationResult,
    ) -> WorkflowExecutionContext:
        state = execution_context.state
        workflow = _workflow_from_state(state)
        self._verify_preconditions(state, workflow, validation)
        try:
            claimed = execution_context._claim_running_state()
        except InvalidStateTransition as exc:
            raise ExecutionAuthorizationError("Execution context is not approved or has already been claimed.") from exc

        for node_id in claimed.execution_order:
            node = _node_by_id(workflow, node_id)
            running = start_node(execution_context.state, node_id)
            execution_context._commit_executor_state(running)
            before = execution_context.working_summary()
            history_size = len(execution_context.operation_history())
            try:
                response = self._operator_adapter.execute(node, workflow, execution_context)
                after = execution_context.working_summary()
                if len(execution_context.operation_history()) == history_size:
                    execution_context.runtime_context.record_operation(
                        node.operator_id,
                        before,
                        after,
                        metadata={"node_id": node.id},
                    )
                result_reference, artifact_references = self._register_outputs(
                    node, response, execution_context
                )
                output_metadata = _bounded_response_summary(response, after)
                completed = complete_node(
                    execution_context.state,
                    node_id,
                    input_metadata=before,
                    output_metadata=output_metadata,
                    result_reference=result_reference,
                    artifact_references=artifact_references,
                )
                execution_context._commit_executor_state(completed)
            except Exception as exc:  # service errors are intentionally sanitized
                safe_error = StructuredExecutionError(
                    code="EXECUTION.OPERATOR_FAILED",
                    message=(
                        f"Operator execution failed ({type(exc).__name__}); "
                        "detailed runtime information is not included in the state."
                    ),
                    node_id=node.id,
                    operator_id=node.operator_id,
                )
                failed = fail_node(execution_context.state, node_id, safe_error)
                execution_context._commit_executor_state(failed)
                return execution_context

        return execution_context

    def _verify_preconditions(
        self,
        state: WorkflowExecutionState,
        workflow: WorkflowDefinition,
        validation: WorkflowValidationResult,
    ) -> None:
        if state.status != WorkflowExecutionStatus.APPROVED or state.approval_status != ApprovalStatus.APPROVED:
            raise ExecutionAuthorizationError("Workflow execution requires a trusted approved state.")
        approval = state.approval_reference
        if not isinstance(approval, ApprovalReference):
            raise ExecutionAuthorizationError("A matching approval reference is required.")
        if not validation.is_valid or validation.status != ValidationStatus.VALID:
            raise ExecutionAuthorizationError("A valid workflow validation result is required.")
        if validation.workflow_id != state.workflow_id or validation.revision != state.workflow_revision:
            raise ExecutionAuthorizationError("Workflow validation is stale.")
        if validation_fingerprint(validation) != state.validation.result_sha256:
            raise ExecutionAuthorizationError("Workflow validation fingerprint does not match execution state.")
        if workflow_fingerprint(workflow) != state.workflow_sha256:
            raise ExecutionAuthorizationError("Workflow definition is stale.")
        if workflow.workflow_id != state.workflow_id or workflow.revision != state.workflow_revision:
            raise ExecutionAuthorizationError("Workflow revision does not match approved state.")
        if (
            approval.workflow_id != state.workflow_id
            or approval.workflow_revision != state.workflow_revision
            or approval.validation_sha256 != state.validation.result_sha256
        ):
            raise ExecutionAuthorizationError("Approval reference is stale.")
        try:
            metadata = dataset_service.get_dataset_metadata(state.dataset.filename)
        except (OSError, ValueError, KeyError) as exc:
            raise ExecutionAuthorizationError("Approved dataset is no longer available.") from exc
        if dataset_identity_fingerprint(metadata, state.dataset.filename) != state.validation.dataset_fingerprint:
            raise ExecutionAuthorizationError("Dataset changed after validation or approval.")
        structure = inspect_structure(workflow)
        if structure.issues or list(structure.execution_order) != state.execution_order:
            raise ExecutionAuthorizationError("Workflow topology is no longer eligible for sequential execution.")
        try:
            authorized = self._authorization_verifier.verify(state, validation)
        except Exception as exc:
            raise ExecutionAuthorizationError("Trusted authorization verification failed.") from exc
        if not authorized:
            raise ExecutionAuthorizationError("Execution authorization was not granted.")

    def _register_outputs(
        self,
        node: WorkflowNode,
        response: dict,
        execution_context: WorkflowExecutionContext,
    ) -> tuple[str | None, list[str]]:
        result_reference: str | None = None
        artifact_references: list[str] = []
        definition = get_operator(node.operator_id)

        if definition.produces_named_result:
            assert node.result_name is not None
            result = execution_context.runtime_context.get_analysis_result(node.result_name)
            if isinstance(result, pd.DataFrame):
                summary = {"rows": int(result.shape[0]), "columns": [str(c) for c in result.columns[:32]]}
            else:
                summary = {"result_type": type(result).__name__}
            ref = execution_context.register_named_result(
                name=node.result_name,
                producer_node_id=node.id,
                summary=summary,
            )
            result_reference = ref.name

        if definition.produces_chart_artifact:
            artifact_id = response.get("chart_id")
            if not isinstance(artifact_id, str):
                raise ValueError("Chart tool did not return an artifact reference.")
            logical_id = node.chart_reference.chart_id if node.chart_reference else None
            if logical_id is not None and logical_id != artifact_id:
                execution_context.bind_chart_alias(
                    logical_id=logical_id,
                    artifact_id=artifact_id,
                    producer_node_id=node.id,
                )
            ref = execution_context.register_chart_artifact(
                artifact_id=artifact_id,
                logical_chart_id=logical_id,
                producer_node_id=node.id,
                media_type="application/vnd.plotly.v1+json",
                metadata={"chart_type": response.get("chart_type", "unknown")},
            )
            artifact_references.append(ref.artifact_id)

        if node.operator_id == "save_processed_dataset":
            metadata = response.get("metadata")
            if not isinstance(metadata, dict):
                raise ValueError("Save tool did not return file metadata.")
            filename = metadata.get("filename")
            output_format = metadata.get("format")
            if not isinstance(filename, str) or output_format not in {"csv", "xlsx"}:
                raise ValueError("Save tool returned invalid output identity.")
            execution_context._register_processed_dataset(
                producer_node_id=node.id,
                filename=filename,
                format=output_format,
            )

        if node.operator_id == "export_chart":
            metadata = response.get("metadata")
            if not isinstance(metadata, dict):
                raise ValueError("Export tool did not return file metadata.")
            filename = metadata.get("filename")
            output_format = metadata.get("format")
            chart_id = node.parameters.get("chart_id")
            if not isinstance(filename, str) or output_format not in {"json", "png"} or not isinstance(chart_id, str):
                raise ValueError("Export tool returned invalid artifact identity.")
            ref = execution_context.register_export_artifact(
                producer_node_id=node.id,
                filename=filename,
                output_format=output_format,
                file_size_bytes=int(metadata.get("file_size_bytes", 0)),
                chart_id=chart_id,
            )
            artifact_references.append(ref.artifact_id)

        if node.operator_id == "update_chart_configuration":
            chart_id = node.parameters.get("chart_id")
            if isinstance(chart_id, str):
                artifact_references.append(execution_context.resolve_chart_id(chart_id))
        return result_reference, artifact_references


def execute_workflow(
    execution_context: WorkflowExecutionContext,
    validation: WorkflowValidationResult,
    *,
    authorization_verifier: ExecutionAuthorizationVerifier | None = None,
) -> WorkflowExecutionContext:
    """Run one approved workflow; default authorization always denies."""
    return SequentialWorkflowExecutor(authorization_verifier).execute(execution_context, validation)


def _workflow_from_state(state: WorkflowExecutionState) -> WorkflowDefinition:
    workflow = WorkflowDefinition.model_validate_json(state.workflow_snapshot_json)
    if workflow_fingerprint(workflow) != state.workflow_sha256:
        raise ExecutionAuthorizationError("Workflow snapshot fingerprint is invalid.")
    return workflow


def _node_by_id(workflow: WorkflowDefinition, node_id: str) -> WorkflowNode:
    for node in workflow.nodes:
        if node.id == node_id:
            return node
    raise ExecutionAuthorizationError("Execution order references an unknown workflow node.")


def _bounded_response_summary(response: dict, working_summary: dict) -> dict:
    """Keep state metadata bounded and avoid serializing tool result payloads."""
    result: dict = {
        "operation": str(response.get("operation", "unknown"))[:128],
        "working_rows": working_summary.get("total_rows"),
        "working_columns": working_summary.get("total_columns"),
    }
    metadata = response.get("metadata")
    if isinstance(metadata, dict):
        for key in ("filename", "format", "file_size_bytes", "rows", "columns", "chart_type", "trace_count", "row_count"):
            value = metadata.get(key)
            if isinstance(value, (str, int, float, bool)) or value is None:
                result[key] = value
    for key in ("chart_id", "chart_type", "result_type"):
        value = response.get(key)
        if isinstance(value, (str, int, float, bool)) or value is None:
            result[key] = value
    return result
