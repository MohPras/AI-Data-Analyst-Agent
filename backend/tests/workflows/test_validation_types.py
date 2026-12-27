import json

import pytest
from pydantic import ValidationError

from app.workflows.validation_types import (
    ValidationCategory,
    ValidationSeverity,
    ValidationStatus,
    WorkflowValidationResult,
)


def result(status, is_valid, errors=None, warnings=None, nodes=2):
    errors = errors or []
    warnings = warnings or []
    return WorkflowValidationResult(
        workflow_id="wf_test",
        revision=1,
        status=status,
        is_valid=is_valid,
        errors=errors,
        warnings=warnings,
        summary={"total_nodes": nodes, "error_count": len(errors), "warning_count": len(warnings)},
    )


def issue(severity, category=ValidationCategory.PARAMETER, **kwargs):
    return {"code": "PARAMETER.INVALID", "severity": severity, "category": category, "message": "Invalid parameter.", **kwargs}


def test_valid_result_and_warning_only_result():
    assert result(ValidationStatus.VALID, True).is_valid is True
    warning = result(ValidationStatus.VALID, True, warnings=[issue(ValidationSeverity.WARNING)])
    assert warning.summary.warning_count == 1


def test_invalid_result_and_issue_scopes():
    value = result(ValidationStatus.INVALID, False, errors=[issue(ValidationSeverity.ERROR, node_id="node_1", operator_id="group_by_analysis", parameter_path="aggregations[0].operation")])
    assert value.errors[0].node_id == "node_1"
    assert value.errors[0].parameter_path == "aggregations[0].operation"


def test_incomplete_pending_and_multiple_issues():
    incomplete = result(ValidationStatus.INCOMPLETE, False, warnings=[issue(ValidationSeverity.WARNING, category=ValidationCategory.PARAMETER)])
    pending = result(ValidationStatus.PENDING, False, warnings=[issue(ValidationSeverity.WARNING, category=ValidationCategory.UPSTREAM_SCHEMA)])
    assert incomplete.is_valid is False and pending.is_valid is False
    multiple = result(ValidationStatus.INVALID, False, errors=[issue(ValidationSeverity.ERROR), issue(ValidationSeverity.ERROR, category=ValidationCategory.STRUCTURAL)])
    assert multiple.summary.error_count == 2


@pytest.mark.parametrize("field,value", [("severity", "fatal"), ("category", "not_a_category"), ("code", "bad code")])
def test_invalid_enum_or_code_rejected(field, value):
    payload = issue(ValidationSeverity.ERROR)
    payload[field] = value
    with pytest.raises(ValidationError):
        result(ValidationStatus.INVALID, False, errors=[payload])


def test_workflow_level_issue_has_no_node_scope():
    value = result(ValidationStatus.INVALID, False, errors=[issue(ValidationSeverity.ERROR, category=ValidationCategory.STRUCTURAL)])
    assert value.errors[0].node_id is None


def test_inconsistent_results_rejected():
    with pytest.raises(ValidationError):
        result(ValidationStatus.VALID, False)
    with pytest.raises(ValidationError):
        result(ValidationStatus.INVALID, False, warnings=[issue(ValidationSeverity.WARNING)])
    with pytest.raises(ValidationError):
        WorkflowValidationResult(status="invalid", is_valid=False, errors=[issue(ValidationSeverity.ERROR)], summary={"total_nodes": 1, "error_count": 0, "warning_count": 0})


def test_json_round_trip():
    original = result(ValidationStatus.INVALID, False, errors=[issue(ValidationSeverity.ERROR, parameter_path="aggregations[0].operation")])
    encoded = original.model_dump_json()
    decoded = WorkflowValidationResult.model_validate_json(encoded)
    assert json.loads(encoded)["status"] == "invalid"
    assert decoded == original
