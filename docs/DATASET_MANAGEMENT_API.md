# Dataset Management API

Shared `dataset_service` menyediakan metadata, detail, preview, dan column
information dari original dataset storage.

Endpoints: `GET /api/v1/datasets`, `GET /api/v1/datasets/{filename}`,
`GET /api/v1/datasets/{filename}/preview`, `GET /api/v1/datasets/{filename}/columns`,
dan existing `POST /api/v1/datasets/upload`.

List menggunakan deterministic filename pagination tanpa membaca isi dataset.
Preview dibatasi 1–20 rows, detail memakai modification time UTC, dan columns
mempertahankan urutan original. Missing/non-finite preview values menjadi JSON
`null`.

Status code: `200`, `400`, `404`, `422`, dan `500` sesuai jenis hasil/error.
Security mencakup filename/path traversal validation, symlink protection,
format validation, dan original dataset protection. Delete/update endpoint,
global error architecture, dan profiling API belum tersedia.

Testing aktual: dataset management tests **12 passed**; API, analysis, dan
visualization non-PNG suite **164 passed**. Regression standalone dataset,
preprocessing, dan statistical tools juga berhasil.

Coverage mencakup valid CSV/XLSX, corrupted content, empty storage, pagination
boundaries, sorting, unsupported/directory/symlink exclusion, metadata,
JSON-safe preview, resource limits, OpenAPI, LangChain compatibility, dan
temporary-storage upload-to-detail/preview/columns workflows.
