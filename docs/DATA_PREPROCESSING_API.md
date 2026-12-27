# Data Preprocessing API

## Status

Stateless preview tersedia pada `POST /api/v1/preprocessing/preview`.
Endpoint ini membuat `PreprocessingContext` baru untuk setiap request, menjalankan
operasi secara berurutan, mengembalikan bounded preview, lalu membuang working copy.
Original dataset tidak ditulis dan preview tidak membuat processed file.

## Request

```json
{
  "filename": "sales_dirty.csv",
  "preview_rows": 10,
  "operations": [
    {"operation": "remove_duplicates", "parameters": {}},
    {"operation": "handle_missing_values", "parameters": {"columns": ["quantity"], "strategy": "median"}},
    {"operation": "sort_dataset", "parameters": {"columns": ["date"], "ascending": true}}
  ]
}
```

Supported operations are `handle_missing_values`, `remove_duplicates`,
`convert_data_type`, `rename_columns`, `select_columns`, `drop_columns`,
`filter_dataset`, and `sort_dataset`. Parameter validation and business rules
remain in the existing preprocessing service. Maximum operations per request is
20 and preview rows are limited to 1–20.

## Response

The response contains original and processed summaries, row/column counts,
missing and duplicate counts before/after, final column names and data types,
operation history, total processed rows, and at most `preview_rows` records.
Responses are bounded and do not expose filesystem paths or the full DataFrame.
Unexpected parameter names are rejected at the API boundary before tool
execution, and operation names use an explicit Pydantic allowlist.

## Errors and security

- `200`: preview berhasil.
- `400`: invalid filename, parameter, or operation failure.
- `404`: dataset tidak ditemukan.
- `422`: request schema invalid.

Filename and symlink protection are delegated to Dataset Service. No `eval`,
`exec`, arbitrary function lookup, persistent save, or active-agent registration
is used. Parsing timeout and granular memory quota remain deferred security
work. Persistent processed-dataset saving requires a future backend-enforced
workflow approval mechanism and is intentionally not exposed here.

## Testing

Dedicated API tests cover sequential execution, cleaning/filtering/column
operations, bounded preview, invalid/unexpected parameters, missing/path-
traversal datasets, original file integrity, empty result, and no persistent
output: `7 passed`. Full non-PNG backend regression in the project virtual
environment: `184 passed`. API suite: `74 passed`. `pip check` reported no
broken requirements and `compileall app` passed.

Dedicated CSV/XLSX upload-to-preview E2E validation: **2 passed**. The
workflow verified upload, detail, profile, sequential preview, summaries,
operation history, original-file SHA-256 preservation, and no processed output
in isolated storage. API suite: **76 passed**; full backend non-PNG regression:
**186 passed**. No tests were skipped. Existing production storage was not used
by the E2E fixture.
