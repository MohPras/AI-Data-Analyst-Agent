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
    allowed: dict[str, set[str]] = {
        "handle_missing_values": {"columns", "strategy", "fill_value"},
        "remove_duplicates": {"columns", "keep"},
        "convert_data_type": {"column", "target_type", "errors", "date_format"},
        "rename_columns": {"mapping"},
        "select_columns": {"columns"},
        "drop_columns": {"columns"},
        "filter_dataset": {"column", "operator", "value"},
        "sort_dataset": {"columns", "ascending", "na_position"},
    }
    unexpected = sorted(set(params) - allowed[name])
    if unexpected:
        raise ValueError(f"Parameter tidak dikenal: {', '.join(unexpected)}.")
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
    list_parameters = {"columns"}
    for key in list_parameters & set(params):
        if not isinstance(params[key], list) or not all(isinstance(item, str) for item in params[key]):
            raise ValueError(f"Parameter '{key}' harus berupa daftar nama kolom.")
    if name == "rename_columns" and (
        not isinstance(params["mapping"], dict)
        or not all(isinstance(key, str) and isinstance(value, str) for key, value in params["mapping"].items())
    ):
        raise ValueError("Parameter 'mapping' harus berupa object string ke string.")
    if name in {"handle_missing_values", "filter_dataset", "sort_dataset"}:
        if name == "handle_missing_values" and not isinstance(params["strategy"], str):
            raise ValueError("Parameter 'strategy' tidak valid.")
        if name == "filter_dataset" and not isinstance(params["operator"], str):
            raise ValueError("Parameter 'operator' tidak valid.")
        if name == "sort_dataset" and "ascending" in params and not isinstance(params["ascending"], (bool, list)):
            raise ValueError("Parameter 'ascending' tidak valid.")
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
