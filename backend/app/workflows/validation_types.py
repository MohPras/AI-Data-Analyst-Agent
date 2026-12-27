"""Typed, deterministic result contracts for workflow validation.

This module contains result types only. It does not validate or execute a
WorkflowDefinition and does not represent human approval.
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ValidationSeverity(str, Enum):
    ERROR = "error"
    WARNING = "warning"


class ValidationStatus(str, Enum):
    VALID = "valid"
    INVALID = "invalid"
    INCOMPLETE = "incomplete"
    PENDING = "pending"


class ValidationCategory(str, Enum):
    STRUCTURAL = "structural"
    DATASET = "dataset"
    OPERATOR = "operator"
    PARAMETER = "parameter"
    UPSTREAM_SCHEMA = "upstream_schema"
    DATA_TYPE = "data_type"
    NAMED_RESULT = "named_result"
    CHART_REFERENCE = "chart_reference"
    OUTPUT = "output"
    EXECUTION_READINESS = "execution_readiness"


class ValidationIssue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=128, pattern=r"^[A-Z][A-Z0-9_.-]*$")
    severity: ValidationSeverity
    category: ValidationCategory
    node_id: str | None = Field(default=None, min_length=1, max_length=128)
    operator_id: str | None = Field(default=None, min_length=1, max_length=128)
    parameter_path: str | None = Field(default=None, min_length=1, max_length=512)
    message: str = Field(min_length=1, max_length=2000)
    suggestion: str | None = Field(default=None, max_length=2000)


class ValidationSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_nodes: int = Field(ge=0)
    error_count: int = Field(ge=0)
    warning_count: int = Field(ge=0)


class WorkflowValidationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    workflow_id: str | None = Field(default=None, min_length=1, max_length=128)
    revision: int | None = Field(default=None, ge=1)
    dataset_fingerprint: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    status: ValidationStatus
    is_valid: bool
    errors: list[ValidationIssue] = Field(default_factory=list)
    warnings: list[ValidationIssue] = Field(default_factory=list)
    summary: ValidationSummary

    @model_validator(mode="after")
    def consistent_result(self) -> WorkflowValidationResult:
        if any(issue.severity != ValidationSeverity.ERROR for issue in self.errors):
            raise ValueError("errors must contain only error-severity issues.")
        if any(issue.severity != ValidationSeverity.WARNING for issue in self.warnings):
            raise ValueError("warnings must contain only warning-severity issues.")
        if self.summary.error_count != len(self.errors) or self.summary.warning_count != len(self.warnings):
            raise ValueError("Validation summary counts must match issues.")
        if self.status == ValidationStatus.VALID:
            if self.errors or not self.is_valid:
                raise ValueError("Valid result cannot contain errors or is_valid=false.")
        elif self.status == ValidationStatus.INVALID:
            if not self.errors or self.is_valid:
                raise ValueError("Invalid result requires errors and is_valid=false.")
        elif self.status in {ValidationStatus.INCOMPLETE, ValidationStatus.PENDING}:
            if self.is_valid:
                raise ValueError("Incomplete or pending result cannot be executable-valid.")
        return self
