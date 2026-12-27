# File Download API

## Endpoint

`GET /api/v1/downloads/datasets/{filename}` mengunduh existing original
dataset CSV atau XLSX sebagai binary attachment. Endpoint menggunakan Dataset
Service untuk validasi filename, symlink, storage boundary, regular file, dan
extension. Client tidak pernah memberikan arbitrary filesystem path.

Response headers:

- CSV: `Content-Type: text/csv`
- XLSX: `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`
- `Content-Disposition: attachment; filename="<stored filename>"`
- `Content-Length` dari ukuran file
- `X-Content-Type-Options: nosniff`
- `Cache-Control: private, no-store`

Contoh:

```bash
curl -f -OJ http://127.0.0.1:8000/api/v1/downloads/datasets/sales.csv
curl -f -OJ http://127.0.0.1:8000/api/v1/downloads/datasets/sales.xlsx
```

File dikirim melalui `FileResponse`; endpoint tidak membaca seluruh file ke
memory dan tidak mengubah dataset. Invalid/missing files menghasilkan response
aman `400` atau `404`; raw path dan stack trace tidak dikembalikan.

Processed dataset, analysis result, chart PNG/JSON, report, dan workflow JSON
belum memiliki download endpoint. Semua itu deferred sampai trusted artifact
registry, workflow approval, dan authorization scope tersedia.

## Testing aktual

- Dedicated Download API tests: **5 passed**.
- Dedicated CSV/XLSX download E2E: **2 passed**.
- Full backend non-PNG regression: **222 passed**.
- `pip check`: no broken requirements.
- `compileall app`: passed.
- PNG export tests tidak diulang karena export generation bukan scope tahap ini.
