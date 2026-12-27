from typing import Any

from fastapi import APIRouter, HTTPException, status

from app.api.v1.endpoints.preprocessing import _safe_parameters
from app.schemas.analysis import AnalysisOperation, AnalysisPreview, AnalysisPreviewRequest, AnalysisPreviewResponse
from app.schemas.preprocessing import PreprocessingOperation
from app.services.preprocessing_context import PreprocessingContext
from app.tools.analysis import create_analysis_tool_registry
from app.tools.preprocessing import create_preprocessing_tool_registry


router = APIRouter(prefix="/analysis", tags=["Analysis"])

ANALYSIS_ALLOWED: dict[str, set[str]] = {
    "descriptive_statistics": {"columns", "ddof"},
    "aggregate_dataset": {"aggregations", "ddof"},
    "group_by_analysis": {"group_columns", "aggregations", "dropna", "sort", "ddof"},
    "create_calculated_column": {"new_column", "operation", "left", "right", "overwrite", "decimals"},
    "correlation_analysis": {"columns", "method", "min_periods"},
    "trend_analysis": {"date_column", "value_column", "frequency", "aggregation", "date_format", "include_change"},
    "detect_outliers": {"columns", "method", "iqr_multiplier", "zscore_threshold"},
    "ranking_analysis": {"column", "top_n", "direction", "rank_method", "include_rank"},
    "frequency_analysis": {"column", "dropna", "sort", "ascending", "top_n"},
    "pivot_table_analysis": {"index", "columns", "values", "aggregation", "fill_value", "margins"},
}


def _analysis_parameters(operation: AnalysisOperation) -> dict[str, Any]:
    parameters = dict(operation.parameters)
    unexpected = sorted(set(parameters) - ANALYSIS_ALLOWED[operation.operation])
    if unexpected:
        raise ValueError(f"Parameter tidak dikenal: {', '.join(unexpected)}.")
    return parameters


def _preview_records(value: Any, limit: int = 20) -> Any:
    if isinstance(value, list):
        return value[:limit]
    if isinstance(value, dict):
        return {key: _preview_records(item, limit) for key, item in value.items()}
    return value


@router.post("/preview", response_model=AnalysisPreviewResponse, status_code=status.HTTP_200_OK)
def analysis_preview_endpoint(request: AnalysisPreviewRequest) -> AnalysisPreviewResponse:
    try:
        context = PreprocessingContext(request.filename)
        original = context.get_summary()
        preprocessing_registry = create_preprocessing_tool_registry(context)
        preprocessing_history: list[dict[str, Any]] = []
        for index, raw_operation in enumerate(request.preprocessing):
            operation = PreprocessingOperation.model_validate(raw_operation)
            before = context.get_summary()
            try:
                preprocessing_registry[operation.operation].invoke(_safe_parameters(operation))
            except (KeyError, TypeError, ValueError, IndexError) as exc:
                raise HTTPException(status_code=400, detail=f"Preprocessing gagal pada index {index}: {operation.operation}.") from exc
            preprocessing_history.append({"operation": operation.operation, "before": before, "after": context.get_summary()})

        registry = create_analysis_tool_registry(context)
        named_results: dict[str, Any] = {}
        metadata: dict[str, Any] = {}
        analysis_history: list[dict[str, Any]] = []
        for index, operation in enumerate(request.operations):
            params = _analysis_parameters(operation)
            before = context.get_summary()
            try:
                result = registry[operation.operation].invoke(params)
            except (KeyError, TypeError, ValueError, IndexError) as exc:
                raise HTTPException(status_code=400, detail=f"Analisis gagal pada index {index}: {operation.operation}.") from exc
            if operation.result_name:
                if operation.result_name in named_results:
                    raise HTTPException(status_code=400, detail="Nama hasil analisis duplikat.")
                named_results[operation.result_name] = _preview_records(result.get("result"), 20)
                metadata[operation.result_name] = result.get("metadata", {})
            analysis_history.append({"operation": operation.operation, "result_name": operation.result_name, "before": before, "after": context.get_summary()})

        dataframe = context.get_dataframe()
        records = dataframe.head(request.preview_rows).astype(object).where(dataframe.head(request.preview_rows).notna(), None).to_dict(orient="records")
        return AnalysisPreviewResponse(data=AnalysisPreview(
            filename=request.filename, original_summary=original,
            working_summary=context.get_summary(), preprocessing_history=preprocessing_history,
            analysis_history=analysis_history, named_results=named_results,
            result_metadata=metadata, working_preview=records, preview_rows=len(records),
        ))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Dataset not found.") from exc
    except HTTPException:
        raise
    except (ValueError, TypeError, OSError) as exc:
        raise HTTPException(status_code=400, detail="Invalid analysis request.") from exc
