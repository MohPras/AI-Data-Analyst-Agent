# Data Analysis API

## Endpoint

`POST /api/v1/analysis/preview`

Endpoint ini menjalankan analysis preview secara stateless. Setiap request
membuat `PreprocessingContext` baru, dapat menjalankan preprocessing opsional,
lalu menjalankan analysis operations secara berurutan. Tidak ada result registry
global atau file hasil yang disimpan.

## Request

```json
{
  "filename": "sales.csv",
  "preprocessing": [],
  "operations": [
    {"operation": "create_calculated_column", "parameters": {
      "new_column": "revenue", "operation": "multiply",
      "left": {"type": "column", "value": "quantity"},
      "right": {"type": "column", "value": "price"}
    }},
    {"operation": "group_by_analysis", "result_name": "by_product",
     "parameters": {"group_columns": ["product"], "aggregations": [
       {"column": "revenue", "operation": "sum", "alias": "total_revenue"}
     ]}}
  ],
  "preview_rows": 10
}
```

Supported analysis operations: descriptive statistics, aggregation, group by,
calculated column, correlation, trend, outlier detection, ranking, frequency,
dan pivot table. Operation names menggunakan explicit Pydantic allowlist.
Unexpected parameters ditolak per operation; arbitrary code, `eval`, `exec`,
dan arbitrary function invocation tidak digunakan.

## Response and limits

Response berisi original/working summary, preprocessing history, analysis
history, named result preview, metadata, dan bounded working preview. Maksimum
20 preprocessing operations, 20 analysis operations, dan 20 preview rows per
request. Tabular result preview dibatasi 20 records.

Calculated columns memperbarui working DataFrame request tersebut sehingga dapat
dipakai operation berikutnya. Analysis read-only tidak mengubah dataset.
`result_name` disimpan hanya pada context request dan tidak bocor ke request
berikutnya.

## Errors and security

`200` berarti berhasil, `400` untuk semantic operation failure atau parameter
invalid, `404` untuk dataset tidak ditemukan, dan `422` untuk request schema
invalid. Error tidak mengekspos stack trace atau filesystem path. Dataset asli
tidak diubah dan tidak ada processed dataset maupun persistent analysis result
yang dibuat.

Parsing timeout, computation timeout, granular memory quota, workflow approval,
dan visualization integration masih menjadi pekerjaan berikutnya. API ini
belum diklaim production-ready security.

## Testing aktual

- Dedicated analysis API tests: **13 passed**.
- Dedicated CSV/XLSX analysis E2E: **2 passed**.
- Combined backend non-PNG regression: **201 passed**.
- `pip check`: no broken requirements.
- `compileall app`: passed.
- PNG export tests tidak diulang pada tahap ini.
