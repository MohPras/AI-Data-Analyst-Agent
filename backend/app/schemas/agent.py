from typing import Any

from pydantic import BaseModel, Field

from app.schemas.common import SuccessResponse


class AgentChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    dataset_filename: str | None = Field(default=None, max_length=255)


class ToolExecutionMetadata(BaseModel):
    tool_name: str
    status: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class AgentChatResponse(BaseModel):
    message: str
    dataset_filename: str | None = None
    tool_executions: list[ToolExecutionMetadata] = Field(default_factory=list)
    tool_execution_count: int = 0
    execution_duration_ms: int
    request_id: str


class AgentChatResponseEnvelope(SuccessResponse[AgentChatResponse]):
    message: str = "Agent response generated successfully"
