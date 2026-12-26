# Dataset Upload API

## Endpoint

`POST /api/v1/datasets/upload`

Request menggunakan `multipart/form-data` dengan field `file`. Format yang
didukung adalah `.csv` dan `.xlsx`.

Response sukses menggunakan `DatasetUploadResponse` dengan metadata filename
tersimpan, original filename, format, ukuran file, rows, columns, column names,
data types, dan timestamp upload.

## Status Codes

- `201`: dataset berhasil disimpan.
- `400`: filename, format, content, header, ZIP, atau resource limit tidak valid.
- `413`: file atau total request melewati limit.
- `422`: field multipart `file` tidak tersedia.
- `500`: storage failure.

## Validation dan Security

- CSV/XLSX only.
- Filename tidak boleh kosong, mengandung path separator, control character,
  atau path traversal.
- File dibuat dengan exclusive creation dan tidak menimpa file existing.
- Upload file maksimal 20 MiB.
- Total request upload maksimal 21 MiB untuk memperhitungkan multipart overhead,
  termasuk request tanpa `Content-Length`.
- XLSX dibatasi maksimal 10.000 ZIP entries dan 100 MiB uncompressed content.
- Maksimal 1.000.000 rows dan 200 columns.
- Duplicate CSV/XLSX headers ditolak sebelum hasil parsing diterima.
- Storage directory symlink ditolak.
- File parsial dihapus jika write gagal setelah file dibuat.
- Internal filesystem path tidak dikembalikan pada error response.

File disimpan pada `backend/storage/datasets/original/` dengan UUID-based
filename. Dataset original yang sudah ada tidak diubah.

## Testing Results

- Dedicated dataset upload tests: **16 passed**.
- Seluruh API tests: **42 passed**.
- Combined API, Analysis, dan Visualization non-PNG tests: **152 passed**.
- Preprocessing, dataset, dan statistical standalone regression: passed.
- `pip check`: passed.
- `compileall app`: passed.
- Original dataset SHA-256 tetap identik.

## Deferred Security Improvements

Parsing timeout, granular memory quota, dan compression-ratio policy XLSX
ditunda ke Phase 5 — Agent Control & Security. Implementasi ini belum
diklaim production-ready security.
