# DataPilot AI Backend API

## Overview

Backend FastAPI untuk dataset management, profiling, stateless preprocessing,
analysis, visualization preview, original dataset download, dan Agent Chat.
Base URL lokal: `http://127.0.0.1:8000`; versioned API base URL:
`http://127.0.0.1:8000/api/v1`.

Jalankan dari folder `backend` dengan virtual environment project:

```bash
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Swagger UI: `/docs`; ReDoc: `/redoc`; OpenAPI JSON: `/openapi.json`.

## Endpoint inventory

| Method | Path | Fungsi |
|---|---|---|
| GET | `/api/v1/health` | Versioned health check |
| POST | `/api/v1/datasets/upload` | Upload CSV/XLSX, max 20 MiB |
| GET | `/api/v1/datasets` | Dataset metadata dengan pagination |
| GET | `/api/v1/datasets/{filename}` | Dataset detail |
| GET | `/api/v1/datasets/{filename}/preview?rows=5` | Bounded preview, 1–20 rows |
| GET | `/api/v1/datasets/{filename}/columns` | Column metadata |
| GET | `/api/v1/datasets/{filename}/columns/profile` | Column profiling |
| GET | `/api/v1/datasets/{filename}/profile` | Full profiling |
| GET | `/api/v1/datasets/{filename}/quality` | Quality summary |
| GET | `/api/v1/datasets/{filename}/statistics` | Statistical profiling |
| POST | `/api/v1/preprocessing/preview` | Stateless preprocessing preview |
| POST | `/api/v1/analysis/preview` | Stateless analysis preview |
| POST | `/api/v1/visualization/preview` | Stateless Plotly chart preview |
| GET | `/api/v1/downloads/datasets/{filename}` | Original CSV/XLSX binary download |
| POST | `/api/v1/agent/chat` | Existing LangChain Agent Chat |

Legacy non-versioned routes `/` dan `/health` tetap tersedia untuk compatibility.
Detail kontrak ada pada [dataset upload](DATASET_UPLOAD_API.md), [management](DATASET_MANAGEMENT_API.md), [profiling](DATASET_PROFILING_API.md), [preprocessing](DATA_PREPROCESSING_API.md), [analysis](DATA_ANALYSIS_API.md), [visualization](DATA_VISUALIZATION_API.md), [download](FILE_DOWNLOAD_API.md), [Agent Chat](AGENT_CHAT_API.md), dan [error handling](API_ERROR_HANDLING.md).

## Conventions, limits, and errors

JSON success responses memakai `success`, `message`, dan `data`; pagination
menambahkan `pagination`. Upload mendukung `.csv` dan `.xlsx`; preview rows dan
operation limits didokumentasikan pada detail API. Semua preview bersifat
stateless dan tidak mempersist hasil.

Error JSON terstandardisasi: `success: false`, `message`, compatibility field
`detail`, stable `code`, bounded `details`, dan `request_id`. Setiap response
memiliki `X-Request-ID`. Validation umumnya `422`, not found `404`, semantic
request `400`, provider unavailable `503`, timeout `504`, dan unexpected error
`500`. Binary download tetap `FileResponse`, bukan JSON envelope.

## Security and status

Filename/path/symlink validation, bounded previews, safe error sanitization, dan
read-only original dataset handling tersedia. Authentication, multi-user
authorization, workflow approval, persistence, timeout computation, dan
granular memory quota belum tersedia; backend belum production-ready.

## Testing status

Baseline aktual: **233 passed** full backend non-PNG regression, **6 passed**
dedicated error tests, `pip check` passed, dan `compileall app` passed. PNG export
dan live Gemini tidak diulang pada documentation phase.

Final validation terbaru: **237 passed** non-PNG regression. Lihat [final API
testing validation](API_TESTING_VALIDATION.md).
