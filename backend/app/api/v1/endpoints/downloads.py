from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.services.download_service import resolve_original_dataset_download


router = APIRouter(prefix="/downloads", tags=["Downloads"])


@router.get("/datasets/{filename}")
def download_dataset_endpoint(filename: str) -> FileResponse:
    try:
        path, media_type = resolve_original_dataset_download(filename)
        response = FileResponse(
            path=path,
            media_type=media_type,
            filename=path.name,
            content_disposition_type="attachment",
            headers={
                "X-Content-Type-Options": "nosniff",
                "Cache-Control": "private, no-store",
            },
        )
        return response
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Dataset not found.") from exc
    except (ValueError, OSError) as exc:
        raise HTTPException(status_code=400, detail="Invalid dataset download request.") from exc
