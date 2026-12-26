import pandas as pd
from app.services.dataset_service import load_dataset
import re
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

BACKEND_DIR = Path(__file__).resolve().parents[2]

PROCESSED_DATASET_DIR = (
    BACKEND_DIR
    / "storage"
    / "datasets"
    / "processed"
)

SUPPORTED_OUTPUT_FORMATS = {
    ".csv",
    ".xlsx"
}


def create_working_copy(filename: str) -> pd.DataFrame:
    """Membuat salinan dataset untuk proses preprocessing."""
    df = load_dataset(filename)

    return df.copy(deep=True)


def validate_columns(
    df: pd.DataFrame,
    columns: list[str]
) -> None:
    """Memastikan seluruh kolom tersedia dalam dataset."""
    missing_columns = [
        column
        for column in columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Kolom tidak ditemukan: {missing_columns}"
        )


def get_data_summary(df: pd.DataFrame) -> dict:
    """Menghasilkan ringkasan kondisi dataset."""
    return {
        "total_rows": int(df.shape[0]),
        "total_columns": int(df.shape[1]),
        "total_missing_values": int(
            df.isna().sum().sum()
        ),
        "missing_values_per_column": {
            str(column): int(count)
            for column, count in df.isna().sum().items()
        },
        "duplicate_rows": int(df.duplicated().sum()),
        "data_types": {
            str(column): str(dtype)
            for column, dtype in df.dtypes.items()
        }
    }


def handle_missing_values(
    df: pd.DataFrame,
    columns: list[str],
    strategy: str,
    fill_value: str | int | float | None = None
) -> pd.DataFrame:
    """Menangani missing values berdasarkan strategi."""

    if not columns:
        raise ValueError("Kolom tidak boleh kosong.")

    validate_columns(df, columns)

    supported_strategies = {
        "drop",
        "mean",
        "median",
        "mode",
        "constant",
        "ffill",
        "bfill"
    }

    if strategy not in supported_strategies:
        raise ValueError(
            f"Strategi '{strategy}' tidak didukung."
        )

    result = df.copy(deep=True)

    if strategy == "drop":
        return result.dropna(
            subset=columns
        ).reset_index(drop=True)

    if strategy == "constant" and fill_value is None:
        raise ValueError(
            "fill_value wajib diisi untuk strategi constant."
        )

    for column in columns:

        if not result[column].isna().any():
            continue

        if strategy in {"mean", "median"}:

            if not pd.api.types.is_numeric_dtype(
                result[column]
            ):
                raise ValueError(
                    f"Kolom '{column}' harus numerik "
                    f"untuk strategi {strategy}."
                )

            if strategy == "mean":
                value = result[column].mean()
            else:
                value = result[column].median()

            if pd.isna(value):
                raise ValueError(
                    f"Kolom '{column}' tidak memiliki "
                    "nilai valid untuk dihitung."
                )

            result[column] = result[column].fillna(value)

        elif strategy == "mode":

            modes = result[column].mode()

            if modes.empty:
                raise ValueError(
                    f"Mode kolom '{column}' tidak ditemukan."
                )

            result[column] = result[column].fillna(
                modes.iloc[0]
            )

        elif strategy == "constant":

            result[column] = result[column].fillna(
                fill_value
            )

        elif strategy == "ffill":

            result[column] = result[column].ffill()

        elif strategy == "bfill":

            result[column] = result[column].bfill()

    return result


def remove_duplicates(
    df: pd.DataFrame,
    columns: list[str] | None = None,
    keep: str = "first"
) -> pd.DataFrame:
    """Menghapus baris duplikat dari dataset."""

    supported_strategies = {
        "first",
        "last",
        "all"
    }

    if keep not in supported_strategies:
        raise ValueError(
            f"Strategi '{keep}' tidak didukung."
        )

    if columns is not None:

        if not columns:
            raise ValueError(
                "Kolom tidak boleh kosong."
            )

        validate_columns(df, columns)

    result = df.copy(deep=True)

    keep_value = False if keep == "all" else keep

    result = result.drop_duplicates(
        subset=columns,
        keep=keep_value
    )

    return result.reset_index(drop=True)


def convert_data_type(
    df: pd.DataFrame,
    column: str,
    target_type: str,
    errors: str = "raise",
    date_format: str | None = None
) -> pd.DataFrame:
    """Mengubah tipe data pada kolom dataset."""

    validate_columns(df, [column])

    supported_types = {
        "integer",
        "float",
        "string",
        "boolean",
        "datetime"
    }

    if target_type not in supported_types:
        raise ValueError(
            f"Tipe data '{target_type}' tidak didukung."
        )

    if errors not in {"raise", "coerce"}:
        raise ValueError(
            f"Error strategy '{errors}' tidak didukung."
        )

    result = df.copy(deep=True)

    series = result[column]

    if target_type in {"integer", "float"}:

        numeric = pd.to_numeric(
            series,
            errors=errors
        )

        invalid = numeric.isin(
            [float("inf"), float("-inf")]
        )

        if target_type == "integer":
            invalid = invalid | (
                numeric.notna() & (numeric % 1 != 0)
            )

        if invalid.any():

            if errors == "raise":
                raise ValueError(
                    f"Kolom '{column}' memiliki "
                    "nilai numerik yang tidak valid "
                    f"untuk tipe {target_type}."
                )

            numeric = numeric.mask(invalid)

        if target_type == "integer":
            result[column] = numeric.astype("Int64")
        else:
            result[column] = numeric.astype("Float64")

    elif target_type == "string":

        result[column] = series.astype("string")

    elif target_type == "boolean":

        boolean_mapping = {
            "true": True,
            "false": False,
            "1": True,
            "0": False,
            "1.0": True,
            "0.0": False,
            "yes": True,
            "no": False,
            "y": True,
            "n": False
        }

        normalized = (
            series.astype("string")
            .str.strip()
            .str.lower()
        )

        converted = normalized.map(boolean_mapping)

        invalid = (
            series.notna() & converted.isna()
        )

        if errors == "raise" and invalid.any():
            raise ValueError(
                f"Kolom '{column}' memiliki "
                "nilai boolean yang tidak valid."
            )

        result[column] = converted.astype("boolean")

    elif target_type == "datetime":

        result[column] = pd.to_datetime(
            series,
            format=date_format,
            errors=errors
        )

    return result


def rename_columns(
    df: pd.DataFrame,
    mapping: dict[str, str]
) -> pd.DataFrame:
    """Mengubah nama kolom dataset."""

    if not mapping:
        raise ValueError(
            "Mapping kolom tidak boleh kosong."
        )

    validate_columns(df, list(mapping.keys()))

    for new_name in mapping.values():

        if not isinstance(new_name, str) or not new_name.strip():
            raise ValueError(
                "Nama kolom baru tidak boleh kosong."
            )

    new_columns = [
        mapping.get(column, column)
        for column in df.columns
    ]

    if len(new_columns) != len(set(new_columns)):
        raise ValueError(
            "Nama kolom tidak boleh duplikat."
        )

    result = df.copy(deep=True)

    return result.rename(columns=mapping)


def select_columns(
    df: pd.DataFrame,
    columns: list[str]
) -> pd.DataFrame:
    """Memilih kolom tertentu dari dataset."""

    if not columns:
        raise ValueError(
            "Kolom tidak boleh kosong."
        )

    validate_columns(df, columns)

    if len(columns) != len(set(columns)):
        raise ValueError(
            "Kolom pilihan tidak boleh duplikat."
        )

    return df.loc[:, columns].copy(deep=True)

def drop_columns(
    df: pd.DataFrame,
    columns: list[str]
) -> pd.DataFrame:
    """Menghapus kolom tertentu dari dataset."""

    if not columns:
        raise ValueError(
            "Kolom tidak boleh kosong."
        )

    validate_columns(df, columns)

    if len(set(columns)) == len(df.columns):
        raise ValueError(
            "Tidak boleh menghapus seluruh kolom."
        )

    result = df.copy(deep=True)

    return result.drop(columns=columns)


def filter_dataset(
    df: pd.DataFrame,
    column: str,
    operator: str,
    value: str | int | float | bool | list | None = None
) -> pd.DataFrame:
    """Memfilter dataset berdasarkan kondisi tertentu."""

    validate_columns(df, [column])

    supported_operators = {
        "eq", "ne", "gt", "gte",
        "lt", "lte", "contains",
        "in", "not_in",
        "is_null", "not_null"
    }

    if operator not in supported_operators:
        raise ValueError(
            f"Operator '{operator}' tidak didukung."
        )

    if operator not in {"is_null", "not_null"}:
        if value is None:
            raise ValueError(
                "Value wajib diisi untuk operator ini."
            )

    series = df[column]

    if operator == "eq":
        mask = series == value

    elif operator == "ne":
        mask = series != value

    elif operator == "gt":
        mask = series > value

    elif operator == "gte":
        mask = series >= value

    elif operator == "lt":
        mask = series < value

    elif operator == "lte":
        mask = series <= value

    elif operator == "contains":

        if not isinstance(value, str):
            raise ValueError(
                "Value untuk contains harus berupa string."
            )

        mask = series.astype("string").str.contains(
            value,
            case=False,
            regex=False,
            na=False
        )

    elif operator in {"in", "not_in"}:

        if not isinstance(value, list) or not value:
            raise ValueError(
                "Value harus berupa list yang tidak kosong."
            )

        mask = series.isin(value)

        if operator == "not_in":
            mask = ~mask

    elif operator == "is_null":
        mask = series.isna()

    elif operator == "not_null":
        mask = series.notna()

    # Missing values tidak dianggap memenuhi
    # kondisi perbandingan biasa.
    if operator not in {"is_null", "not_null"}:
        mask = mask & series.notna()

    return (
        df.loc[mask.fillna(False)]
        .copy(deep=True)
        .reset_index(drop=True)
    )


def sort_dataset(
    df: pd.DataFrame,
    columns: list[str],
    ascending: bool | list[bool] = True,
    na_position: str = "last"
) -> pd.DataFrame:
    """Mengurutkan dataset berdasarkan kolom."""

    if not columns:
        raise ValueError(
            "Kolom tidak boleh kosong."
        )

    validate_columns(df, columns)

    if len(columns) != len(set(columns)):
        raise ValueError(
            "Kolom sorting tidak boleh duplikat."
        )

    if na_position not in {"first", "last"}:
        raise ValueError(
            "na_position harus first atau last."
        )

    if isinstance(ascending, list):

        if len(ascending) != len(columns):
            raise ValueError(
                "Jumlah ascending harus sesuai "
                "dengan jumlah kolom."
            )

        if not all(
            isinstance(item, bool)
            for item in ascending
        ):
            raise ValueError(
                "Ascending harus berupa boolean."
            )

    elif not isinstance(ascending, bool):
        raise ValueError(
            "Ascending harus berupa boolean."
        )

    result = df.copy(deep=True)

    return result.sort_values(
        by=columns,
        ascending=ascending,
        na_position=na_position,
        kind="stable"
    ).reset_index(drop=True)


def save_processed_dataset(
    df: pd.DataFrame,
    filename: str
) -> dict:
    """Menyimpan hasil preprocessing ke file baru."""

    if df.empty:
        raise ValueError(
            "Dataset kosong tidak dapat disimpan."
        )

    if not filename or not filename.strip():
        raise ValueError(
            "Nama file tidak boleh kosong."
        )

    if not re.fullmatch(
        r"[A-Za-z0-9_-]+\.(csv|xlsx)",
        filename,
        flags=re.IGNORECASE
    ):
        raise ValueError(
            "Nama atau format file tidak valid."
        )

    file_path = Path(filename)
    extension = file_path.suffix.lower()

    if extension not in SUPPORTED_OUTPUT_FORMATS:
        raise ValueError(
            "Format output tidak didukung."
        )

    PROCESSED_DATASET_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    output_filename = (
        f"{file_path.stem}_"
        f"{uuid4().hex}"
        f"{extension}"
    )

    output_path = (
        PROCESSED_DATASET_DIR / output_filename
    )

    created = False

    try:

        with output_path.open("xb") as file:

            created = True

            if extension == ".csv":

                df.to_csv(
                    file,
                    index=False,
                    encoding="utf-8"
                )

            elif extension == ".xlsx":

                df.to_excel(
                    file,
                    index=False,
                    engine="openpyxl"
                )

    except Exception:

        if created:
            output_path.unlink(missing_ok=True)

        raise

    return {
        "filename": output_filename,
        "requested_filename": filename,
        "file_path": str(
            output_path.relative_to(BACKEND_DIR)
        ),
        "format": extension.lstrip("."),
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "file_size_bytes": output_path.stat().st_size,
        "created_at": datetime.now(
            timezone.utc
        ).isoformat()
    }
