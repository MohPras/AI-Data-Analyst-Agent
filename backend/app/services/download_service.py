from pathlib import Path

from app.services.dataset_service import get_dataset_path


DOWNLOAD_MIME_TYPES = {
    ".csv": "text/csv",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


def resolve_original_dataset_download(filename: str) -> tuple[Path, str]:
    """Resolve only an existing regular original dataset for download."""
    path = get_dataset_path(filename)
    if path.suffix.lower() not in DOWNLOAD_MIME_TYPES:
        raise ValueError("Format file tidak didukung untuk download.")
    if not path.is_file() or path.is_symlink():
        raise FileNotFoundError("Dataset tidak ditemukan.")
    return path, DOWNLOAD_MIME_TYPES[path.suffix.lower()]
