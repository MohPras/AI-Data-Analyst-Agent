"""Serializable workflow execution and node state contracts.

This module records lifecycle metadata only. Runtime DataFrames, tool objects,
and binary artifacts belong to :mod:`execution_context` and never enter state.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.workflow import WorkflowDefinition, JsonValue
from app.workflows.validation_types import ValidationStatus


class WorkflowExecutionStatus(str, Enum):
    DRAFT = "draft"
    VALIDATED = "validated"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ApprovalStatus(str, Enum):
    NOT_APPROVED = "not_approved"
    REQUIRED = "required"
    APPROVED = "approved"
    REJECTED = "rejected"
    INVALIDATED = "invalidated"


class NodeExecutionStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class ExecutionDatasetIdentity(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    filename: str = Field(min_length=1, max_length=255)
    format: Literal["csv", "xlsx"]
    file_size_bytes: int = Field(ge=0)
    modified_at: datetime

    @model_validator(mode="after")
    def timestamp_is_aware(self) -> ExecutionDatasetIdentity:
        if (
            self.filename in {".", ".."}
            or "/" in self.filename
            or "\\" in self.filename
            or ":" in self.filename
            or any(ord(char) < 32 for char in self.filename)
        ):
            raise ValueError("Dataset identity filename must be a safe basename.")
        if not self.filename.lower().endswith(f".{self.format}"):
            raise ValueError("Dataset identity extension does not match format.")
        if self.modified_at.tzinfo is None:
            raise ValueError("Dataset modified_at must be timezone-aware.")
        return self


class ValidationResultReference(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    workflow_id: str = Field(min_length=1, max_length=128)
    workflow_revision: int = Field(ge=1)
    status: ValidationStatus
    result_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    dataset_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")


class ApprovalReference(BaseModel):
    """Opaque reference emitted by a future trusted approval boundary."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    approval_id: str = Field(min_length=1, max_length=128)
    workflow_id: str = Field(min_length=1, max_length=128)
    workflow_revision: int = Field(ge=1)
    validation_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    approved_at: datetime
    authority_id: str = Field(min_length=1, max_length=128)

    @model_validator(mode="after")
    def approval_timestamp_is_aware(self) -> ApprovalReference:
        if self.approved_at.tzinfo is None:
            raise ValueError("Approval timestamp must be timezone-aware.")
        return self


class StructuredExecutionError(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    code: str = Field(min_length=1, max_length=128, pattern=r"^[A-Z][A-Z0-9_.-]*$")
    message: str = Field(min_length=1, max_length=1000)
    node_id: str | None = Field(default=None, min_length=1, max_length=128)
    operator_id: str | None = Field(default=None, min_length=1, max_length=128)
    retryable: bool = False

    @model_validator(mode="after")
    def message_has_no_sensitive_path_or_secret(self) -> StructuredExecutionError:
        lowered = self.message.lower()
        if re.search(r"(?:/users/|/home/|/private/|[a-z]:\\|AIza[0-9A-Za-z_-]{20,}|sk-[A-Za-z0-9_-]{16,})", self.message, re.IGNORECASE):
            raise ValueError("Execution error message must not expose filesystem paths or secrets.")
        if "traceback" in lowered or "stack trace" in lowered:
            raise ValueError("Execution error message must not contain internal traceback details.")
        return self


class NodeExecutionState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    node_id: str = Field(min_length=1, max_length=128)
    operator_id: str = Field(min_length=1, max_length=128)
    execution_order: int = Field(ge=0)
    status: NodeExecutionStatus = NodeExecutionStatus.PENDING
    started_at: datetime | None = None
    completed_at: datetime | None = None
    duration_ms: int | None = Field(default=None, ge=0)
    input_metadata: dict[str, JsonValue] = Field(default_factory=dict)
    output_metadata: dict[str, JsonValue] = Field(default_factory=dict)
    result_reference: str | None = Field(default=None, min_length=1, max_length=256)
    artifact_references: list[str] = Field(default_factory=list, max_length=100)
    error: StructuredExecutionError | None = None

    @model_validator(mode="after")
    def state_fields_are_consistent(self) -> NodeExecutionState:
        if self.status == NodeExecutionStatus.PENDING and any(value is not None for value in (self.started_at, self.completed_at, self.duration_ms, self.error)):
            raise ValueError("Pending node cannot have execution timestamps, duration, or error.")
        if any(value is not None and value.tzinfo is None for value in (self.started_at, self.completed_at)):
            raise ValueError("Node timestamps must be timezone-aware.")
        if self.completed_at is not None and self.started_at is not None and self.completed_at < self.started_at:
            raise ValueError("Node completion cannot precede its start.")
        if self.status == NodeExecutionStatus.RUNNING:
            if self.started_at is None or self.completed_at is not None or self.error is not None:
                raise ValueError("Running node requires only a start timestamp.")
        if self.status == NodeExecutionStatus.COMPLETED:
            if self.started_at is None or self.completed_at is None or self.error is not None:
                raise ValueError("Completed node requires start and completion timestamps without error.")
        if self.status == NodeExecutionStatus.FAILED:
            if self.started_at is None or self.completed_at is None or self.error is None:
                raise ValueError("Failed node requires timestamps and a structured error.")
        if self.status == NodeExecutionStatus.SKIPPED and (self.started_at is not None or self.error is not None or self.completed_at is None):
            raise ValueError("Skipped node requires a completion timestamp and cannot have a start timestamp or execution error.")
        _validate_bounded_json_summary(self.input_metadata)
        _validate_bounded_json_summary(self.output_metadata)
        return self


class ExecutionProgress(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    total_nodes: int = Field(ge=0)
    pending_nodes: int = Field(ge=0)
    running_nodes: int = Field(ge=0)
    completed_nodes: int = Field(ge=0)
    failed_nodes: int = Field(ge=0)
    skipped_nodes: int = Field(ge=0)
    percent: float = Field(ge=0, le=100)

    @model_validator(mode="after")
    def counts_and_percent_are_consistent(self) -> ExecutionProgress:
        count = self.pending_nodes + self.running_nodes + self.completed_nodes + self.failed_nodes + self.skipped_nodes
        if count != self.total_nodes:
            raise ValueError("Progress node counts must equal total_nodes.")
        terminal = self.completed_nodes + self.failed_nodes + self.skipped_nodes
        expected = 100.0 if self.total_nodes == 0 else terminal * 100.0 / self.total_nodes
        if abs(self.percent - expected) > 1e-8:
            raise ValueError("Progress percent does not match terminal node counts.")
        return self


class RuntimeResultReference(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    execution_id: str = Field(min_length=1, max_length=128)
    name: str = Field(min_length=1, max_length=128)
    producer_node_id: str = Field(min_length=1, max_length=128)
    result_kind: Literal["dataframe", "structured"]
    summary: dict[str, JsonValue] = Field(default_factory=dict)

    @model_validator(mode="after")
    def summary_is_bounded(self) -> RuntimeResultReference:
        _validate_bounded_json_summary(self.summary)
        return self


class RuntimeArtifactReference(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    execution_id: str = Field(min_length=1, max_length=128)
    artifact_id: str = Field(min_length=1, max_length=256)
    producer_node_id: str = Field(min_length=1, max_length=128)
    artifact_kind: Literal["chart", "export"] = "chart"
    media_type: str | None = Field(default=None, max_length=128)
    metadata: dict[str, JsonValue] = Field(default_factory=dict)

    @model_validator(mode="after")
    def metadata_is_bounded(self) -> RuntimeArtifactReference:
        _validate_bounded_json_summary(self.metadata)
        return self


class ProcessedDatasetReference(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    execution_id: str = Field(min_length=1, max_length=128)
    producer_node_id: str = Field(min_length=1, max_length=128)
    filename: str = Field(min_length=1, max_length=255)
    format: Literal["csv", "xlsx"]

    @model_validator(mode="after")
    def filename_matches_format(self) -> ProcessedDatasetReference:
        if (self.format == "csv" and not self.filename.lower().endswith(".csv")) or (self.format == "xlsx" and not self.filename.lower().endswith(".xlsx")):
            raise ValueError("Processed dataset filename extension does not match format.")
        if self.filename in {".", ".."} or "/" in self.filename or "\\" in self.filename or ":" in self.filename or any(ord(char) < 32 for char in self.filename):
            raise ValueError("Processed dataset filename must be a safe basename.")
        return self


class WorkflowExecutionState(BaseModel):
    """JSON-safe snapshot and lifecycle record for one workflow execution."""

    model_config = ConfigDict(extra="forbid")

    execution_id: str = Field(min_length=1, max_length=128)
    workflow_id: str = Field(min_length=1, max_length=128)
    workflow_revision: int = Field(ge=1)
    workflow_snapshot_json: str = Field(min_length=2)
    workflow_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    dataset: ExecutionDatasetIdentity
    validation: ValidationResultReference
    status: WorkflowExecutionStatus = WorkflowExecutionStatus.DRAFT
    approval_status: ApprovalStatus = ApprovalStatus.NOT_APPROVED
    approval_reference: ApprovalReference | None = None
    execution_order: list[str] = Field(min_length=1)
    node_states: list[NodeExecutionState] = Field(min_length=1)
    progress: ExecutionProgress
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None
    duration_ms: int | None = Field(default=None, ge=0)
    error: StructuredExecutionError | None = None
    result_references: list[RuntimeResultReference] = Field(default_factory=list, max_length=1000)
    artifact_references: list[RuntimeArtifactReference] = Field(default_factory=list, max_length=1000)
    processed_datasets: list[ProcessedDatasetReference] = Field(default_factory=list, max_length=100)

    @model_validator(mode="after")
    def identities_lifecycle_and_references_are_consistent(self) -> WorkflowExecutionState:
        if self.created_at.tzinfo is None or (self.started_at and self.started_at.tzinfo is None) or (self.completed_at and self.completed_at.tzinfo is None):
            raise ValueError("Execution timestamps must be timezone-aware.")
        try:
            snapshot_data = json.loads(self.workflow_snapshot_json)
            workflow = WorkflowDefinition.model_validate(snapshot_data)
        except Exception as exc:
            raise ValueError("Workflow snapshot is not a canonical WorkflowDefinition.") from exc
        if workflow.workflow_id != self.workflow_id or workflow.revision != self.workflow_revision:
            raise ValueError("Workflow snapshot identity does not match execution identity.")
        if workflow.dataset.filename != self.dataset.filename:
            raise ValueError("Workflow snapshot dataset does not match execution dataset identity.")
        from app.workflows.validation_rules import inspect_structure
        structure = inspect_structure(workflow)
        if structure.issues or list(structure.execution_order) != self.execution_order:
            raise ValueError("Execution order must match the validated workflow graph topology.")
        dataset_payload = {
            "filename": self.dataset.filename,
            "format": self.dataset.format,
            "file_size_bytes": self.dataset.file_size_bytes,
            "modified_at": self.dataset.modified_at.isoformat(),
        }
        dataset_hash = hashlib.sha256(json.dumps(dataset_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
        if dataset_hash != self.validation.dataset_fingerprint:
            raise ValueError("Validation result is stale for this dataset identity.")
        actual_hash = hashlib.sha256(workflow.model_dump_json().encode("utf-8")).hexdigest()
        if actual_hash != self.workflow_sha256:
            raise ValueError("Workflow snapshot fingerprint does not match.")
        if self.validation.workflow_id != self.workflow_id or self.validation.workflow_revision != self.workflow_revision:
            raise ValueError("Validation reference is stale for this workflow revision.")
        if len(self.execution_order) != len(set(self.execution_order)):
            raise ValueError("Execution order contains duplicate node IDs.")
        states = {node.node_id: node for node in self.node_states}
        if len(states) != len(self.node_states) or set(states) != set(self.execution_order):
            raise ValueError("Node states must exactly match execution order IDs.")
        for index, node_id in enumerate(self.execution_order):
            if states[node_id].execution_order != index:
                raise ValueError("Node execution order indexes are inconsistent.")
            workflow_node = next((item for item in workflow.nodes if item.id == node_id), None)
            if workflow_node is None or states[node_id].operator_id != workflow_node.operator_id:
                raise ValueError("Node state identity does not match workflow snapshot.")
        if self.progress.total_nodes != len(self.node_states):
            raise ValueError("Progress total does not match node state count.")
        progress = progress_for_nodes(self.node_states)
        if self.progress != progress:
            raise ValueError("Progress summary does not match node states.")
        if self.status in {WorkflowExecutionStatus.VALIDATED, WorkflowExecutionStatus.AWAITING_APPROVAL,
                           WorkflowExecutionStatus.APPROVED, WorkflowExecutionStatus.RUNNING,
                           WorkflowExecutionStatus.COMPLETED} and self.validation.status != ValidationStatus.VALID:
            raise ValueError("This lifecycle state requires a matching valid validation result.")
        if self.status == WorkflowExecutionStatus.AWAITING_APPROVAL and self.approval_status != ApprovalStatus.REQUIRED:
            raise ValueError("Awaiting approval requires approval_status=required.")
        if self.status == WorkflowExecutionStatus.VALIDATED and self.approval_status != ApprovalStatus.NOT_APPROVED:
            raise ValueError("Validated workflow must remain not approved until approval is requested.")
        approval_lifecycle = {WorkflowExecutionStatus.APPROVED, WorkflowExecutionStatus.RUNNING,
                              WorkflowExecutionStatus.COMPLETED, WorkflowExecutionStatus.FAILED}
        if self.status in approval_lifecycle and self.approval_status != ApprovalStatus.APPROVED:
            raise ValueError("Approved and execution states require an externally recorded approval.")
        if self.status in approval_lifecycle:
            if self.approval_reference is None:
                raise ValueError("Approved and execution states require an external approval reference.")
            if (self.approval_reference.workflow_id != self.workflow_id
                    or self.approval_reference.workflow_revision != self.workflow_revision
                    or self.approval_reference.validation_sha256 != self.validation.result_sha256):
                raise ValueError("Approval reference is stale for this workflow revision or validation result.")
        elif self.approval_reference is not None:
            raise ValueError("Approval reference is only valid after external approval.")
        if self.status == WorkflowExecutionStatus.DRAFT and self.approval_status != ApprovalStatus.NOT_APPROVED:
            raise ValueError("Draft cannot carry approval state.")
        if self.status == WorkflowExecutionStatus.RUNNING and self.started_at is None:
            raise ValueError("Running workflow requires started_at.")
        if self.status in {WorkflowExecutionStatus.COMPLETED, WorkflowExecutionStatus.FAILED} and self.started_at is None:
            raise ValueError("Completed and failed workflows require started_at.")
        if self.status in {WorkflowExecutionStatus.COMPLETED, WorkflowExecutionStatus.FAILED, WorkflowExecutionStatus.CANCELLED} and self.completed_at is None:
            raise ValueError("Terminal workflow requires completed_at.")
        if self.status in {WorkflowExecutionStatus.COMPLETED, WorkflowExecutionStatus.FAILED} and self.duration_ms is None:
            raise ValueError("Completed and failed workflows require duration_ms.")
        if self.status == WorkflowExecutionStatus.FAILED and self.error is None:
            raise ValueError("Failed workflow requires a structured error.")
        if self.status != WorkflowExecutionStatus.FAILED and self.error is not None:
            raise ValueError("Only failed workflow may contain execution error.")
        statuses = [node.status for node in self.node_states]
        if self.status in {WorkflowExecutionStatus.DRAFT, WorkflowExecutionStatus.VALIDATED, WorkflowExecutionStatus.AWAITING_APPROVAL, WorkflowExecutionStatus.APPROVED} and any(item != NodeExecutionStatus.PENDING for item in statuses):
            raise ValueError("Non-running workflow lifecycle states must have pending nodes only.")
        if self.status == WorkflowExecutionStatus.COMPLETED and any(item != NodeExecutionStatus.COMPLETED for item in statuses):
            raise ValueError("Completed workflow requires every node completed.")
        if self.status == WorkflowExecutionStatus.CANCELLED and any(item in {NodeExecutionStatus.PENDING, NodeExecutionStatus.RUNNING} for item in statuses):
            raise ValueError("Cancelled workflow cannot retain pending or running nodes.")
        if self.status == WorkflowExecutionStatus.RUNNING:
            running_indexes = [i for i, item in enumerate(statuses) if item == NodeExecutionStatus.RUNNING]
            if len(running_indexes) > 1:
                raise ValueError("Sequential workflow can have at most one running node.")
            if running_indexes:
                boundary = running_indexes[0]
                if any(item != NodeExecutionStatus.COMPLETED for item in statuses[:boundary]):
                    raise ValueError("Running workflow node states must have a completed upstream prefix.")
                if any(item != NodeExecutionStatus.PENDING for item in statuses[boundary + 1:]):
                    raise ValueError("Downstream nodes must remain pending while a node is running.")
            else:
                pending_seen = False
                for item in statuses:
                    if item == NodeExecutionStatus.PENDING:
                        pending_seen = True
                    elif item != NodeExecutionStatus.COMPLETED or pending_seen:
                        raise ValueError("Running workflow can be between nodes only after a completed prefix.")
        if self.status == WorkflowExecutionStatus.FAILED and NodeExecutionStatus.FAILED not in statuses:
            raise ValueError("Failed workflow requires a failed node state.")
        if self.status == WorkflowExecutionStatus.FAILED:
            failed_indexes = [i for i, item in enumerate(statuses) if item == NodeExecutionStatus.FAILED]
            if len(failed_indexes) != 1:
                raise ValueError("Failed workflow requires exactly one failed node in this sequential MVP.")
            failed_index = failed_indexes[0]
            if any(item != NodeExecutionStatus.COMPLETED for item in statuses[:failed_index]):
                raise ValueError("Nodes before a failed node must be completed.")
            if any(item != NodeExecutionStatus.SKIPPED for item in statuses[failed_index + 1:]):
                raise ValueError("Nodes after a failed node must remain skipped.")
            if states[self.execution_order[failed_index]].error != self.error:
                raise ValueError("Workflow error must match its failed node error.")
        if self.status in {WorkflowExecutionStatus.DRAFT, WorkflowExecutionStatus.VALIDATED, WorkflowExecutionStatus.AWAITING_APPROVAL, WorkflowExecutionStatus.APPROVED} and any((self.started_at, self.completed_at, self.duration_ms, self.error)):
            raise ValueError("Pre-execution workflow states cannot contain execution timestamps or errors.")
        if self.started_at is not None and self.completed_at is not None and self.completed_at < self.started_at:
            raise ValueError("Workflow completion cannot precede start.")
        for ref in (*self.result_references, *self.artifact_references, *self.processed_datasets):
            if ref.execution_id != self.execution_id:
                raise ValueError("Result and artifact references must belong to this execution.")
        for result in self.result_references:
            producer = next((item for item in workflow.nodes if item.id == result.producer_node_id), None)
            if producer is None or producer.result_name != result.name or producer.result_reference is None or producer.result_reference.name != result.name:
                raise ValueError("Named result reference owner does not match workflow snapshot.")
            if states[result.producer_node_id].status not in {NodeExecutionStatus.RUNNING, NodeExecutionStatus.COMPLETED}:
                raise ValueError("Named result reference requires an active or completed producer node.")
        for artifact in self.artifact_references:
            producer = next((item for item in workflow.nodes if item.id == artifact.producer_node_id), None)
            if producer is None:
                raise ValueError("Artifact reference owner does not match workflow snapshot.")
            if artifact.artifact_kind == "chart":
                logical_id = artifact.metadata.get("workflow_chart_id")
                if (
                    producer.chart_reference is None
                    or producer.chart_reference.producer_node_id != producer.id
                    or (producer.chart_reference.chart_id != artifact.artifact_id
                        and producer.chart_reference.chart_id != logical_id)
                ):
                    raise ValueError("Chart artifact reference owner does not match workflow snapshot.")
            elif producer.operator_id != "export_chart":
                raise ValueError("Export artifact reference must belong to an export node.")
            elif not any(
                item.artifact_kind == "chart"
                and item.artifact_id == artifact.metadata.get("source_chart_id")
                for item in self.artifact_references
            ):
                raise ValueError("Export artifact must reference a chart owned by this execution.")
            if states[artifact.producer_node_id].status not in {NodeExecutionStatus.RUNNING, NodeExecutionStatus.COMPLETED}:
                raise ValueError("Artifact reference requires an active or completed producer node.")
        for processed in self.processed_datasets:
            producer = next((item for item in workflow.nodes if item.id == processed.producer_node_id), None)
            if producer is None or producer.operator_id != "save_processed_dataset":
                raise ValueError("Processed dataset reference owner does not match workflow snapshot.")
            if states[processed.producer_node_id].status not in {NodeExecutionStatus.RUNNING, NodeExecutionStatus.COMPLETED}:
                raise ValueError("Processed dataset reference requires an active or completed producer node.")
        return self


def progress_for_nodes(nodes: list[NodeExecutionState]) -> ExecutionProgress:
    statuses = [node.status for node in nodes]
    counts = {status: statuses.count(status) for status in NodeExecutionStatus}
    terminal = counts[NodeExecutionStatus.COMPLETED] + counts[NodeExecutionStatus.FAILED] + counts[NodeExecutionStatus.SKIPPED]
    total = len(nodes)
    return ExecutionProgress(
        total_nodes=total,
        pending_nodes=counts[NodeExecutionStatus.PENDING],
        running_nodes=counts[NodeExecutionStatus.RUNNING],
        completed_nodes=counts[NodeExecutionStatus.COMPLETED],
        failed_nodes=counts[NodeExecutionStatus.FAILED],
        skipped_nodes=counts[NodeExecutionStatus.SKIPPED],
        percent=100.0 if total == 0 else terminal * 100.0 / total,
    )


def workflow_fingerprint(workflow: WorkflowDefinition) -> str:
    return hashlib.sha256(workflow.model_dump_json().encode("utf-8")).hexdigest()


def validation_fingerprint(result: object) -> str:
    dump = result.model_dump_json()  # type: ignore[attr-defined]
    return hashlib.sha256(dump.encode("utf-8")).hexdigest()


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _validate_bounded_json_summary(value: dict[str, JsonValue]) -> None:
    encoded = json.dumps(value, allow_nan=False, separators=(",", ":")).encode("utf-8")
    if len(value) > 32 or len(encoded) > 8192:
        raise ValueError("Serializable result and artifact summaries must be bounded.")
