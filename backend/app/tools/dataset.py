
import json

from langchain_core.tools import tool
from app.services import dataset_service


@tool
def list_datasets() -> list[str]:
    """Menampilkan daftar dataset CSV dan Excel yang tersedia."""

    return dataset_service.list_datasets()


@tool
def get_dataset_info(filename: str) -> dict:
    """Menampilkan informasi umum dataset berdasarkan nama file."""

    df = dataset_service.load_dataset(filename)

    return {
        "filename": filename,
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "column_names": df.columns.tolist(),
        "data_types": {
            str(column): str(dtype)
            for column, dtype in df.dtypes.items()
        },
    }


@tool
def preview_dataset(filename: str, rows: int = 5) -> list[dict]:
    """Menampilkan beberapa baris pertama dataset. Maksimal 20 baris."""

    if not 1 <= rows <= 20:
        raise ValueError("Jumlah baris harus antara 1 dan 20.")

    df = dataset_service.load_dataset(filename)

    return json.loads(
        df.head(rows).to_json(
            orient="records",
            date_format="iso",
        )
    )


@tool
def get_dataset_columns(filename: str) -> list[str]:
    """Menampilkan seluruh nama kolom dalam dataset."""

    df = dataset_service.load_dataset(filename)

    return df.columns.tolist()


@tool
def get_dataset_quality(filename: str) -> dict:
    """Memeriksa missing values dan duplicate rows dalam dataset."""

    df = dataset_service.load_dataset(filename)

    return {
        "filename": filename,
        "total_rows": int(len(df)),
        "total_missing_values": int(df.isna().sum().sum()),
        "missing_values_per_column": {
            str(column): int(count)
            for column, count in df.isna().sum().items()
        },
        "duplicate_rows": int(df.duplicated().sum()),
    }


DATASET_TOOLS = [
    list_datasets,
    get_dataset_info,
    preview_dataset,
    get_dataset_columns,
    get_dataset_quality,
]
