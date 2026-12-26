import json
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import dataset_service, dataset_upload_service, dataset_profiling_service
from app.tools.dataset import get_dataset_quality

client = TestClient(app)


@pytest.fixture
def isolated_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(dataset_service, "DATASET_DIR", tmp_path)
    monkeypatch.setattr(dataset_upload_service, "DATASET_DIR", tmp_path)
    return tmp_path


def profiling_frame():
    return pd.DataFrame({
        "number": [1.0, 2.0, np.inf, 1.0, np.nan],
        "category": ["A", "B", "A", "A", None],
        "when": pd.to_datetime(["2025-01-01", "2025-01-02", "2025-01-03", "2025-01-01", "2025-01-05"]),
        "flag": [True, False, True, True, False],
        "all_null": [None] * 5,
    })


def test_profile_types_quality_and_independent_statistics(isolated_storage):
    path = isolated_storage / "profile.xlsx"
    profiling_frame().to_excel(path, index=False)
    profile = dataset_profiling_service.get_dataset_profile("profile.xlsx")
    overview, quality = profile["overview"], profile["quality"]
    assert overview["total_rows"] == 5 and overview["total_columns"] == 5
    assert "number" in overview["numeric_columns"] and "flag" in overview["boolean_columns"]
    assert "category" in overview["categorical_columns"] and "when" in overview["datetime_columns"]
    assert quality["total_missing_values"] == 7
    assert quality["duplicate_rows"] == 1
    assert quality["complete_rows"] + quality["incomplete_rows"] == 5
    assert quality["entirely_missing_columns"] == ["all_null"]
    assert quality["non_finite_values_per_column"]["number"] == 1
    number = next(item for item in profile["column_profiles"] if item["name"] == "number")
    assert number["min"] == 1.0 and number["max"] == 2.0
    assert number["non_finite_count"] == 1
    stats = profile["statistics"]["number"]
    finite = np.array([1.0, 2.0, 1.0])
    assert stats["sum"] == float(finite.sum())
    assert stats["variance"] == pytest.approx(float(finite.var(ddof=0)))
    assert stats["standard_deviation"] == pytest.approx(float(finite.std(ddof=0)))
    assert stats["q1"] == 1.0 and stats["q3"] == 1.5
    json.dumps(profile, allow_nan=False)


def test_profile_frequency_bounded_and_quality_tool_compatible(isolated_storage):
    df = pd.DataFrame({"category": [f"item-{i}" for i in range(30)], "value": range(30)})
    df.to_csv(isolated_storage / "high.csv", index=False)
    profile = dataset_profiling_service.get_dataset_profile("high.csv")
    category = next(item for item in profile["column_profiles"] if item["name"] == "category")
    assert len(category["most_frequent_values"]) <= 10
    quality = get_dataset_quality.invoke({"filename": "high.csv"})
    assert quality["total_rows"] == 30


def test_profile_single_row_and_without_numeric_columns(isolated_storage):
    pd.DataFrame({"name": ["only"]}).to_csv(isolated_storage / "single.csv", index=False)
    profile = dataset_profiling_service.get_dataset_profile("single.csv")
    assert profile["overview"]["numeric_columns"] == []
    assert profile["statistics"] == {}
    assert profile["quality"]["complete_rows"] == 1


def test_profile_all_endpoints_and_openapi():
    paths = ["/profile", "/quality", "/statistics", "/columns/profile"]
    responses = [client.get(f"/api/v1/datasets/sales.csv{path}") for path in paths]
    assert all(response.status_code == 200 for response in responses)
    schema = client.get("/openapi.json").json()["paths"]
    assert all(f"/api/v1/datasets/{{filename}}{path}" in schema for path in paths)


@pytest.mark.parametrize("filename", ["broken.csv", "broken.xlsx"])
def test_corrupted_profile_and_safe_error(filename, isolated_storage):
    (isolated_storage / filename).write_bytes(b"\xff\xfe invalid content")
    response = client.get(f"/api/v1/datasets/{filename}/profile")
    assert response.status_code == 400
    assert "/Users/" not in response.text and "Traceback" not in response.text


def test_symlink_and_resource_limits(isolated_storage, tmp_path, monkeypatch):
    external = tmp_path.parent / "profile-external.csv"
    external.write_text("a\n1\n")
    (isolated_storage / "link.csv").symlink_to(external)
    assert client.get("/api/v1/datasets/link.csv/profile").status_code in {400, 404}
    monkeypatch.setattr(dataset_service, "MAX_DATASET_ROWS", 1)
    pd.DataFrame({"a": [1, 2]}).to_csv(isolated_storage / "large.csv", index=False)
    assert client.get("/api/v1/datasets/large.csv/profile").status_code == 400


@pytest.mark.parametrize("extension", ["csv", "xlsx"])
def test_end_to_end_upload_management_and_profiling(extension, isolated_storage):
    frame = profiling_frame().drop(columns=["all_null"])
    if extension == "csv":
        content = frame.to_csv(index=False).encode()
        media = "text/csv"
    else:
        stream = BytesIO(); frame.to_excel(stream, index=False); content = stream.getvalue()
        media = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    upload = client.post("/api/v1/datasets/upload", files={"file": (f"e2e.{extension}", content, media)})
    assert upload.status_code == 201
    filename = upload.json()["data"]["filename"]
    list_data = client.get("/api/v1/datasets").json()["data"]
    detail = client.get(f"/api/v1/datasets/{filename}").json()["data"]
    preview = client.get(f"/api/v1/datasets/{filename}/preview?rows=20").json()["data"]
    columns = client.get(f"/api/v1/datasets/{filename}/columns").json()["data"]
    profile = client.get(f"/api/v1/datasets/{filename}/profile").json()["data"]
    quality = client.get(f"/api/v1/datasets/{filename}/quality").json()["data"]
    statistics = client.get(f"/api/v1/datasets/{filename}/statistics").json()["data"]
    column_profiles = client.get(f"/api/v1/datasets/{filename}/columns/profile").json()["data"]
    assert filename in [item["filename"] for item in list_data]
    assert (detail["rows"], detail["columns"], detail["format"]) == (5, 4, extension)
    assert preview["total_rows"] == profile["overview"]["total_rows"] == 5
    assert columns["total_columns"] == profile["overview"]["total_columns"] == len(column_profiles)
    assert quality["total_missing_values"] == profile["quality"]["total_missing_values"]
    assert "number" in statistics["statistics"]
    assert [item["name"] for item in columns["columns"]] == profile["overview"]["column_names"]
    assert (isolated_storage / filename).read_bytes() == content
