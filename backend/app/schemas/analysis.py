from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.common import SuccessResponse


AnalysisOperationName = Literal[
    "descriptive_statistics", "aggregate_dataset", "group_by_analysis",
    "create_calculated_column", "correlation_analysis", "trend_analysis",
    "detect_outliers", "ranking_analysis", "frequency_analysis",
    "pivot_table_analysis",
]


class AnalysisOperation(BaseModel):
    operation: AnalysisOperationName
    parameters: dict[str, Any] = Field(default_factory=dict)
    result_name: str | None = Field(default=None, min_length=1, max_length=80)


class AnalysisPreviewRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    preprocessing: list[dict[str, Any]] = Field(default_factory=list, max_length=20)
    operations: list[AnalysisOperation] = Field(min_length=1, max_length=20)
    preview_rows: int = Field(default=10, ge=1, le=20)


class AnalysisPreview(BaseModel):
    filename: str
    original_summary: dict[str, Any]
    working_summary: dict[str, Any]
    preprocessing_history: list[dict[str, Any]]
    analysis_history: list[dict[str, Any]]
    named_results: dict[str, Any]
    result_metadata: dict[str, Any]
    working_preview: list[dict[str, Any]]
    preview_rows: int


class AnalysisPreviewResponse(SuccessResponse[AnalysisPreview]):
    message: str = "Analysis preview generated successfully"
