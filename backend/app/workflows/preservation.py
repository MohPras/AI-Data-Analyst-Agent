"""Deterministic semantic preservation checks for workflow regeneration candidates."""

from __future__ import annotations

from collections import Counter

from app.schemas.workflow import WorkflowDefinition, WorkflowNode
from app.workflows.regeneration import WorkflowChangeContract, WorkflowChangeKind
from app.workflows.validation_types import (
    ValidationCategory,
    ValidationIssue,
    ValidationSeverity,
    ValidationStatus,
    ValidationSummary,
    WorkflowValidationResult,
)
from app.workflows.validation_rules import inspect_structure


def _node_signature(node: WorkflowNode) -> dict:
    return node.model_dump(mode="json", exclude_none=False)


def _issue(code: str, message: str, *, node_id: str | None = None, path: str | None = None) -> ValidationIssue:
    return ValidationIssue(code=code, severity=ValidationSeverity.ERROR, category=ValidationCategory.STRUCTURAL,
                           node_id=node_id, parameter_path=path, message=message)


def validate_change_contract(
    base: WorkflowDefinition,
    contract: WorkflowChangeContract,
) -> WorkflowValidationResult:
    """Validate contract references against a base before candidate correction begins."""
    issues: list[ValidationIssue] = []
    nodes = {node.id for node in base.nodes}
    charts = {node.chart_reference.chart_id for node in base.nodes if node.chart_reference}
    results = {node.result_reference.name for node in base.nodes if node.result_reference}

    for operation in contract.operations:
        for node_id in operation.target_existing_node_ids:
            if node_id not in nodes:
                issues.append(_issue("REGEN.UNKNOWN_TARGET_NODE", "A change target does not exist in the base workflow.", node_id=node_id))
    for node_id in contract.preservation.preserve_node_ids:
        if node_id not in nodes:
            issues.append(_issue("REGEN.UNKNOWN_PRESERVATION_REFERENCE", "A preserved node does not exist in the base workflow.", node_id=node_id))
    for node_id in set(contract.preservation.modifiable_node_ids) | set(contract.preservation.removable_node_ids):
        if node_id not in nodes:
            issues.append(_issue("REGEN.UNKNOWN_PRESERVATION_REFERENCE", "A change permission references an unknown base node.", node_id=node_id))
    for chart_id in contract.preservation.preserve_chart_ids:
        if chart_id not in charts:
            issues.append(_issue("REGEN.UNKNOWN_PRESERVATION_REFERENCE", "A preserved chart does not exist in the base workflow.", node_id=chart_id))
    for result_name in contract.preservation.preserve_named_result_names:
        if result_name not in results:
            issues.append(_issue("REGEN.UNKNOWN_PRESERVATION_REFERENCE", "A preserved named result does not exist in the base workflow.", node_id=result_name))

    return WorkflowValidationResult(
        workflow_id=base.workflow_id,
        revision=base.revision,
        status=ValidationStatus.INVALID if issues else ValidationStatus.VALID,
        is_valid=not issues,
        errors=issues,
        summary=ValidationSummary(total_nodes=len(base.nodes), error_count=len(issues), warning_count=0),
    )


def check_workflow_preservation(
    base: WorkflowDefinition,
    contract: WorkflowChangeContract,
    candidate: WorkflowDefinition,
) -> WorkflowValidationResult:
    """Compare base, explicit change permissions, and candidate without side effects."""
    issues: list[ValidationIssue] = []
    if candidate.workflow_id != base.workflow_id:
        issues.append(_issue("REGEN.WORKFLOW_ID_MISMATCH", "Candidate must preserve the base workflow identity."))
    if candidate.revision != base.revision + 1:
        issues.append(_issue("REGEN.REVISION_MISMATCH", "Candidate revision must increment the base revision exactly once."))
    if candidate.dataset != base.dataset:
        issues.append(_issue("REGEN.DATASET_IDENTITY_MISMATCH", "Candidate must preserve the base dataset identity."))

    base_nodes = {node.id: node for node in base.nodes}
    candidate_nodes = {node.id: node for node in candidate.nodes}
    ops = contract.operations
    removable = {node_id for op in ops if op.kind in {WorkflowChangeKind.REMOVE, WorkflowChangeKind.REPLACE} for node_id in op.target_existing_node_ids}
    modifiable = {node_id for op in ops if op.kind in {WorkflowChangeKind.MODIFY, WorkflowChangeKind.REPLACE} for node_id in op.target_existing_node_ids}
    preserve = set(contract.preservation.preserve_node_ids)
    if not any(op.kind == WorkflowChangeKind.REGENERATE for op in ops):
        preserve |= set(base_nodes) - modifiable - removable
    protected_chart_ids = set(contract.preservation.preserve_chart_ids)
    protected_result_names = set(contract.preservation.preserve_named_result_names)

    for node_id in sorted(set(base_nodes) - set(candidate_nodes)):
        if node_id not in removable:
            issues.append(_issue("REGEN.PROTECTED_NODE_REMOVED", "An existing node was removed without contract permission.", node_id=node_id))
    for node_id in sorted(set(base_nodes) & set(candidate_nodes)):
        old, new = base_nodes[node_id], candidate_nodes[node_id]
        protected_chart = old.chart_reference is not None and old.chart_reference.chart_id in protected_chart_ids
        protected_result = old.result_reference is not None and old.result_reference.name in protected_result_names
        if protected_chart and (new.chart_reference != old.chart_reference or new.chart_name != old.chart_name):
            code = "REGEN.CHART_IDENTITY_CHANGED"
            issues.append(_issue(code, "A protected chart or named result changed.", node_id=node_id))
        elif protected_result and (new.result_reference != old.result_reference or new.result_name != old.result_name):
            issues.append(_issue("REGEN.NAMED_RESULT_CHANGED", "A protected named result changed.", node_id=node_id))
        elif node_id in preserve and _node_signature(old) != _node_signature(new):
            issues.append(_issue("REGEN.UNEXPECTED_NODE_MODIFICATION", "A node declared for preservation changed.", node_id=node_id))
        elif node_id in modifiable and _node_signature(old) == _node_signature(new):
            issues.append(_issue("REGEN.REQUIRED_MODIFICATION_MISSING", "An authorized modification did not change the targeted node.", node_id=node_id))
        elif _node_signature(old) != _node_signature(new) and node_id not in modifiable:
            issues.append(_issue("REGEN.UNAUTHORIZED_NODE_MODIFICATION", "An existing node changed without contract permission.", node_id=node_id))

    missing_targets = (set(contract.preservation.preserve_node_ids) | set(contract.preservation.modifiable_node_ids) | set(contract.preservation.removable_node_ids) | set(protected_chart_ids) | set(protected_result_names))
    known_refs = set(base_nodes) | {n.chart_reference.chart_id for n in base.nodes if n.chart_reference} | {n.result_reference.name for n in base.nodes if n.result_reference}
    for ref in sorted(missing_targets - known_refs):
        issues.append(_issue("REGEN.UNKNOWN_PRESERVATION_REFERENCE", "A preservation constraint does not resolve in the base workflow.", node_id=ref))
    for op in ops:
        for node_id in op.target_existing_node_ids:
            if node_id not in base_nodes:
                issues.append(_issue("REGEN.UNKNOWN_TARGET_NODE", "A change target does not exist in the base workflow.", node_id=node_id))

    new_nodes = [node for node_id, node in candidate_nodes.items() if node_id not in base_nodes]
    if not any(op.kind == WorkflowChangeKind.REGENERATE for op in ops):
        expected_additions = Counter()
        for op in ops:
            for addition in op.requested_operator_additions:
                expected_additions[addition.operator_id] += addition.count
        actual_additions = Counter(node.operator_id for node in new_nodes)
        for operator_id, expected in expected_additions.items():
            if actual_additions[operator_id] < expected:
                issues.append(_issue("REGEN.MISSING_REQUESTED_ADDITION", f"Candidate is missing requested addition(s) for {operator_id}."))
            elif actual_additions[operator_id] > expected:
                issues.append(_issue("REGEN.UNEXPECTED_ADDITION", f"Candidate added more {operator_id} nodes than requested."))
        for operator_id in sorted(set(actual_additions) - set(expected_additions)):
            issues.append(_issue("REGEN.UNEXPECTED_ADDITION", f"Candidate added an unrequested {operator_id} node."))

    base_chart_ids = {node.chart_reference.chart_id for node in base.nodes if node.chart_reference and node.chart_reference.chart_id}
    candidate_chart_ids = [node.chart_reference.chart_id for node in candidate.nodes if node.chart_reference and node.chart_reference.chart_id]
    if len(candidate_chart_ids) != len(set(candidate_chart_ids)):
        issues.append(_issue("REGEN.DUPLICATE_CHART_IDENTITY", "Candidate chart identities must be unique."))
    for chart_id in protected_chart_ids:
        if chart_id not in candidate_chart_ids:
            issues.append(_issue("REGEN.CHART_IDENTITY_CHANGED", "A protected chart identity is missing."))
    if any(node.chart_reference and node.chart_reference.chart_id in base_chart_ids for node in new_nodes):
        issues.append(_issue("REGEN.CHART_IDENTITY_CHANGED", "A new chart reused an existing chart identity."))

    # Existing protected nodes must retain their relative topological order. The
    # centralized validator remains responsible for reporting malformed topology.
    base_structure, candidate_structure = inspect_structure(base), inspect_structure(candidate)
    base_order = base_structure.execution_order or base_structure.partial_order
    candidate_order = candidate_structure.execution_order or candidate_structure.partial_order
    if base_order and candidate_order:
        protected_order = [node_id for node_id in base_order if node_id in preserve and node_id in candidate_nodes]
        observed_order = [node_id for node_id in candidate_order if node_id in set(protected_order)]
        if observed_order != protected_order:
            issues.append(_issue("REGEN.PROTECTED_NODE_ORDER_CHANGED", "Relative execution order of preserved nodes changed."))

    errors = issues
    return WorkflowValidationResult(
        workflow_id=candidate.workflow_id,
        revision=candidate.revision,
        status=ValidationStatus.INVALID if errors else ValidationStatus.VALID,
        is_valid=not errors,
        errors=errors,
        summary=ValidationSummary(total_nodes=len(candidate.nodes), error_count=len(errors), warning_count=0),
    )
