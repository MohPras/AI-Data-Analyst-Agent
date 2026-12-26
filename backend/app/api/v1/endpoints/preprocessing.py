from typing import Any

from fastapi import APIRouter, HTTPException, status

from app.schemas.preprocessing import (
    PreprocessingOperation,
    PreprocessingPreview,
    PreprocessingPreviewRequest,
    PreprocessingPreviewResponse,
)
from app.services.preprocessing_context import PreprocessingContext
from app.tools.preprocessing import create_preprocessing_tool_registry


router = APIRouter(prefix="/preprocessing", tags=["Preprocessing"])


def _safe_parameters(operation: PreprocessingOperation) -> dict[str, Any]:
    params = dict(operation.parameters)
    name = operation.operation
    required: dict[str, tuple[str, ...]] = {
        "handle_missing_values": ("columns", "strategy"),
        "remove_duplicates": (),
        "convert_data_type": ("column", "target_type"),
        "rename_columns": ("mapping",),
        "select_columns": ("columns",),
        "drop_columns": ("columns",),
        "filter_dataset": ("column", "operator"),
        "sort_dataset": ("columns",),
    }
    missing = [key for key in required[name] if key not in params]
    if missing:
        raise ValueError(f"Parameter operasi tidak lengkap: {', '.join(missing)}.")
    return params


@router.post(
    "/preview",
    response_model=PreprocessingPreviewResponse,
    status_code=status.HTTP_200_OK,
)
def preprocessing_preview_endpoint(
    request: PreprocessingPreviewRequest,
) -> PreprocessingPreviewResponse:
    try:
        context = PreprocessingContext(request.filename)
        registry = create_preprocessing_tool_registry(context)
        for index, operation in enumerate(request.operations):
            try:
                registry[operation.operation].invoke(_safe_parameters(operation))
            except (KeyError, TypeError, ValueError, IndexError) as exc:
                raise HTTPException(
                    status_code=400,
                    detail=f"Operasi preprocessing gagal pada index {index}: {operation.operation}.",
                ) from exc

        dataframe = context.get_dataframe()
        summary_before = context.get_history()[0]["before"] if context.get_history() else context.get_summary()
        summary_after = context.get_summary()
        records = dataframe.head(request.preview_rows).to_dict(orient="records")
        result = PreprocessingPreview(
            filename=request.filename,
            original_summary=summary_before,
            processed_summary=summary_after,
            rows_before=summary_before["total_rows"],
            rows_after=summary_after["total_rows"],
            columns_before=summary_before["total_columns"],
            columns_after=summary_after["total_columns"],
            missing_values_before=summary_before["total_missing_values"],
            missing_values_after=summary_after["total_missing_values"],
            duplicate_rows_before=summary_before["duplicate_rows"],
            duplicate_rows_after=summary_after["duplicate_rows"],
            column_names=[str(column) for column in dataframe.columns],
            data_types={str(column): str(dtype) for column, dtype in dataframe.dtypes.items()},
            operation_history=context.get_history(),
            total_processed_rows=len(dataframe),
            preview_rows=len(records),
            records=records,
        )
        return PreprocessingPreviewResponse(data=result)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Dataset not found.") from exc
    except HTTPException:
        raise
    except (ValueError, OSError, TypeError) as exc:
        raise HTTPException(status_code=400, detail="Invalid preprocessing request.") from exc
