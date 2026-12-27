# Agent Chat API

## Endpoint

`POST /api/v1/agent/chat` menggunakan existing `create_data_analyst_agent`
secara lazy. Startup, health, dan OpenAPI tidak menginisialisasi Gemini. Setiap
request memiliki message state sendiri dan tidak menyimpan conversation memory.

Request:

```json
{"message": "Periksa kualitas dataset.", "dataset_filename": "sales_dirty.csv"}
```

`message` wajib non-empty dan maksimal 8.000 karakter. Dataset context optional,
tetapi jika diberikan harus lolos Dataset Service path validation dan file harus
tersedia. Dataset dikirim sebagai trusted identifier context, bukan seluruh isi
dataset.

Response berisi final assistant message, dataset filename, bounded tool metadata,
tool execution count, execution duration, dan request identifier. Raw LangChain
state, prompt, provider response, secret, reasoning, filesystem path, dan
unbounded tool output tidak dikembalikan.

Active tools tetap hanya 5 Statistical Tools dan 5 Dataset Management Tools.
Preprocessing, analysis mutation, visualization, export, dan persistent save
tools tidak didaftarkan.

## Error handling and limits

`422` schema/message invalid, `400` invalid dataset context, `404` dataset tidak
ditemukan, `503` agent tidak terkonfigurasi/unavailable, `502` provider failure,
dan `504` timeout. Response dibatasi 20.000 karakter. Timeout hard cancellation,
recursion limit tambahan, dan persistent conversation memory belum tersedia.

Prompt instructions saja bukan pengganti prompt-injection protection pada level
tool dan backend. API belum production-ready security.

## Offline testing

Dedicated offline Agent API tests: **5 passed**. Full backend non-PNG regression:
**227 passed**. `pip check` dan `compileall app` passed. Tests menggunakan fake
agent boundary dan tidak memanggil Gemini.

## Manual live Gemini validation

Manual Live Gemini Validation telah dikonfirmasi berhasil dijalankan pengguna
melalui Swagger UI: General Chat, Statistical Tool Calling, Dataset Discovery,
Dataset Quality, dan Dataset Context — semuanya **Passed**.

Hasil ini adalah validasi manual live, terpisah dari automated offline tests.
Untuk mengulang, jalankan server dengan existing
`.env` yang berisi `GOOGLE_API_KEY`, lalu gunakan Swagger UI atau curl:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/agent/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"Hitung rata-rata dari 10, 20, 30, 40, dan 50."}'
```

Jangan menaruh API key pada request atau source code. Scenario manual lain:
general capability, list datasets, quality `sales_dirty.csv`, dan explanation
dataset context. Status live validation: **Passed berdasarkan konfirmasi pengguna**.

Remaining limitations: conversation masih stateless; conversation memory,
streaming, workflow planner/executor, persistence, dan production security belum
tersedia.
