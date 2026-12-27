"""Pure structural and dataset validation helpers for workflow drafts."""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import dataclass

from app.schemas.workflow import WorkflowDefinition
from app.services import dataset_service
from app.workflows.validation_types import (
    ValidationCategory,
    ValidationIssue,
    ValidationSeverity,
)


@dataclass(frozen=True)
class StructuralInspection:
    issues: tuple[ValidationIssue, ...]
    execution_order: tuple[str, ...]
    partial_order: tuple[str, ...] = ()


def dataset_identity_fingerprint(metadata: dict, filename: str | None = None) -> str:
    """Fingerprint stable file identity fields without reading file contents."""
    modified = metadata.get("modified_at")
    payload = {
        "filename": filename or metadata.get("filename"),
        "format": metadata.get("format"),
        "file_size_bytes": metadata.get("file_size_bytes"),
        "modified_at": modified.isoformat() if hasattr(modified, "isoformat") else str(modified),
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def _issue(code: str, message: str, *, node_id: str | None = None, operator_id: str | None = None) -> ValidationIssue:
    return ValidationIssue(code=code, severity=ValidationSeverity.ERROR, category=ValidationCategory.STRUCTURAL, node_id=node_id, operator_id=operator_id, message=message)


def inspect_structure(workflow: WorkflowDefinition) -> StructuralInspection:
    nodes = workflow.nodes
    issues: list[ValidationIssue] = []
    if not nodes:
        return StructuralInspection((_issue("STRUCT.EMPTY_WORKFLOW", "Workflow tidak memiliki node."),), ())

    counts = Counter(node.id for node in nodes)
    duplicates = {node_id for node_id, count in counts.items() if count > 1}
    for node_id in sorted(duplicates):
        issues.append(_issue("STRUCT.DUPLICATE_NODE_ID", "Node ID harus unik.", node_id=node_id))

    known_ids = set(counts)
    edge_counts = Counter((edge.source, edge.target) for edge in workflow.edges)
    for source, target in sorted(edge_counts):
        if edge_counts[(source, target)] > 1:
            issues.append(_issue("STRUCT.DUPLICATE_EDGE", "Edge duplikat tidak diizinkan.", node_id=target))

    valid_edges: list[tuple[str, str]] = []
    for edge in workflow.edges:
        invalid = False
        if edge.source not in known_ids:
            issues.append(_issue("STRUCT.INVALID_EDGE_SOURCE", "Edge memiliki source yang tidak dikenal.", node_id=edge.target if edge.target in known_ids else None))
            invalid = True
        if edge.target not in known_ids:
            issues.append(_issue("STRUCT.INVALID_EDGE_TARGET", "Edge memiliki target yang tidak dikenal.", node_id=edge.source if edge.source in known_ids else None))
            invalid = True
        if edge.source == edge.target:
            issues.append(_issue("STRUCT.SELF_LOOP", "Self-loop tidak diizinkan.", node_id=edge.source if edge.source in known_ids else None))
            invalid = True
        if not invalid:
            valid_edges.append((edge.source, edge.target))

    indegree = {node_id: 0 for node_id in known_ids}
    outdegree = {node_id: 0 for node_id in known_ids}
    adjacency: dict[str, list[str]] = defaultdict(list)
    for source, target in valid_edges:
        indegree[target] += 1
        outdegree[source] += 1
        adjacency[source].append(target)
    for node_id in sorted(known_ids):
        if indegree[node_id] > 1 or outdegree[node_id] > 1:
            node = next(item for item in nodes if item.id == node_id)
            issues.append(_issue("STRUCT.BRANCHING_NOT_SUPPORTED", "Branching dan parallel topology tidak didukung.", node_id=node_id, operator_id=node.operator_id))

    # Deterministic topological walk, with cycle detection and graph-derived order.
    ready = sorted(node_id for node_id, degree in indegree.items() if degree == 0)
    work_indegree = dict(indegree)
    order: list[str] = []
    while ready:
        current = ready.pop(0)
        order.append(current)
        for target in sorted(adjacency.get(current, [])):
            work_indegree[target] -= 1
            if work_indegree[target] == 0:
                ready.append(target)
                ready.sort()
    cyclic = len(order) != len(known_ids)
    if cyclic:
        issues.append(_issue("STRUCT.CYCLE_DETECTED", "Workflow mengandung cycle."))
        order = []
    elif len(ready) == 0 and len(order) < len(known_ids):
        issues.append(_issue("STRUCT.DISCONNECTED_NODES", "Workflow memiliki node yang tidak terhubung."))

    if not cyclic and order:
        roots = [node_id for node_id in order if indegree[node_id] == 0]
        if len(roots) != 1:
            issues.append(_issue("STRUCT.DISCONNECTED_NODES", "Workflow harus berupa satu komponen terhubung."))
        elif len(order) > 1 and any(indegree[node_id] == 0 for node_id in order[1:]):
            issues.append(_issue("STRUCT.DISCONNECTED_NODES", "Workflow memiliki node yang tidak terhubung."))

    source_nodes = [node for node in nodes if node.operator_id == "load_dataset"]
    if not source_nodes:
        issues.append(_issue("STRUCT.MISSING_DATASET_SOURCE", "Workflow harus memiliki satu Load Dataset node."))
    elif len(source_nodes) > 1:
        for node in source_nodes:
            issues.append(_issue("STRUCT.MULTIPLE_DATASET_SOURCES", "Workflow hanya mendukung satu Load Dataset node.", node_id=node.id, operator_id=node.operator_id))
    elif order and source_nodes[0].id != order[0]:
        issues.append(_issue("STRUCT.INVALID_DATASET_SOURCE_POSITION", "Load Dataset harus menjadi node pertama pada execution order.", node_id=source_nodes[0].id, operator_id=source_nodes[0].operator_id))

    if len(nodes) == 1 and len(source_nodes) == 1 and not workflow.edges and not issues:
        return StructuralInspection((), (nodes[0].id,))
    return StructuralInspection(tuple(issues), tuple(order) if not issues else (), tuple(order))


def inspect_dataset_reference(workflow: WorkflowDefinition) -> tuple[list[ValidationIssue], dict[str, str] | None, str | None]:
    issues: list[ValidationIssue] = []
    filename = workflow.dataset.filename if workflow.dataset else None
    if not filename:
        return [ValidationIssue(code="DATASET.REFERENCE_REQUIRED", severity=ValidationSeverity.ERROR, category=ValidationCategory.DATASET, message="Dataset reference wajib tersedia.")], None, None

    source_nodes = [node for node in workflow.nodes if node.operator_id == "load_dataset"]
    for node in source_nodes:
        node_filename = node.parameters.get("filename")
        if node_filename is not None and node_filename != filename:
            issues.append(ValidationIssue(code="DATASET.REFERENCE_MISMATCH", severity=ValidationSeverity.ERROR, category=ValidationCategory.DATASET, node_id=node.id, operator_id=node.operator_id, parameter_path="filename", message="Filename pada Load Dataset tidak sama dengan workflow dataset reference."))
    try:
        path = dataset_service.get_dataset_path(filename)
        if path.suffix.lower() not in dataset_service.SUPPORTED_FORMATS:
            issues.append(ValidationIssue(code="DATASET.UNSUPPORTED_FORMAT", severity=ValidationSeverity.ERROR, category=ValidationCategory.DATASET, message="Format dataset tidak didukung."))
            return issues, None, None
        metadata = dataset_service.get_dataset_metadata(filename)
        # Read-only load uses the existing service, which owns row/column resource checks.
        frame = dataset_service.load_dataset(filename)
        if frame.empty or frame.shape[1] == 0:
            issues.append(ValidationIssue(code="DATASET.EMPTY", severity=ValidationSeverity.ERROR, category=ValidationCategory.DATASET, message="Dataset kosong atau tidak memiliki kolom."))
        if metadata.get("format") not in {"csv", "xlsx"}:
            issues.append(ValidationIssue(code="DATASET.UNSUPPORTED_FORMAT", severity=ValidationSeverity.ERROR, category=ValidationCategory.DATASET, message="Format dataset tidak didukung."))
        fingerprint = dataset_identity_fingerprint(metadata, filename)
        return issues, {str(column): str(dtype) for column, dtype in frame.dtypes.items()}, fingerprint
    except FileNotFoundError:
        issues.append(ValidationIssue(code="DATASET.NOT_FOUND", severity=ValidationSeverity.ERROR, category=ValidationCategory.DATASET, message="Dataset tidak ditemukan pada storage original."))
    except ValueError as exc:
        message = str(exc).lower()
        if "format" in message:
            code, safe_message = "DATASET.UNSUPPORTED_FORMAT", "Format dataset tidak didukung."
        elif "nama dataset" in message or "akses dataset" in message:
            code, safe_message = "DATASET.UNSAFE_REFERENCE", "Dataset reference tidak aman atau tidak valid."
        elif "too many rows" in message or "too many columns" in message or "row limit" in message or "column limit" in message or "resource" in message:
            code, safe_message = "DATASET.RESOURCE_LIMIT", "Dataset melampaui kebijakan resource yang tersedia."
        else:
            code, safe_message = "DATASET.UNREADABLE", "Dataset tidak dapat dibaca atau format isinya tidak valid."
        issues.append(ValidationIssue(code=code, severity=ValidationSeverity.ERROR, category=ValidationCategory.DATASET, message=safe_message))
    except OSError:
        issues.append(ValidationIssue(code="DATASET.STORAGE_UNAVAILABLE", severity=ValidationSeverity.ERROR, category=ValidationCategory.DATASET, message="Dataset storage tidak dapat diakses."))
    return issues, None, None


def validate_dataset_reference(workflow: WorkflowDefinition) -> list[ValidationIssue]:
    """Compatibility wrapper for callers that only need dataset issues."""
    issues, _, _ = inspect_dataset_reference(workflow)
    return issues


def dataset_column_types(filename: str) -> dict[str, str]:
    """Use existing dataset loading policy to return actual column dtypes."""
    frame = dataset_service.load_dataset(filename)
    return {str(column): str(dtype) for column, dtype in frame.dtypes.items()}
