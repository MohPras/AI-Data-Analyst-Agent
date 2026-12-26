
from pathlib import Path

import pandas as pd


# Backend directory
BACKEND_DIR = Path(__file__).resolve().parents[2]

# Dataset storage
DATASET_DIR = BACKEND_DIR / "storage" / "datasets" / "original"

SUPPORTED_FORMATS = {".csv", ".xlsx"}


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

    if Path(filename).name != filename:
        raise ValueError("Nama dataset tidak valid.")

    path = (DATASET_DIR / filename).resolve()

    if path.parent != DATASET_DIR.resolve():
        raise ValueError("Akses dataset tidak diizinkan.")

    if path.suffix.lower() not in SUPPORTED_FORMATS:
        raise ValueError("Format dataset tidak didukung.")

    if not path.is_file():
        raise FileNotFoundError(
            f"Dataset '{filename}' tidak ditemukan."
        )

    return path


def load_dataset(filename: str) -> pd.DataFrame:
    """Membaca dataset CSV atau Excel."""

    path = get_dataset_path(filename)

    if path.suffix.lower() == ".csv":
        return pd.read_csv(path)

    if path.suffix.lower() == ".xlsx":
        return pd.read_excel(path, engine="openpyxl")

    raise ValueError("Format dataset tidak didukung.")
