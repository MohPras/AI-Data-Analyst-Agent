
from langchain_core.tools import tool
from app.services import dataset_service
from app.services import dataset_profiling_service


@tool
def list_datasets() -> list[str]:
    """Menampilkan daftar dataset CSV dan Excel yang tersedia."""

    return dataset_service.list_datasets()


@tool
def get_dataset_info(filename: str) -> dict:
    """Menampilkan informasi umum dataset berdasarkan nama file."""

    return dataset_service.get_dataset_info(filename)


@tool
def preview_dataset(filename: str, rows: int = 5) -> list[dict]:
    """Menampilkan beberapa baris pertama dataset. Maksimal 20 baris."""

    if not 1 <= rows <= 20:
        raise ValueError("Jumlah baris harus antara 1 dan 20.")

    return dataset_service.preview_dataset(filename, rows)


@tool
def get_dataset_columns(filename: str) -> list[str]:
    """Menampilkan seluruh nama kolom dalam dataset."""

    return dataset_service.get_dataset_columns(filename)


@tool
def get_dataset_quality(filename: str) -> dict:
    """Memeriksa missing values dan duplicate rows dalam dataset."""
    return dataset_profiling_service.get_dataset_quality(filename)


DATASET_TOOLS = [
    list_datasets,
    get_dataset_info,
    preview_dataset,
    get_dataset_columns,
    get_dataset_quality,
]
