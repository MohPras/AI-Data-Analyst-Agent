from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi import status

from app.schemas.dataset import (
    DatasetColumns,
    DatasetColumnsResponse,
    DatasetDetail,
    DatasetDetailResponse,
    DatasetListResponse,
    DatasetPreview,
    DatasetPreviewResponse,
    DatasetUploadResponse,
)
from app.services.dataset_service import (
    get_dataset_columns,
    get_dataset_detail,
    list_dataset_metadata,
    preview_dataset,
)
from app.schemas.profiling import DatasetProfileResponse, DatasetQualityResponse, DatasetStatistics, DatasetStatisticsResponse, ColumnProfilesResponse, DatasetProfile, DatasetQuality, ColumnProfile
from app.services.dataset_profiling_service import get_dataset_profile, get_dataset_quality, get_dataset_statistics, get_column_profiles
from app.services.dataset_upload_service import (
    MAX_FILE_SIZE,
    upload_dataset,
    validate_filename,
)


router = APIRouter(
    prefix="/datasets",
    tags=["Datasets"],
)


@router.post(
    "/upload",
    response_model=DatasetUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_dataset_endpoint(
    file: UploadFile = File(...),
) -> DatasetUploadResponse:

    try:
        filename = file.filename or ""

        validate_filename(filename)

        # Read only up to the maximum allowed size + 1 byte
        content = file.file.read(MAX_FILE_SIZE + 1)

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="File size exceeds the 20 MiB limit.",
            )

        metadata = upload_dataset(
            filename=filename,
            content=content,
        )

        return DatasetUploadResponse(
            data=metadata,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except OSError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to store dataset.",
        ) from exc

    finally:
        file.file.close()


@router.get(
    "",
    response_model=DatasetListResponse,
)
def list_datasets_endpoint(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
) -> DatasetListResponse:
    try:
        result = list_dataset_metadata(
            page=page,
            page_size=page_size,
        )

        return DatasetListResponse(
            data=result["data"],
            pagination=result["pagination"],
        )

    except (OSError, ValueError) as exc:
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve datasets.",
        ) from exc


@router.get("/{filename}/preview", response_model=DatasetPreviewResponse)
def preview_dataset_endpoint(filename: str, rows: int = Query(default=5, ge=1, le=20)) -> DatasetPreviewResponse:
    try:
        records = preview_dataset(filename, rows)
        detail = get_dataset_detail(filename)
        return DatasetPreviewResponse(data=DatasetPreview(filename=filename, total_rows=detail["rows"], preview_rows=len(records), column_names=detail["column_names"], records=records))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Dataset not found.") from exc
    except (ValueError, OSError) as exc:
        raise HTTPException(status_code=400, detail="Invalid or unreadable dataset.") from exc


@router.get("/{filename}/profile", response_model=DatasetProfileResponse)
def dataset_profile_endpoint(filename: str) -> DatasetProfileResponse:
    try: return DatasetProfileResponse(data=DatasetProfile(**get_dataset_profile(filename)))
    except FileNotFoundError as exc: raise HTTPException(status_code=404, detail="Dataset not found.") from exc
    except (ValueError, OSError) as exc: raise HTTPException(status_code=400, detail="Invalid or unreadable dataset.") from exc


@router.get("/{filename}/quality", response_model=DatasetQualityResponse)
def dataset_quality_endpoint(filename: str) -> DatasetQualityResponse:
    try: return DatasetQualityResponse(data=DatasetQuality(**get_dataset_quality(filename)))
    except FileNotFoundError as exc: raise HTTPException(status_code=404, detail="Dataset not found.") from exc
    except (ValueError, OSError) as exc: raise HTTPException(status_code=400, detail="Invalid or unreadable dataset.") from exc


@router.get("/{filename}/statistics", response_model=DatasetStatisticsResponse)
def dataset_statistics_endpoint(filename: str) -> DatasetStatisticsResponse:
    try: return DatasetStatisticsResponse(data=DatasetStatistics(statistics=get_dataset_statistics(filename)))
    except FileNotFoundError as exc: raise HTTPException(status_code=404, detail="Dataset not found.") from exc
    except (ValueError, OSError) as exc: raise HTTPException(status_code=400, detail="Invalid or unreadable dataset.") from exc


@router.get("/{filename}/columns/profile", response_model=ColumnProfilesResponse)
def column_profiles_endpoint(filename: str) -> ColumnProfilesResponse:
    try: return ColumnProfilesResponse(data=[ColumnProfile(**item) for item in get_column_profiles(filename)])
    except FileNotFoundError as exc: raise HTTPException(status_code=404, detail="Dataset not found.") from exc
    except (ValueError, OSError) as exc: raise HTTPException(status_code=400, detail="Invalid or unreadable dataset.") from exc


@router.get("/{filename}/columns", response_model=DatasetColumnsResponse)
def dataset_columns_endpoint(filename: str) -> DatasetColumnsResponse:
    try:
        columns = get_dataset_columns(filename)
        detail = get_dataset_detail(filename)
        return DatasetColumnsResponse(data=DatasetColumns(filename=filename, total_columns=len(columns), columns=[{"name": name, "data_type": detail["data_types"][name]} for name in columns]))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Dataset not found.") from exc
    except (ValueError, OSError) as exc:
        raise HTTPException(status_code=400, detail="Invalid or unreadable dataset.") from exc


@router.get("/{filename}", response_model=DatasetDetailResponse)
def dataset_detail_endpoint(filename: str) -> DatasetDetailResponse:
    try:
        return DatasetDetailResponse(data=DatasetDetail(**get_dataset_detail(filename)))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Dataset not found.") from exc
    except (ValueError, OSError) as exc:
        raise HTTPException(status_code=400, detail="Invalid or unreadable dataset.") from exc
