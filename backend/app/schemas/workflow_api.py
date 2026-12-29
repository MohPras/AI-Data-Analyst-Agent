from typing import Any
from pydantic import BaseModel, ConfigDict, Field
from app.schemas.workflow import WorkflowDefinition

class WorkflowSubmitRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    workflow: WorkflowDefinition

class WorkflowGenerateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=1, max_length=8000)
    dataset_filename: str | None = Field(default=None, max_length=255)
    existing_workflow: WorkflowDefinition | None = None
    expected_workflow_id: str | None = None
    expected_revision: int | None = Field(default=None, ge=1)

class WorkflowApprovalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    authority_id: str = Field(default="local-mvp", min_length=1, max_length=128)

class WorkflowExecutionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(ge=1)

class WorkflowAPIResponse(BaseModel):
    success: bool = True
    data: dict[str, Any]
