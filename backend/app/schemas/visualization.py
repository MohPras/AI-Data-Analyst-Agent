from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.common import SuccessResponse


VisualizationOperationName = Literal[
    "create_bar_chart", "create_horizontal_bar_chart", "create_line_chart",
    "create_area_chart", "create_pie_chart", "create_donut_chart",
    "create_scatter_plot", "create_histogram", "create_box_plot", "create_heatmap",
    "update_chart_configuration",
]


class VisualizationOperation(BaseModel):
    operation: VisualizationOperationName
    parameters: dict[str, Any] = Field(default_factory=dict)
    chart_name: str | None = Field(default=None, min_length=1, max_length=80)


class VisualizationPreviewRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    preprocessing: list[dict[str, Any]] = Field(default_factory=list, max_length=20)
    analysis: list[dict[str, Any]] = Field(default_factory=list, max_length=20)
    visualizations: list[VisualizationOperation] = Field(min_length=1, max_length=20)
    preview_rows: int = Field(default=10, ge=1, le=20)


class VisualizationPreview(BaseModel):
    filename: str
    original_summary: dict[str, Any]
    working_summary: dict[str, Any]
    operation_history: list[dict[str, Any]]
    charts: list[dict[str, Any]]
    working_preview: list[dict[str, Any]]
    preview_rows: int


class VisualizationPreviewResponse(SuccessResponse[VisualizationPreview]):
    message: str = "Visualization preview generated successfully"
