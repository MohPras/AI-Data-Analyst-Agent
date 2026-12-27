import hashlib
from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import dataset_service, dataset_upload_service


client = TestClient(app)


@pytest.mark.parametrize("extension", ["csv", "xlsx"])
def test_upload_and_download_e2e(tmp_path: Path, monkeypatch, extension: str):
    storage = tmp_path / "original"
    storage.mkdir()
    monkeypatch.setattr(dataset_service, "DATASET_DIR", storage)
    monkeypatch.setattr(dataset_upload_service, "DATASET_DIR", storage)
    frame = pd.DataFrame({"product": ["A", "B"], "quantity": [2, 3], "price": [10.0, 20.0]})
    stream = BytesIO()
    filename = f"download_e2e.{extension}"
    if extension == "csv":
        frame.to_csv(stream, index=False)
    else:
        frame.to_excel(stream, index=False, engine="openpyxl")
    uploaded_bytes = stream.getvalue()
    upload = client.post("/api/v1/datasets/upload", files={"file": (filename, uploaded_bytes, "application/octet-stream")})
    assert upload.status_code == 201
    stored = upload.json()["data"]["filename"]
    assert client.get("/api/v1/datasets").status_code == 200
    assert client.get(f"/api/v1/datasets/{stored}").status_code == 200
    assert client.get(f"/api/v1/datasets/{stored}/profile").status_code == 200
    before = hashlib.sha256((storage / stored).read_bytes()).hexdigest()
    downloaded = client.get(f"/api/v1/downloads/datasets/{stored}")
    assert downloaded.status_code == 200
    assert downloaded.content == uploaded_bytes
    assert hashlib.sha256(downloaded.content).hexdigest() == before
    assert not list((tmp_path / "processed").glob("*") if (tmp_path / "processed").exists() else [])
