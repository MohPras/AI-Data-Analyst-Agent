# DataPilot AI — Frontend Progress

## Status

Phase 1 frontend telah selesai dalam mode Mock/Demo dan telah divalidasi secara manual oleh pengguna. Phase 2 — Foundation berstatus In Progress, tetapi belum diimplementasikan dalam sesi ini.

## Halaman dan fitur

- Single-user workspace tanpa authentication; aplikasi langsung membuka `/dashboard`.
- Application shell responsive dengan sidebar, header, breadcrumb, dan theme toggle.
- Dashboard overview dengan stat cards, quick actions, activity, dataset, conversation, dan overview chart.
- AI Chat dengan conversation list, dataset selector, suggested prompts, mock response, typing state, stop, copy, regenerate, dan feedback actions.
- Dataset listing, pencarian, upload demo, detail dataset, preview table, metadata, kualitas data, dan delete confirmation.
- Analysis Workspace dengan statistik demo, filter, preprocessing controls, chart selector, insight, dan run analysis feedback.
- Reports listing/detail, search, delete confirmation, preview, dan export simulation.
- History timeline dengan search/filter.
- Settings appearance Light/Dark/System, informasi aplikasi, dan save feedback.
- `/design-system` dipertahankan; `/` mengarahkan ke `/dashboard`.

## Arsitektur

- Mock data terpusat di `frontend/lib/mock-data.ts`.
- Reusable layout components di `frontend/components/layout/`.
- Shared page header, stat card, UI states, dan confirmation dialog di `frontend/components/shared/`.
- Tidak ada backend, database, API key, LLM, authentication, atau user account management production.

## Testing

- `npx eslint .` — lulus.
- `npx tsc --noEmit` — lulus.
- `npm run build` — gagal pada Turbopack karena environment melarang proses binding port (`EPERM` saat memproses CSS).
- `npx next build --webpack` — lulus.
- HTTP smoke test semua route utama dan detail — berhasil; root `307`, route lain `200`.

## Final validation

Validasi manual frontend telah dilakukan dan diterima oleh pengguna.
Phase 1 ditandai **Completed (Mock/Demo)**. Tidak ada source code frontend
yang diubah pada tahap finalisasi dokumentasi ini.

## Keterbatasan dan sisa pekerjaan

- Markdown chat masih berupa mock text dengan formatting visual sederhana; dependency markdown renderer belum diperlukan untuk demo ini.
- Chart menggunakan CSS bars agar ringan; integrasi chart library nyata disiapkan untuk kebutuhan data aktual di phase berikutnya.
- Upload, export, dan persistence masih simulasi frontend.
- Authentication dan user account management berada di luar scope single-user; dapat menjadi fitur opsional multi-user.
- Belum ada integrasi FastAPI, database, Supabase, LangChain, LangGraph, Gemini, atau provider LLM.
- Chart dan hasil analisis masih dummy/CSS-based, bukan hasil kalkulasi dataset aktual.
- Build Turbopack masih memiliki keterbatasan environment: `EPERM` saat proses mencoba melakukan binding port ketika memproses CSS. Build Webpack berhasil.
- Setelah penghapusan authentication, route `/login`, `/register`, `/forgot-password`, dan `/reset-password` mengembalikan `404` sesuai scope baru.
- Tidak ada klaim keamanan authentication karena seluruh flow masih simulasi frontend.

## Checklist validasi manual

- [x] Buka semua route pada desktop.
- [x] Uji sidebar collapsed dan mobile drawer.
- [x] Uji Light, Dark, dan System Mode.
- [x] Uji kirim/stop/copy/regenerate pada AI Chat.
- [x] Uji upload demo, pencarian, detail, dan delete dataset.
- [x] Uji workspace chart selector dan run analysis.
- [x] Uji report delete/export simulation dan settings save.
- [x] Uji keyboard focus dan tidak ada horizontal overflow pada mobile.

## Phase 2 preparation

Phase 2 berstatus **In Progress** pada roadmap. Langkah berikutnya adalah
menyiapkan backend FastAPI, konfigurasi environment, CORS, dan fondasi
AI Agent secara terpisah. Tidak ada implementasi Phase 2 yang termasuk
dalam perubahan finalisasi ini.
