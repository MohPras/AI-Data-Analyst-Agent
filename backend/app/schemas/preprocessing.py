from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.common import SuccessResponse


OperationName = Literal[
    "handle_missing_values",
    "remove_duplicates",
    "convert_data_type",
    "rename_columns",
    "select_columns",
    "drop_columns",
    "filter_dataset",
    "sort_dataset",
]


class PreprocessingOperation(BaseModel):
    operation: OperationName
    parameters: dict[str, Any] = Field(default_factory=dict)


class PreprocessingPreviewRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    operations: list[PreprocessingOperation] = Field(min_length=1, max_length=20)
    preview_rows: int = Field(default=10, ge=1, le=20)


class PreprocessingPreview(BaseModel):
    filename: str
    original_summary: dict[str, Any]
    processed_summary: dict[str, Any]
    rows_before: int
    rows_after: int
    columns_before: int
    columns_after: int
    missing_values_before: int
    missing_values_after: int
    duplicate_rows_before: int
    duplicate_rows_after: int
    column_names: list[str]
    data_types: dict[str, str]
    operation_history: list[dict[str, Any]]
    total_processed_rows: int
    preview_rows: int
    records: list[dict[str, Any]]


class PreprocessingPreviewResponse(SuccessResponse[PreprocessingPreview]):
    message: str = "Preprocessing preview generated successfully"
