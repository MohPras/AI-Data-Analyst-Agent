from io import BytesIO
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
import csv
import zipfile
from io import StringIO

from app.services.dataset_service import DATASET_DIR, register_original_filename
from app.schemas.dataset import DatasetMetadata

import pandas as pd
from openpyxl import load_workbook


SUPPORTED_FORMATS = {".csv", ".xlsx"}

MAX_FILE_SIZE = 20 * 1024 * 1024
MULTIPART_OVERHEAD_LIMIT = 1 * 1024 * 1024
MAX_REQUEST_SIZE = MAX_FILE_SIZE + MULTIPART_OVERHEAD_LIMIT
MAX_DATASET_ROWS = 1_000_000
MAX_DATASET_COLUMNS = 200
MAX_XLSX_ENTRIES = 10_000
MAX_XLSX_UNCOMPRESSED_SIZE = 100 * 1024 * 1024


def _validate_csv_headers(content: bytes) -> None:
    try:
        text = content.decode("utf-8-sig")
        header = next(csv.reader(StringIO(text)))
    except Exception as exc:
        raise ValueError("Invalid CSV header.") from exc
    if not header or any(not str(item).strip() for item in header):
        raise ValueError("CSV header contains an empty column name.")
    if len(header) != len(set(header)):
        raise ValueError("Dataset contains duplicate column names.")


def _validate_xlsx_archive(content: bytes) -> None:
    try:
        with zipfile.ZipFile(BytesIO(content)) as archive:
            entries = archive.infolist()
            if len(entries) > MAX_XLSX_ENTRIES:
                raise ValueError("XLSX contains too many ZIP entries.")
            total_size = sum(item.file_size for item in entries)
            if total_size > MAX_XLSX_UNCOMPRESSED_SIZE:
                raise ValueError("XLSX uncompressed size exceeds the limit.")
            if any(item.is_dir() is False and (item.external_attr >> 16) & 0o170000 == 0o120000 for item in entries):
                raise ValueError("XLSX contains an unsupported symlink entry.")
    except zipfile.BadZipFile as exc:
        raise ValueError("Invalid XLSX archive.") from exc


def _validate_xlsx_headers(content: bytes) -> None:
    try:
        workbook = load_workbook(BytesIO(content), read_only=True, data_only=True)
        worksheet = workbook.active
        header = [str(value) if value is not None else "" for value in next(worksheet.iter_rows(values_only=True))]
        workbook.close()
    except Exception as exc:
        raise ValueError("Invalid XLSX header.") from exc
    if not header or any(not value.strip() for value in header):
        raise ValueError("XLSX header contains an empty column name.")
    if len(header) != len(set(header)):
        raise ValueError("Dataset contains duplicate column names.")


def validate_filename(filename: str) -> str:
    if not filename or not filename.strip():
        raise ValueError("Filename cannot be empty.")

    if (
        "/" in filename
        or "\\" in filename
        or ":" in filename
        or any(ord(char) < 32 for char in filename)
        or filename in {".", ".."}
    ):
        raise ValueError("Invalid filename.")

    extension = Path(filename).suffix.lower()

    if extension not in SUPPORTED_FORMATS:
        raise ValueError(
            "Unsupported file format. Only CSV and XLSX are allowed."
        )

    return extension


def validate_file_size(content: bytes) -> int:
    file_size = len(content)

    if file_size == 0:
        raise ValueError("Uploaded file is empty.")

    if file_size > MAX_FILE_SIZE:
        raise ValueError("File size exceeds the 20 MiB limit.")

    return file_size


def validate_dataset_content(
    content: bytes,
    extension: str,
) -> pd.DataFrame:

    if extension not in SUPPORTED_FORMATS:
        raise ValueError("Unsupported file format.")

    validate_file_size(content)

    if extension == ".csv":
        _validate_csv_headers(content)
    else:
        _validate_xlsx_archive(content)
        _validate_xlsx_headers(content)

    try:
        if extension == ".csv":
            dataframe = pd.read_csv(
                BytesIO(content),
                encoding="utf-8-sig",
            )

        else:
            dataframe = pd.read_excel(
                BytesIO(content),
                engine="openpyxl",
            )

    except Exception as exc:
        raise ValueError(
            "Invalid or unreadable dataset content."
        ) from exc

    if dataframe.empty:
        raise ValueError("Dataset contains no data.")

    if len(dataframe) > MAX_DATASET_ROWS:
        raise ValueError("Dataset contains too many rows.")
    if len(dataframe.columns) > MAX_DATASET_COLUMNS:
        raise ValueError("Dataset contains too many columns.")

    dataframe.columns = dataframe.columns.map(str)

    if not dataframe.columns.is_unique:
        raise ValueError("Dataset contains duplicate column names.")

    return dataframe


def validate_uploaded_dataset(
    filename: str,
    content: bytes,
) -> pd.DataFrame:

    extension = validate_filename(filename)

    return validate_dataset_content(
        content,
        extension,
    )
    
def generate_unique_filename(filename: str) -> str:
    extension = validate_filename(filename)

    return f"dataset_{uuid4().hex}{extension}"

def upload_dataset(
    filename: str,
    content: bytes,
) -> DatasetMetadata:

    # Validate uploaded dataset
    dataframe = validate_uploaded_dataset(
        filename,
        content,
    )

    extension = validate_filename(filename)

    # Do not follow a symlinked storage directory.
    if DATASET_DIR.is_symlink():
        raise OSError("Dataset storage path is not allowed.")

    # Prepare storage directory
    DATASET_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Generate unique filename
    stored_filename = generate_unique_filename(filename)

    file_path = DATASET_DIR / stored_filename

    # Prepare dataset metadata
    metadata = DatasetMetadata(
        filename=stored_filename,
        original_filename=filename,
        format=extension.lstrip("."),
        file_size_bytes=len(content),
        rows=len(dataframe),
        columns=len(dataframe.columns),
        column_names=dataframe.columns.tolist(),
        data_types={
            column: str(dtype)
            for column, dtype in dataframe.dtypes.items()
        },
        uploaded_at=datetime.now(timezone.utc),
    )

    # Save original file without overwriting
    created = False

    try:
        with file_path.open("xb") as file:
            created = True
            file.write(content)

    except Exception:
        if created:
            file_path.unlink(missing_ok=True)

        raise

    register_original_filename(stored_filename, filename)
    return metadata
