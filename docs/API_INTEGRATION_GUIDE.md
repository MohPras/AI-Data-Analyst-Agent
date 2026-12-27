# Frontend API Integration Guide

## Configuration

Set `NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000/api/v1` pada frontend
`.env.local`. Backend CORS default mendukung `http://localhost:3000`.

Frontend existing memakai centralized Fetch client pada
`frontend/lib/api/client.ts` dan dataset methods pada
`frontend/lib/api/datasets.ts`. Jangan meng-hardcode URL pada component.

## Integration contracts

- Dataset page: upload FormData, list pagination, detail, preview, columns, dan profiling sudah terhubung.
- Preprocessing/analysis/visualization preview: planned frontend integration menggunakan request contracts pada detail docs.
- Plotly rendering: gunakan response `charts[].data`, `layout`, dan `config` dari visualization preview.
- Download: request `GET /downloads/datasets/{stored_filename}` sebagai binary attachment; jangan parse sebagai JSON.
- Agent Chat: request `message` dan optional `dataset_filename`; response `data.message` dan bounded tool metadata.

Loading, empty, retry, backend-unavailable, validation, dan error states harus
ditampilkan tanpa mengekspos raw exception. Gunakan `X-Request-ID` untuk
support/debug correlation. Preview APIs tidak menyimpan state antar request.

Contoh upload:

```ts
const body = new FormData();
body.append("file", file);
await fetch(`${baseUrl}/datasets/upload`, { method: "POST", body });
```

Contoh download:

```ts
const response = await fetch(`${baseUrl}/downloads/datasets/${encodeURIComponent(filename)}`);
const blob = await response.blob();
```

Agent Chat live integration membutuhkan backend `.env` dengan `GOOGLE_API_KEY`;
frontend tidak boleh menerima atau menyimpan key tersebut. Conversation memory,
streaming, workflow planner/executor, dan persistence belum tersedia.
