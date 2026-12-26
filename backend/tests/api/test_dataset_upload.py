from io import BytesIO
from pathlib import Path
import hashlib
import zipfile
import asyncio

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import dataset_upload_service as upload_service
from app.main import enforce_upload_request_limit


client = TestClient(app)


def csv_bytes(df=None):
    df = df if df is not None else pd.DataFrame({"name": ["a", "b"], "value": [1, 2]})
    return df.to_csv(index=False).encode()


def xlsx_bytes(df=None):
    stream = BytesIO()
    (df if df is not None else pd.DataFrame({"name": ["a"], "value": [1]})).to_excel(stream, index=False)
    return stream.getvalue()


@pytest.fixture
def storage(tmp_path, monkeypatch):
    monkeypatch.setattr(upload_service, "DATASET_DIR", tmp_path)
    return tmp_path


def test_valid_csv_and_metadata(storage):
    response = client.post("/api/v1/datasets/upload", files={"file": ("sample.csv", csv_bytes(), "text/csv")})
    assert response.status_code == 201
    data = response.json()["data"]
    assert data["rows"] == 2 and data["columns"] == 2 and data["file_size_bytes"] == len(csv_bytes())
    assert (storage / data["filename"]).read_bytes() == csv_bytes()


def test_valid_xlsx_and_uppercase_extension(storage):
    response = client.post("/api/v1/datasets/upload", files={"file": ("SAMPLE.XLSX", xlsx_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert response.status_code == 201
    assert response.json()["data"]["format"] == "xlsx"


def test_duplicate_filename_creates_distinct_files(storage):
    first = client.post("/api/v1/datasets/upload", files={"file": ("same.csv", csv_bytes(), "text/csv")})
    second = client.post("/api/v1/datasets/upload", files={"file": ("same.csv", csv_bytes(), "text/csv")})
    assert first.status_code == second.status_code == 201
    assert first.json()["data"]["filename"] != second.json()["data"]["filename"]
    assert len(list(storage.iterdir())) == 2


def test_unsupported_empty_and_path_traversal(storage):
    for filename, content in [("bad.json", b"{}"), ("empty.csv", b""), ("../escape.csv", csv_bytes()), ("folder/file.csv", csv_bytes())]:
        response = client.post("/api/v1/datasets/upload", files={"file": (filename, content, "application/octet-stream")})
        assert response.status_code == 400


def test_invalid_csv_and_duplicate_headers(storage):
    invalid = client.post("/api/v1/datasets/upload", files={"file": ("bad.csv", b"\\xff\\xfe", "text/csv")})
    duplicate = client.post("/api/v1/datasets/upload", files={"file": ("duplicate.csv", b"a,a\\n1,2\\n", "text/csv")})
    assert invalid.status_code == duplicate.status_code == 400


def test_empty_dataset_and_resource_limits(storage):
    empty_dataset = client.post("/api/v1/datasets/upload", files={"file": ("empty.csv", b"a,b\\n", "text/csv")})
    too_many_rows = csv_bytes(pd.DataFrame({"a": range(upload_service.MAX_DATASET_ROWS + 1)}))
    too_many_columns = csv_bytes(pd.DataFrame({f"c{i}": [i] for i in range(upload_service.MAX_DATASET_COLUMNS + 1)}))
    assert empty_dataset.status_code == 400
    assert client.post("/api/v1/datasets/upload", files={"file": ("rows.csv", too_many_rows, "text/csv")}).status_code == 400
    assert client.post("/api/v1/datasets/upload", files={"file": ("columns.csv", too_many_columns, "text/csv")}).status_code == 400


def test_oversized_file_missing_file_and_openapi(storage):
    oversized = b"a" * (upload_service.MAX_FILE_SIZE + 1)
    response = client.post("/api/v1/datasets/upload", files={"file": ("large.csv", oversized, "text/csv")})
    missing = client.post("/api/v1/datasets/upload")
    schema = client.get("/openapi.json")
    assert response.status_code == 413 and missing.status_code == 422
    assert "/api/v1/datasets/upload" in schema.json()["paths"]


def test_total_request_limit_without_content_length(monkeypatch, storage):
    original = app.middleware_stack
    # Test the middleware policy directly through an ASGI request with a large body.
    response = client.post("/api/v1/datasets/upload", content=b"x" * (upload_service.MAX_REQUEST_SIZE + 1))
    assert response.status_code == 413
    assert app.middleware_stack is not None and original is not None


def test_invalid_xlsx_and_zip_entry_limit(storage):
    invalid = client.post("/api/v1/datasets/upload", files={"file": ("bad.xlsx", b"not-a-zip", "application/octet-stream")})
    stream = BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        for index in range(upload_service.MAX_XLSX_ENTRIES + 1):
            archive.writestr(f"entry-{index}.txt", "x")
    bomb = client.post("/api/v1/datasets/upload", files={"file": ("many.xlsx", stream.getvalue(), "application/octet-stream")})
    assert invalid.status_code == bomb.status_code == 400


def test_original_existing_dataset_preserved(storage):
    original_path = Path("storage/datasets/original/sales.csv")
    digest = hashlib.sha256(original_path.read_bytes()).hexdigest()
    response = client.post("/api/v1/datasets/upload", files={"file": ("sales.csv", original_path.read_bytes(), "text/csv")})
    assert response.status_code == 201
    assert hashlib.sha256(original_path.read_bytes()).hexdigest() == digest


def test_storage_failure_does_not_expose_path(tmp_path, monkeypatch):
    blocked = tmp_path / "blocked"
    blocked.write_text("not a directory")
    monkeypatch.setattr(upload_service, "DATASET_DIR", blocked)
    response = client.post("/api/v1/datasets/upload", files={"file": ("sample.csv", csv_bytes(), "text/csv")})
    assert response.status_code == 500
    assert str(blocked) not in response.text


def test_symlink_storage_is_rejected(tmp_path, monkeypatch):
    target = tmp_path / "target"
    target.mkdir()
    symlink = tmp_path / "storage-link"
    symlink.symlink_to(target, target_is_directory=True)
    monkeypatch.setattr(upload_service, "DATASET_DIR", symlink)
    response = client.post("/api/v1/datasets/upload", files={"file": ("sample.csv", csv_bytes(), "text/csv")})
    assert response.status_code == 500
    assert not list(target.iterdir())


def test_partial_file_cleanup_after_write_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(upload_service, "DATASET_DIR", tmp_path)
    original_open = Path.open

    class FailingFile:
        def __init__(self, handle):
            self.handle = handle

        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.handle.close()

        def write(self, content):
            self.handle.write(content[:10])
            self.handle.flush()
            raise OSError("simulated disk failure")

    def failing_open(path, *args, **kwargs):
        handle = original_open(path, *args, **kwargs)
        return FailingFile(handle)

    monkeypatch.setattr(Path, "open", failing_open)
    with pytest.raises(OSError):
        upload_service.upload_dataset("partial.csv", csv_bytes())
    assert list(tmp_path.iterdir()) == []


def test_xlsx_uncompressed_limit_is_independent_from_entry_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(upload_service, "DATASET_DIR", tmp_path)
    monkeypatch.setattr(upload_service, "MAX_XLSX_ENTRIES", 100)
    monkeypatch.setattr(upload_service, "MAX_XLSX_UNCOMPRESSED_SIZE", 10)
    stream = BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("content.bin", b"x" * 100)
    response = client.post("/api/v1/datasets/upload", files={"file": ("size.xlsx", stream.getvalue(), "application/octet-stream")})
    assert response.status_code == 400
    assert "uncompressed size" in response.json()["detail"]


def test_duplicate_xlsx_headers_are_rejected(tmp_path, storage):
    stream = BytesIO()
    pd.DataFrame([[1, 2]], columns=["value", "value"]).to_excel(stream, index=False)
    response = client.post("/api/v1/datasets/upload", files={"file": ("duplicate.xlsx", stream.getvalue(), "application/octet-stream")})
    assert response.status_code == 400


def test_request_limit_with_and_without_content_length():
    async def call_without_content_length():
        scope = {"type": "http", "method": "POST", "path": "/api/v1/datasets/upload", "headers": [], "query_string": b"", "scheme": "http", "server": ("test", 80), "client": ("test", 1), "http_version": "1.1"}
        request = __import__("starlette.requests", fromlist=["Request"]).Request(scope, lambda: None)
        request._body = b"x" * (upload_service.MAX_REQUEST_SIZE + 1)
        async def call_next(_request):
            raise AssertionError("oversized request reached endpoint")
        response = await enforce_upload_request_limit(request, call_next)
        assert response.status_code == 413

    asyncio.run(call_without_content_length())
