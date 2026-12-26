from typing import Any
from pydantic import BaseModel
from app.schemas.common import SuccessResponse

class DatasetOverview(BaseModel):
    filename: str; format: str; file_size_bytes: int; total_rows: int; total_columns: int; column_names: list[str]; data_types: dict[str,str]; numeric_columns: list[str]; categorical_columns: list[str]; datetime_columns: list[str]; boolean_columns: list[str]; memory_usage_bytes: int
class DataQualityIssue(BaseModel):
    issue_type: str; severity: str; affected_columns: list[str]; affected_count: int; description: str
class DatasetQuality(BaseModel):
    total_rows: int; total_columns: int; total_cells: int; total_missing_values: int; missing_percentage: float; missing_values_per_column: dict[str,int]; duplicate_rows: int; duplicate_percentage: float; complete_rows: int; incomplete_rows: int; constant_columns: list[str]; entirely_missing_columns: list[str]; non_finite_values_per_column: dict[str,int]; issues: list[DataQualityIssue]
class ColumnProfile(BaseModel):
    name: str; data_type: str; inferred_category: str; total_count: int; non_null_count: int; missing_count: int; missing_percentage: float; unique_count: int; unique_percentage: float; is_constant: bool; is_entirely_missing: bool; min: Any = None; max: Any = None; mean: Any = None; median: Any = None; standard_deviation: Any = None; zero_count: int | None = None; negative_count: int | None = None; non_finite_count: int | None = None; most_frequent_values: list[dict[str,Any]] | None = None; earliest: Any = None; latest: Any = None
class NumericColumnProfile(ColumnProfile): pass
class CategoricalColumnProfile(ColumnProfile): pass
class DatetimeColumnProfile(ColumnProfile): pass
class DatasetStatistics(BaseModel): statistics: dict[str,dict[str,Any]]
class DatasetProfile(BaseModel): overview: DatasetOverview; quality: DatasetQuality; column_profiles: list[ColumnProfile]; statistics: dict[str,dict[str,Any]]
class DatasetProfileResponse(SuccessResponse[DatasetProfile]): message: str = "Dataset profile retrieved successfully"
class DatasetQualityResponse(SuccessResponse[DatasetQuality]): message: str = "Dataset quality retrieved successfully"
class ColumnProfilesResponse(SuccessResponse[list[ColumnProfile]]): message: str = "Column profiles retrieved successfully"
class DatasetStatisticsResponse(SuccessResponse[DatasetStatistics]): message: str = "Dataset statistics retrieved successfully"
