# DataPilot AI — Frontend Progress

## Status

Phase 1 sedang direvisi menjadi **Intelligent AI-Powered Data Analysis & Visual Workflow Platform**. Implementasi frontend redesign menggunakan mock/demo data dan single-user workspace. Backend existing dipertahankan.

## Implemented

- Navigation baru: Overview, AI Workflow, Datasets, Dashboards, Reports, Execution History, Settings.
- AI Workflow page dengan React Flow canvas, sequential nodes, edges, zoom/pan, minimap, fit view, node selection, dan node inspector.
- AI Assistant panel dengan suggested prompts, workflow explanation, dan simulated refinement.
- Workflow toolbar: dataset selector, save, export JSON, approve, run/stop.
- Node status: pending, awaiting, running, success, failed.
- Simulated execution logs dan approval state.
- AI-generated dashboard dengan KPI cards, Plotly revenue chart, insights, dan workflow context.
- `/chat` dan `/workspace` dipertahankan sebagai redirect kompatibilitas menuju `/workflow`.
- Existing dataset, reports, history, settings, theme, dan design system dipertahankan.
- Plotly dimuat client-only untuk menghindari SSR `self is not defined`.

## Dependencies

- `@xyflow/react`
- `plotly.js`
- `react-plotly.js`
- `@types/plotly.js`
- `@types/react-plotly.js`

## Testing

- `npx eslint .` — lulus.
- `npx tsc --noEmit` — lulus.
- `npm run build` — lulus dengan Turbopack setelah Plotly dimuat client-only.
- Smoke test route setelah redesign belum dilakukan pada sesi ini.

## Mock/demo limitations

- Workflow generation, validation, approval enforcement, dan execution masih simulasi frontend.
- Node belum menjalankan backend tools secara nyata.
- Chart, KPI, insight, report, export, persistence, dan execution history memakai data ilustratif.
- Manual node editing hanya visual; branching workflow dan hybrid builder belum tersedia.
- Backend FastAPI, LangChain, LangGraph, dataset service, tools, tests, dan virtual environment tidak diubah.
- Authentication, account management, dan notification system tetap di luar scope single-user.

## Dataset Backend Integration

- Datasets page menggunakan FastAPI Dataset Upload dan Management APIs.
- Centralized typed API client tersedia pada `frontend/lib/api/`.
- Upload CSV/XLSX, server pagination, detail, preview, columns, dan profiling
  terhubung ke backend actual.
- Dataset detail route memakai backend filename sebagai identifier.
- Loading, empty, retry, upload error, success, dan backend unavailable states
  tersedia.
- `npx eslint .`: passed.
- `npx tsc --noEmit`: passed.
- `npm run build`: blocked oleh network fetch Google Fonts pada environment,
  bukan TypeScript atau integration error.
- Browser E2E belum dilakukan.

### Dataset Detail Enhancement

- Dataset detail kini menampilkan `Statistical Summary` berdasarkan field statistik numerik dari full profile backend: count, sum, mean, median, minimum, maximum, standard deviation, variance, Q1, Q3, dan IQR.
- Data Quality menampilkan completeness, duplicate percentage, missing values per column bar chart, serta distribusi tipe data donut chart menggunakan response profiling aktual.
- Column profiling memiliki detail expandable untuk ringkasan numerik dan frekuensi kategori terbatas.
- Tabel diberi horizontal scrolling hanya pada container tabel agar halaman tidak mengalami horizontal overflow.
- Validasi ulang: `npx eslint .` dan `npx tsc --noEmit` passed.
- `npm run build` tetap blocked karena environment tidak dapat mengambil Inter dari Google Fonts (`next/font`); tidak ada error TypeScript pada perubahan ini.

## Next steps

- Implementasikan workflow schema dan validator dengan Pydantic.
- Bangun tool registry serta sequential executor di backend.
- Hubungkan planner ke existing LangChain agent tanpa menjalankan arbitrary code.
- Tambahkan persistence workflow, execution history, dan generated dashboard setelah instruksi berikutnya.

## Workflow Canvas UI Refinement

- Compact square nodes berukuran konsisten dengan category icon, status indicator, tooltip, dan label maksimal dua baris.
- Category colors dibedakan untuk Input, Data Quality, Preprocessing, Analysis, Visualization, dan Output.
- Edge menggunakan smoothstep dan arrow marker dengan warna status yang lebih terlihat.
- Deterministic horizontal auto-layout, drag state, zoom, pan, minimap, fit view, dan Auto Layout control tersedia.
- Node Inspector memuat description, status, input, parameters, output, duration, dan execution logs.
- Validasi: `npx eslint .`, `npx tsc --noEmit`, dan `npm run build` lulus setelah refinement.
