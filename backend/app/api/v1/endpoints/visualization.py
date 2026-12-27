from typing import Any

from fastapi import APIRouter, HTTPException, status

from app.api.v1.endpoints.analysis import _analysis_parameters
from app.api.v1.endpoints.preprocessing import _safe_parameters
from app.schemas.analysis import AnalysisOperation
from app.schemas.preprocessing import PreprocessingOperation
from app.schemas.visualization import VisualizationOperation, VisualizationPreview, VisualizationPreviewRequest, VisualizationPreviewResponse
from app.services.preprocessing_context import PreprocessingContext
from app.tools.analysis import create_analysis_tool_registry
from app.tools.preprocessing import create_preprocessing_tool_registry
from app.tools.visualization import create_visualization_tool_registry


router = APIRouter(prefix="/visualization", tags=["Visualization"])

VISUALIZATION_ALLOWED: dict[str, set[str]] = {
    "create_bar_chart": {"x_column", "y_column", "source_reference", "title", "aggregation", "top_n", "chart_config"},
    "create_horizontal_bar_chart": {"x_column", "y_column", "source_reference", "title", "chart_config"},
    "create_line_chart": {"x_column", "y_column", "source_reference", "title", "chart_config"},
    "create_area_chart": {"x_column", "y_column", "source_reference", "title", "chart_config"},
    "create_pie_chart": {"names_column", "values_column", "source_reference", "title", "chart_config"},
    "create_donut_chart": {"names_column", "values_column", "source_reference", "title", "hole_size", "chart_config"},
    "create_scatter_plot": {"x_column", "y_column", "source_reference", "title", "chart_config"},
    "create_histogram": {"column", "source_reference", "bins", "title", "chart_config"},
    "create_box_plot": {"value_column", "source_reference", "group_column", "title", "chart_config"},
    "create_heatmap": {"mode", "source_reference", "columns", "title", "chart_config"},
    "update_chart_configuration": {"chart_id", "chart_config"},
}


def _visualization_parameters(operation: VisualizationOperation) -> dict[str, Any]:
    params = dict(operation.parameters)
    unexpected = sorted(set(params) - VISUALIZATION_ALLOWED[operation.operation])
    if unexpected:
        raise ValueError(f"Parameter tidak dikenal: {', '.join(unexpected)}.")
    return params


@router.post("/preview", response_model=VisualizationPreviewResponse, status_code=status.HTTP_200_OK)
def visualization_preview_endpoint(request: VisualizationPreviewRequest) -> VisualizationPreviewResponse:
    try:
        context = PreprocessingContext(request.filename)
        original = context.get_summary()
        preprocessing_registry = create_preprocessing_tool_registry(context)
        history: list[dict[str, Any]] = []
        for index, raw in enumerate(request.preprocessing):
            operation = PreprocessingOperation.model_validate(raw)
            before = context.get_summary()
            try:
                preprocessing_registry[operation.operation].invoke(_safe_parameters(operation))
            except (KeyError, TypeError, ValueError, IndexError) as exc:
                raise HTTPException(status_code=400, detail=f"Preprocessing gagal pada index {index}: {operation.operation}.") from exc
            history.append({"operation": operation.operation, "before": before, "after": context.get_summary()})

        analysis_registry = create_analysis_tool_registry(context)
        for index, raw in enumerate(request.analysis):
            operation = AnalysisOperation.model_validate(raw)
            before = context.get_summary()
            try:
                result = analysis_registry[operation.operation].invoke(_analysis_parameters(operation))
                if raw.get("result_name"):
                    context.save_analysis_result(raw["result_name"], context.get_analysis_result(operation.operation))
            except (KeyError, TypeError, ValueError, IndexError) as exc:
                raise HTTPException(status_code=400, detail=f"Analisis gagal pada index {index}: {operation.operation}.") from exc
            history.append({"operation": operation.operation, "before": before, "after": context.get_summary()})

        visualization_registry = create_visualization_tool_registry(context)
        charts: list[dict[str, Any]] = []
        for index, operation in enumerate(request.visualizations):
            params = _visualization_parameters(operation)
            try:
                result = visualization_registry[operation.operation].invoke(params)
                if operation.operation == "update_chart_configuration":
                    chart_id = params["chart_id"]
                else:
                    chart_id = result["chart_id"]
                    source_reference = params.get("source_reference")
                    if source_reference:
                        source_artifact = context.get_chart_artifact(chart_id)
                        source_artifact["metadata"]["source_reference"] = source_reference
                        context.update_chart_artifact(chart_id, source_artifact)
                    if operation.chart_name:
                        named_artifact = context.get_chart_artifact(chart_id)
                        named_artifact["chart_name"] = operation.chart_name
                        context.update_chart_artifact(chart_id, named_artifact)
                artifact = context.get_chart_artifact(chart_id)
            except (KeyError, TypeError, ValueError, IndexError) as exc:
                raise HTTPException(status_code=400, detail=f"Visualisasi gagal pada index {index}: {operation.operation}.") from exc
            charts.append(artifact)
            history.append({"operation": operation.operation, "chart_id": chart_id})

        frame = context.get_dataframe().head(request.preview_rows).astype(object)
        frame = frame.where(frame.notna(), None)
        return VisualizationPreviewResponse(data=VisualizationPreview(
            filename=request.filename, original_summary=original, working_summary=context.get_summary(),
            operation_history=history, charts=charts, working_preview=frame.to_dict(orient="records"),
            preview_rows=len(frame),
        ))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Dataset not found.") from exc
    except HTTPException:
        raise
    except (ValueError, TypeError, OSError) as exc:
        raise HTTPException(status_code=400, detail="Invalid visualization request.") from exc
