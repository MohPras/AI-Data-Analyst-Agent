# Frontend–Backend Integration: Datasets

Halaman `frontend/app/(dashboard)/datasets/page.tsx` kini memakai FastAPI
melalui centralized client `frontend/lib/api/client.ts` dan dataset methods
di `frontend/lib/api/datasets.ts`.

Base URL dikonfigurasi melalui `NEXT_PUBLIC_API_BASE_URL` pada `.env.local`.
Endpoint yang terhubung:

- `GET /datasets`
- `POST /datasets/upload`
- `GET /datasets/{filename}`
- `GET /datasets/{filename}/preview`
- `GET /datasets/{filename}/columns`
- `GET /datasets/{filename}/profile`

Upload menggunakan `FormData`, validasi CSV/XLSX dan batas 20 MiB, tanpa fake
progress. List memakai server-side pagination. Detail page menampilkan detail,
preview, profile, statistical summary, dan data quality visualizations dari
response backend actual. Error backend ditampilkan
sebagai pesan aman tanpa stack trace atau filesystem path.

Validasi lokal:

- ESLint: passed.
- TypeScript: passed.
- Production build: blocked pada environment karena `next/font` tidak dapat
  mengakses Google Fonts; bukan error dari integration code.

Manual testing membutuhkan FastAPI pada `127.0.0.1:8000` dan frontend pada
`localhost:3000`. Manual browser validation production mode berhasil 21/21.

## AI Assistant Integration

Halaman AI Workflow kini menggunakan centralized `agentApi` untuk memanggil
`POST /api/v1/agent/chat`. Dataset selector mengambil stored filename dari
Dataset Management API dan mengirimkannya sebagai `dataset_filename`; seluruh
dataset tidak pernah dikirim dari browser. Chat history hanya berada di React
state selama halaman aktif.

Assistant response, actual tool metadata, loading state, duplicate-submit
prevention, Enter/Shift+Enter behavior, dan sanitized request ID error telah
diintegrasikan. Workflow canvas, approve, run/stop, dan execution logs tetap
diberi label demo dan tidak terhubung ke Agent Chat sebagai workflow executor.

Validasi: `npx eslint .` dan `npx tsc --noEmit` passed. Browser/live frontend
Production browser validation telah dilakukan; status **Completed**. Production build
masih memiliki blocker environment sebelumnya berupa fetch Inter dari Google
Fonts.

## File Download Integration

Dataset List dan Dataset Detail kini memakai `datasetApi.download(filename)`
untuk memanggil `GET /downloads/datasets/{stored_filename}`. Response diproses
sebagai Blob, filename diambil dari `Content-Disposition` bila tersedia, object
URL dibersihkan setelah klik download, dan duplicate download dicegah selama
request berlangsung. Error standardized menampilkan pesan aman dan Request ID
bila tersedia.

Manual checklist: jalankan FastAPI dan frontend, buka `/datasets`, download CSV
dan XLSX dari list, buka detail dataset dan download dari tombol detail, lalu
verifikasi isi file dan filename. Uji dataset tidak ditemukan serta backend
offline untuk memastikan error state aman. Processed dataset download belum
diimplementasikan.

## Dataset Detail Visualization

Full profile response menjadi sumber tunggal untuk statistical summary kolom
numerik, completeness, duplicate percentage, missing-values bar chart, dan
donut chart distribusi tipe data. Column profiling menyediakan detail
expandable untuk ringkasan numerik dan top categorical frequencies.

Tidak ada statistik atau chart data yang di-hardcode maupun dihitung ulang di
frontend. Dataset tanpa kolom numerik menampilkan empty state, nilai null
ditampilkan aman, dan horizontal scrolling dibatasi pada container tabel.

Validasi tambahan: `npx eslint .` dan `npx tsc --noEmit` passed. `npm run
build` tetap blocked karena environment tidak dapat mengambil Inter dari Google
Fonts melalui `next/font`.

## Processing API Client Readiness

Typed clients `preprocessingApi`, `analysisApi`, dan `visualizationApi` serta
TypeScript contracts tetap tersedia untuk integrasi workflow di masa depan.
Manual Processing Preview UI pada Dataset Detail telah dihapus karena Dataset
Detail berfokus pada management dan exploration, bukan manual data processing.
User-facing processing akan dimulai ketika AI Workflow Planner, Validator,
Approval, dan Executor tersedia.

ESLint dan TypeScript passed. Turbopack build terblokir restriction environment
saat memproses CSS React Flow, tetapi `npx next build --webpack` berhasil.
Browser validation terbaru belum dilakukan.
