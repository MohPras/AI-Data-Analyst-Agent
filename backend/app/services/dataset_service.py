
from pathlib import Path
from datetime import datetime, timezone
import json
import math

import pandas as pd


# Backend directory
BACKEND_DIR = Path(__file__).resolve().parents[2]

# Dataset storage
DATASET_DIR = BACKEND_DIR / "storage" / "datasets" / "original"

SUPPORTED_FORMATS = {".csv", ".xlsx"}
ORIGINAL_FILENAMES: dict[str, str] = {}
MAX_DATASET_ROWS = 1_000_000
MAX_DATASET_COLUMNS = 200


def list_datasets() -> list[str]:
    """Menampilkan daftar dataset yang tersedia."""

    return sorted(
        file.name
        for file in DATASET_DIR.iterdir()
        if file.is_file()
        and not file.is_symlink()
        and file.suffix.lower() in SUPPORTED_FORMATS
    )


def get_dataset_path(filename: str) -> Path:
    """Mendapatkan dan memvalidasi lokasi dataset."""

    if (
        not filename
        or not filename.strip()
        or filename in {".", ".."}
        or "/" in filename
        or "\\" in filename
        or ":" in filename
        or any(ord(char) < 32 for char in filename)
    ):
        raise ValueError("Nama dataset tidak valid.")

    candidate = DATASET_DIR / filename

    if DATASET_DIR.is_symlink() or candidate.is_symlink():
        raise ValueError("Akses dataset tidak diizinkan.")

    path = candidate.resolve()

    if path.parent != DATASET_DIR.resolve():
        raise ValueError("Akses dataset tidak diizinkan.")

    if path.suffix.lower() not in SUPPORTED_FORMATS:
        raise ValueError("Format dataset tidak didukung.")

    if not path.is_file():
        raise FileNotFoundError(
            f"Dataset '{filename}' tidak ditemukan."
        )

    return path


def get_dataset_metadata(filename: str) -> dict:
    """Mendapatkan metadata file tanpa membaca isi dataset."""

    path = get_dataset_path(filename)
    file_stat = path.stat()

    return {
        "filename": filename,
        "original_filename": ORIGINAL_FILENAMES.get(filename, filename),
        "format": path.suffix.lower().lstrip("."),
        "file_size_bytes": file_stat.st_size,
        "modified_at": datetime.fromtimestamp(
            file_stat.st_mtime,
            tz=timezone.utc,
        ),
    }


def register_original_filename(filename: str, original_filename: str) -> None:
    ORIGINAL_FILENAMES[filename] = original_filename


def list_dataset_metadata(
    page: int = 1,
    page_size: int = 10,
) -> dict:
    """Menampilkan daftar metadata dataset dengan pagination."""

    if page < 1:
        raise ValueError("Page must be at least 1.")

    if not 1 <= page_size <= 100:
        raise ValueError("Page size must be between 1 and 100.")

    filenames = list_datasets()
    total_items = len(filenames)
    total_pages = (total_items + page_size - 1) // page_size

    start = (page - 1) * page_size
    end = start + page_size

    datasets = [
        get_dataset_metadata(filename)
        for filename in filenames[start:end]
    ]

    return {
        "data": datasets,
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total_items": total_items,
            "total_pages": total_pages,
        },
    }


def _json_safe(value):
    if value is None or value is pd.NaT:
        return None
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if hasattr(value, "isoformat") and not isinstance(value, str):
        return value.isoformat()
    if hasattr(value, "item"):
        return _json_safe(value.item())
    return value


def get_dataset_info(filename: str) -> dict:
    """Mendapatkan informasi dataset beserta metadata file."""
    dataframe = load_dataset(filename)
    metadata = get_dataset_metadata(filename)
    return {
        **metadata,
        "rows": int(dataframe.shape[0]),
        "columns": int(dataframe.shape[1]),
        "column_names": [str(column) for column in dataframe.columns],
        "data_types": {str(column): str(dtype) for column, dtype in dataframe.dtypes.items()},
    }


def get_dataset_detail(filename: str) -> dict:
    """Mendapatkan detail dataset untuk Dataset Detail API."""
    return get_dataset_info(filename)


def preview_dataset(filename: str, rows: int = 5) -> list[dict]:
    """Mengambil baris awal dataset dalam format JSON-safe."""
    if not 1 <= rows <= 20:
        raise ValueError("Jumlah baris harus antara 1 dan 20.")
    dataframe = load_dataset(filename).head(rows)
    records = dataframe.where(dataframe.notna(), None).to_dict(orient="records")
    return [{str(key): _json_safe(value) for key, value in record.items()} for record in records]


def get_dataset_columns(filename: str) -> list[str]:
    """Mendapatkan nama kolom dataset dalam urutan asli."""
    return [str(column) for column in load_dataset(filename).columns]


def load_dataset(filename: str) -> pd.DataFrame:
    """Membaca dataset CSV atau Excel."""

    path = get_dataset_path(filename)

    if path.suffix.lower() == ".csv":
        try:
            dataframe = pd.read_csv(path)
        except Exception as exc:
            raise ValueError("Dataset content is invalid or unreadable.") from exc
    elif path.suffix.lower() == ".xlsx":
        try:
            dataframe = pd.read_excel(path, engine="openpyxl")
        except Exception as exc:
            raise ValueError("Dataset content is invalid or unreadable.") from exc
    else:
        raise ValueError("Format dataset tidak didukung.")

    if len(dataframe) > MAX_DATASET_ROWS:
        raise ValueError("Dataset contains too many rows.")
    if len(dataframe.columns) > MAX_DATASET_COLUMNS:
        raise ValueError("Dataset contains too many columns.")

    return dataframe
