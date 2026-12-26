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
`localhost:3000`. Browser E2E belum dijalankan pada sesi ini.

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
