from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.common import PaginatedResponse, SuccessResponse


class DatasetMetadata(BaseModel):
    filename: str = Field(min_length=1)
    original_filename: str = Field(min_length=1)
    format: Literal["csv", "xlsx"]
    file_size_bytes: int = Field(gt=0)
    rows: int = Field(gt=0)
    columns: int = Field(gt=0)
    column_names: list[str]
    data_types: dict[str, str]
    uploaded_at: datetime


class DatasetUploadResponse(SuccessResponse[DatasetMetadata]):
    message: str = "Dataset uploaded successfully"


class DatasetListItem(BaseModel):
    filename: str
    original_filename: str | None = None
    format: Literal["csv", "xlsx"]
    file_size_bytes: int = Field(ge=0)
    modified_at: datetime


class DatasetListResponse(PaginatedResponse[DatasetListItem]):
    message: str = "Datasets retrieved successfully"


class DatasetDetail(BaseModel):
    filename: str
    format: Literal["csv", "xlsx"]
    file_size_bytes: int = Field(ge=0)
    rows: int = Field(ge=0)
    columns: int = Field(ge=0)
    column_names: list[str]
    data_types: dict[str, str]
    modified_at: datetime


class DatasetDetailResponse(SuccessResponse[DatasetDetail]):
    message: str = "Dataset retrieved successfully"


class DatasetPreview(BaseModel):
    filename: str
    total_rows: int = Field(ge=0)
    preview_rows: int = Field(ge=0, le=20)
    column_names: list[str]
    records: list[dict[str, Any]]


class DatasetPreviewResponse(SuccessResponse[DatasetPreview]):
    message: str = "Dataset preview retrieved successfully"


class DatasetColumn(BaseModel):
    name: str
    data_type: str


class DatasetColumns(BaseModel):
    filename: str
    total_columns: int = Field(ge=0)
    columns: list[DatasetColumn]


class DatasetColumnsResponse(SuccessResponse[DatasetColumns]):
    message: str = "Dataset columns retrieved successfully"
