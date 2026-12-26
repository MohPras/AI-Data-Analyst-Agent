import json
from fastapi.testclient import TestClient
from app.main import app
from app.services import dataset_profiling_service as profiling

client = TestClient(app)

def test_all_profiling_endpoints_and_shapes():
    profile = client.get('/api/v1/datasets/sales.csv/profile')
    quality = client.get('/api/v1/datasets/sales.csv/quality')
    stats = client.get('/api/v1/datasets/sales.csv/statistics')
    columns = client.get('/api/v1/datasets/sales.csv/columns/profile')
    assert all(r.status_code == 200 for r in [profile, quality, stats, columns])
    data = profile.json()['data']
    assert data['overview']['total_rows'] == 10
    assert data['overview']['total_columns'] == 7
    assert data['quality']['total_missing_values'] == 0
    assert len(data['column_profiles']) == 7
    assert 'quantity' in data['statistics']
    json.dumps(profile.json(), allow_nan=False)

def test_profile_quality_definitions():
    result = profiling.get_dataset_quality('sales_dirty.csv')
    assert result['total_missing_values'] > 0
    assert result['missing_percentage'] == result['total_missing_values'] / result['total_cells'] * 100
    assert result['duplicate_rows'] == 2
    assert result['complete_rows'] + result['incomplete_rows'] == result['total_rows']

def test_profile_column_categories_and_frequency_bound():
    columns = profiling.get_column_profiles('sales.csv')
    by_name = {item['name']: item for item in columns}
    assert by_name['quantity']['inferred_category'] == 'numeric'
    assert by_name['product']['inferred_category'] == 'categorical'
    assert len(by_name['product']['most_frequent_values']) <= 10

def test_profile_missing_and_invalid_dataset_errors():
    assert client.get('/api/v1/datasets/missing.csv/profile').status_code == 404
    assert client.get('/api/v1/datasets/../sales.csv/profile').status_code in {400, 404}
