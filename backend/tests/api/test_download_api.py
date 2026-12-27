import os
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.services import dataset_service


client = TestClient(app)


def test_csv_download_headers_and_exact_bytes():
    path = Path(__file__).parents[2] / "storage/datasets/original/sales.csv"
    response = client.get("/api/v1/downloads/datasets/sales.csv")
    assert response.status_code == 200
    assert response.content == path.read_bytes()
    assert response.headers["content-type"].startswith("text/csv")
    assert "attachment" in response.headers["content-disposition"]
    assert "sales.csv" in response.headers["content-disposition"]
    assert response.headers["content-length"] == str(path.stat().st_size)
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["cache-control"] == "private, no-store"


def test_xlsx_download_headers_and_exact_bytes():
    path = Path(__file__).parents[2] / "storage/datasets/original/sales.xlsx"
    response = client.get("/api/v1/downloads/datasets/sales.xlsx")
    assert response.status_code == 200
    assert response.content == path.read_bytes()
    assert response.headers["content-type"].startswith("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    assert "attachment" in response.headers["content-disposition"]


def test_download_rejects_invalid_names_and_missing_files():
    cases = ["missing.csv", "../sales.csv", "/etc/passwd", "sales.txt", "sales.csv%2f..%2fsecret"]
    for filename in cases:
        response = client.get(f"/api/v1/downloads/datasets/{filename}")
        assert response.status_code in {400, 404, 422}
        assert "filesystem" not in response.text.lower()


def test_download_rejects_directory_and_symlink(tmp_path, monkeypatch):
    storage = tmp_path / "original"
    storage.mkdir()
    (storage / "folder.csv").mkdir()
    external = tmp_path / "outside.csv"
    external.write_bytes(b"outside")
    os.symlink(external, storage / "linked.csv")
    monkeypatch.setattr(dataset_service, "DATASET_DIR", storage)
    assert client.get("/api/v1/downloads/datasets/folder.csv").status_code == 404
    assert client.get("/api/v1/downloads/datasets/linked.csv").status_code == 400


def test_download_does_not_create_files_and_openapi_contract():
    before = set((Path(__file__).parents[2] / "storage/datasets/original").iterdir())
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert "/api/v1/downloads/datasets/{filename}" in response.json()["paths"]
    assert set((Path(__file__).parents[2] / "storage/datasets/original").iterdir()) == before
