"""Typed contracts for LangGraph routing and invocation."""

from __future__ import annotations

from enum import Enum
from typing import Any, NotRequired, TypedDict

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.workflow import WorkflowDefinition
from app.workflows.execution_context import WorkflowExecutionContext
from app.workflows.execution_state import WorkflowExecutionState
from app.workflows.regeneration import RegenerationFeedback, RegenerationResult
from app.workflows.validation_types import WorkflowValidationResult


class AgentIntent(str, Enum):
    GENERAL_CONVERSATION = "general_conversation"
    DATASET_INFORMATION = "dataset_information"
    READ_ONLY_ANALYSIS = "read_only_analysis"
    WORKFLOW_GENERATION = "workflow_generation"
    WORKFLOW_MODIFICATION = "workflow_modification"
    WORKFLOW_REGENERATION = "workflow_regeneration"
    WORKFLOW_VALIDATION = "workflow_validation"
    WORKFLOW_EXECUTION = "workflow_execution"
    CLARIFICATION_REQUIRED = "clarification_required"
    UNSUPPORTED_REQUEST = "unsupported_request"


class IntentClassification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    intent: AgentIntent
    reason: str = Field(default="", max_length=1000)
    clarification: str | None = Field(default=None, max_length=2000)


class GraphInvocationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=8000)
    dataset_filename: str | None = Field(default=None, max_length=255)
    existing_workflow: WorkflowDefinition | None = None
    expected_workflow_id: str | None = Field(default=None, max_length=128)
    expected_revision: int | None = Field(default=None, ge=1)
    expected_snapshot_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    regeneration_feedback: list[RegenerationFeedback] = Field(default_factory=list, max_length=20)


class GraphInvocationOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    intent: AgentIntent
    status: str
    message: str
    workflow: WorkflowDefinition | None = None
    validation: WorkflowValidationResult | None = None
    execution_state: WorkflowExecutionState | None = None
    regeneration: RegenerationResult | None = None
    tool_executions: list[dict[str, Any]] = Field(default_factory=list)
    request_id: str


class WorkflowAgentState(TypedDict):
    """Single-invocation graph state; it has no persistence/checkpointer."""

    request: GraphInvocationInput
    request_id: str
    classification: NotRequired[IntentClassification]
    planning_result: NotRequired[Any]
    workflow: NotRequired[WorkflowDefinition | None]
    validation: NotRequired[WorkflowValidationResult | None]
    execution_context: NotRequired[WorkflowExecutionContext | None]
    execution_state: NotRequired[WorkflowExecutionState | None]
    regeneration: NotRequired[RegenerationResult | None]
    status: NotRequired[str]
    message: NotRequired[str]
    tool_executions: NotRequired[list[dict[str, Any]]]
