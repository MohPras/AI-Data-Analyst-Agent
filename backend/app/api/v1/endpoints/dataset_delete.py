from fastapi import APIRouter, HTTPException, status

from app.services.dataset_delete_service import delete_dataset


router = APIRouter(prefix="/datasets", tags=["Datasets"])


@router.delete("/{filename}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dataset_endpoint(filename: str) -> None:
    try:
        delete_dataset(filename)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Dataset not found.") from exc
    except (ValueError, OSError) as exc:
        raise HTTPException(status_code=400, detail="Dataset tidak dapat dihapus.") from exc
