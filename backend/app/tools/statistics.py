
import numpy as np
from langchain_core.tools import tool


def validate_data(numbers: list[float]) -> None:
    """Memvalidasi data numerik."""
    if not numbers:
        raise ValueError("Data tidak boleh kosong.")

    if not np.all(np.isfinite(numbers)):
        raise ValueError("Data harus berisi angka yang valid.")


@tool
def calculate_mean(numbers: list[float]) -> float:
    """Menghitung rata-rata dari sekumpulan angka."""
    validate_data(numbers)
    return float(np.mean(numbers))


@tool
def calculate_median(numbers: list[float]) -> float:
    """Menghitung nilai tengah dari sekumpulan angka."""
    validate_data(numbers)
    return float(np.median(numbers))


@tool
def calculate_minimum(numbers: list[float]) -> float:
    """Menghitung nilai terkecil dari sekumpulan angka."""
    validate_data(numbers)
    return float(np.min(numbers))


@tool
def calculate_maximum(numbers: list[float]) -> float:
    """Menghitung nilai terbesar dari sekumpulan angka."""
    validate_data(numbers)
    return float(np.max(numbers))


@tool
def calculate_std(numbers: list[float]) -> float:
    """Menghitung standar deviasi populasi dari sekumpulan angka."""
    validate_data(numbers)
    return float(np.std(numbers, ddof=0))


STATISTICAL_TOOLS = [
    calculate_mean,
    calculate_median,
    calculate_minimum,
    calculate_maximum,
    calculate_std,
]

# Statistical Tools pertama untuk DataPilot AI. Ini adalah tahap ketika AI mulai memiliki kemampuan melakukan perhitungan berdasarkan data aktual, bukan hanya menghasilkan jawaban dari LLM.