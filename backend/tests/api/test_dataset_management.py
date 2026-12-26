import json
from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import dataset_service, dataset_upload_service


client = TestClient(app)


def test_dataset_list_pagination_and_sorting():
    response = client.get('/api/v1/datasets?page=1&page_size=2')
    assert response.status_code == 200
    payload = response.json()
    assert payload['pagination']['page'] == 1
    assert payload['pagination']['page_size'] == 2
    assert [item['filename'] for item in payload['data']] == sorted(item['filename'] for item in payload['data'])


def test_dataset_list_invalid_query():
    assert client.get('/api/v1/datasets?page=0').status_code == 422
    assert client.get('/api/v1/datasets?page_size=101').status_code == 422


def test_dataset_detail_preview_and_columns():
    detail = client.get('/api/v1/datasets/sales.csv').json()['data']
    preview = client.get('/api/v1/datasets/sales.csv/preview?rows=3').json()['data']
    columns = client.get('/api/v1/datasets/sales.csv/columns').json()['data']
    assert detail['rows'] == 10 and detail['columns'] == 7
    assert preview['total_rows'] == 10 and preview['preview_rows'] == 3
    assert len(columns['columns']) == 7
    json.dumps(preview, allow_nan=False)


def test_preview_bounds_and_not_found():
    assert client.get('/api/v1/datasets/sales.csv/preview?rows=0').status_code == 422
    assert client.get('/api/v1/datasets/sales.csv/preview?rows=21').status_code == 422
    assert client.get('/api/v1/datasets/missing.csv').status_code == 404
    assert client.get('/api/v1/datasets/missing.csv/preview').status_code == 404


def test_path_traversal_is_rejected_without_filesystem_path():
    response = client.get('/api/v1/datasets/..%2Fsales.csv')
    assert response.status_code in {400, 404}
    assert '/Users/' not in response.text


@pytest.fixture
def isolated_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(dataset_service, "DATASET_DIR", tmp_path)
    monkeypatch.setattr(dataset_upload_service, "DATASET_DIR", tmp_path)
    return tmp_path


@pytest.mark.parametrize("filename", ["broken.csv", "broken.xlsx"])
def test_corrupted_dataset_endpoints(filename, isolated_storage):
    (isolated_storage / filename).write_bytes(b"\xff\xfe\x00\x00not a valid dataset")
    assert client.get(f"/api/v1/datasets/{filename}").status_code == 400
    assert client.get(f"/api/v1/datasets/{filename}/preview").status_code == 400
    assert client.get(f"/api/v1/datasets/{filename}/columns").status_code == 400


def test_empty_storage_and_pagination_boundaries(isolated_storage):
    assert client.get('/api/v1/datasets').json()['data'] == []
    assert client.get('/api/v1/datasets').json()['pagination']['total_items'] == 0
    for name in ['a.csv', 'b.csv', 'c.csv', 'd.csv', 'e.csv']:
        (isolated_storage / name).write_bytes(b'a\n1\n')
    assert [item['filename'] for item in client.get('/api/v1/datasets?page=1&page_size=2').json()['data']] == ['a.csv', 'b.csv']
    assert [item['filename'] for item in client.get('/api/v1/datasets?page=2&page_size=2').json()['data']] == ['c.csv', 'd.csv']
    assert [item['filename'] for item in client.get('/api/v1/datasets?page=3&page_size=2').json()['data']] == ['e.csv']
    assert client.get('/api/v1/datasets?page=4&page_size=2').json()['data'] == []


def test_unsupported_directory_and_symlink_excluded(isolated_storage, tmp_path):
    (isolated_storage / 'ignored.txt').write_text('ignored')
    (isolated_storage / 'folder').mkdir()
    target = tmp_path.parent / 'external.csv'
    target.write_text('a\n1\n')
    (isolated_storage / 'link.csv').symlink_to(target)
    names = [item['filename'] for item in client.get('/api/v1/datasets').json()['data']]
    assert names == []
    with pytest.raises(ValueError): dataset_service.get_dataset_path('link.csv')


def test_storage_directory_symlink_rejected(isolated_storage, tmp_path, monkeypatch):
    external = tmp_path / 'external'
    external.mkdir()
    link = tmp_path / 'storage-link'
    link.symlink_to(external, target_is_directory=True)
    monkeypatch.setattr(dataset_service, 'DATASET_DIR', link)
    with pytest.raises(ValueError): dataset_service.get_dataset_path('sales.csv')


@pytest.mark.parametrize('extension', ['csv', 'xlsx'])
def test_upload_to_management_end_to_end(extension, isolated_storage):
    dataframe = pd.DataFrame({'name': ['a', 'b'], 'value': [1, 2]})
    if extension == 'csv':
        content = dataframe.to_csv(index=False).encode()
        media = 'text/csv'
    else:
        stream = BytesIO()
        dataframe.to_excel(stream, index=False)
        content = stream.getvalue()
        media = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    upload = client.post('/api/v1/datasets/upload', files={'file': (f'workflow.{extension}', content, media)})
    assert upload.status_code == 201
    stored = upload.json()['data']['filename']
    listing = client.get('/api/v1/datasets').json()['data']
    detail = client.get(f'/api/v1/datasets/{stored}').json()['data']
    preview = client.get(f'/api/v1/datasets/{stored}/preview?rows=20').json()['data']
    columns = client.get(f'/api/v1/datasets/{stored}/columns').json()['data']
    assert stored in [item['filename'] for item in listing]
    assert (detail['rows'], detail['columns'], detail['format']) == (2, 2, extension)
    assert preview['total_rows'] == 2 and preview['preview_rows'] == 2
    assert [item['name'] for item in columns['columns']] == ['name', 'value']
    assert (isolated_storage / stored).read_bytes() == content
