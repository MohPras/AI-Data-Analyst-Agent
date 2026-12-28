import json

import pytest
from pydantic import ValidationError

from app.workflows.planner import PlannerDraft, ProviderPlannerResponse, ProviderRegenerationResponse
from app.workflows.regeneration import (
    RequestedOperatorAddition,
    WorkflowChangeContract,
    WorkflowChangeKind,
    WorkflowChangeOperation,
    WorkflowPreservationConstraints,
)


def test_add_chart_contract_preserves_existing_chart_and_allows_new_chart():
    contract = WorkflowChangeContract(
        operations=[WorkflowChangeOperation(
            kind=WorkflowChangeKind.ADD,
            requested_operator_additions=[RequestedOperatorAddition(operator_id="create_bar_chart", count=1)],
        )],
        preservation=WorkflowPreservationConstraints(
            preserve_node_ids=["existing_bar"],
            preserve_chart_ids=["existing_bar_artifact"],
            preserve_named_result_names=["existing_summary"],
        ),
    )
    assert contract.operations[0].requested_operator_additions[0].count == 1
    assert contract.preservation.preserve_chart_ids == ["existing_bar_artifact"]


@pytest.mark.parametrize("kind,target,additions", [
    ("modify", ["bar"], []),
    ("remove", ["bar"], []),
    ("replace", ["bar"], [{"operator_id": "create_donut_chart", "count": 1}]),
    ("add", [], [{"operator_id": "group_by_analysis", "count": 1}, {"operator_id": "create_bar_chart", "count": 1}]),
    ("regenerate", [], []),
])
def test_change_contract_supported_operation_shapes(kind, target, additions):
    operation = WorkflowChangeOperation(kind=kind, target_existing_node_ids=target, requested_operator_additions=additions)
    contract = WorkflowChangeContract(operations=[operation])
    assert contract.operations[0].kind.value == kind


def test_mixed_change_contract_supports_add_and_targeted_modify():
    contract = WorkflowChangeContract(operations=[
        WorkflowChangeOperation(kind="modify", target_existing_node_ids=["bar"]),
        WorkflowChangeOperation(kind="add", requested_operator_additions=[{"operator_id": "create_line_chart", "count": 1}]),
    ], preservation=WorkflowPreservationConstraints(preserve_node_ids=["line_old"], modifiable_node_ids=["bar"]))
    assert len(contract.operations) == 2


@pytest.mark.parametrize("payload", [
    {"kind": "unknown", "target_existing_node_ids": ["bar"]},
    {"kind": "add", "requested_operator_additions": []},
    {"kind": "modify", "target_existing_node_ids": []},
    {"kind": "remove", "target_existing_node_ids": ["bar"], "requested_operator_additions": [{"operator_id": "create_bar_chart", "count": 1}]},
    {"kind": "replace", "target_existing_node_ids": ["bar"]},
    {"kind": "add", "requested_operator_additions": [{"operator_id": "not_registered", "count": 1}]},
    {"kind": "add", "requested_operator_additions": [{"operator_id": "create_bar_chart", "count": 0}]},
    {"kind": "modify", "target_existing_node_ids": ["bar", "bar"]},
])
def test_malformed_or_unregistered_change_operation_is_rejected(payload):
    with pytest.raises((ValidationError, ValueError)):
        WorkflowChangeOperation.model_validate(payload)


def test_conflicting_preservation_constraints_are_rejected():
    with pytest.raises(ValidationError):
        WorkflowPreservationConstraints(preserve_node_ids=["bar"], modifiable_node_ids=["bar"])
    with pytest.raises(ValidationError):
        WorkflowPreservationConstraints(modifiable_node_ids=["bar"], removable_node_ids=["bar"])
    with pytest.raises(ValidationError):
        WorkflowPreservationConstraints(preserve_chart_ids=["chart", "chart"])


def test_target_cannot_be_preserved_and_regeneration_cannot_mix_changes():
    with pytest.raises(ValidationError):
        WorkflowChangeContract(operations=[WorkflowChangeOperation(kind="modify", target_existing_node_ids=["bar"])],
            preservation=WorkflowPreservationConstraints(preserve_node_ids=["bar"], modifiable_node_ids=["bar"]))
    with pytest.raises(ValidationError):
        WorkflowChangeContract(operations=[WorkflowChangeOperation(kind="regenerate"), WorkflowChangeOperation(kind="add", requested_operator_additions=[{"operator_id": "create_bar_chart", "count": 1}])])


def test_duplicate_targets_across_operations_are_rejected():
    with pytest.raises(ValidationError):
        WorkflowChangeContract(operations=[
            WorkflowChangeOperation(kind="modify", target_existing_node_ids=["bar"]),
            WorkflowChangeOperation(kind="remove", target_existing_node_ids=["bar"]),
        ])


def test_contract_runtime_bounds_remain_enforced_without_provider_schema_array_bounds():
    with pytest.raises(ValidationError):
        RequestedOperatorAddition(operator_id="create_bar_chart", count=101)
    with pytest.raises(ValidationError):
        WorkflowChangeOperation(kind="modify", target_existing_node_ids=[f"node_{index}" for index in range(101)])
    with pytest.raises(ValidationError):
        WorkflowPreservationConstraints(preserve_node_ids=[f"node_{index}" for index in range(501)])
    operations = [WorkflowChangeOperation(kind="regenerate") for _ in range(9)]
    with pytest.raises(ValidationError):
        WorkflowChangeContract(operations=operations)

    schema = PlannerDraft.model_json_schema()
    contract_schema = schema["$defs"]["WorkflowChangeContract"]["properties"]
    operation_schema = schema["$defs"]["WorkflowChangeOperation"]["properties"]
    preservation_schema = schema["$defs"]["WorkflowPreservationConstraints"]["properties"]
    addition_schema = schema["$defs"]["RequestedOperatorAddition"]["properties"]
    assert "maxItems" not in contract_schema["operations"]
    assert "maxItems" not in operation_schema["target_existing_node_ids"]
    assert "maxItems" not in preservation_schema["preserve_node_ids"]
    assert "minimum" not in addition_schema["count"]
    assert "maximum" not in addition_schema["count"]
    provider_sizes = [
        len(json.dumps(ProviderPlannerResponse.model_json_schema(), separators=(",", ":"))),
        len(json.dumps(ProviderRegenerationResponse.model_json_schema(), separators=(",", ":"))),
    ]
    # Explicit ProviderNode and ProviderAddition schemas are intentionally
    # larger than the former unrestricted boundary, while remaining bounded
    # and below the provider complexity observed in the previous contract.
    assert max(provider_sizes) < 4_000
