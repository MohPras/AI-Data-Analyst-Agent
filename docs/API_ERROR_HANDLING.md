# Centralized API Error Handling

Backend kini memakai centralized handlers untuk `ApplicationError`, Starlette
HTTP errors, Pydantic `RequestValidationError`, dan unexpected exceptions.
Setiap response HTTP (kecuali binary success response) memiliki `X-Request-ID`
dan body standar:

```json
{
  "success": false,
  "message": "Dataset not found.",
  "detail": "Dataset not found.",
  "code": "DATASET_NOT_FOUND",
  "details": [],
  "request_id": "uuid"
}
```

`detail` dipertahankan untuk kompatibilitas endpoint/client lama; field standar
adalah `message`, `code`, `details`, dan `request_id`. Validation details
dibatasi 10 item dan 240 karakter per message. Raw exception, path, stack trace,
secret, prompt, dan provider response tidak dikembalikan.

## Mapping

- `422`: `VALIDATION_ERROR`
- `404`: `FILE_NOT_FOUND` atau endpoint-specific safe message
- `405`: `METHOD_NOT_ALLOWED`
- `413`: `FILE_TOO_LARGE`
- Application errors: stable application code/status
- Unexpected errors: `500 INTERNAL_SERVER_ERROR`

Agent provider failures dipetakan ke safe `503 PROVIDER_UNAVAILABLE`; detail
provider tidak diteruskan. Existing binary `FileResponse` download contract,
CORS, upload-size middleware, dan successful response contracts tetap berjalan.

Request ID dibuat server-side per request dan dipasang pada response header serta
error body. Logging hanya mencatat request ID dan error category; tidak mencatat
request body, API key, dataset records, prompt penuh, atau tool output.

## Testing aktual

- Dedicated error handling tests: **6 passed**.
- Full backend non-PNG regression: **233 passed**.
- Failed: **0**; skipped: **0**.
- `pip check`: passed.
- `compileall app`: passed.

PNG export dan live Gemini tests tidak diulang pada tahap ini. Production-grade
observability, distributed correlation, dan full provider-specific exception
taxonomy masih menjadi limitation.
