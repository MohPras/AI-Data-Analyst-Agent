# DataPilot AI — Intelligent AI-Powered Data Analysis & Visual Workflow Platform

> AI-generated workflows for data analysis, visualization, dashboards, and insights.

![Status](https://img.shields.io/badge/Status-Phase%201%20Completed%20(Mock%2FDemo)-green)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-000000?logo=nextdotjs)
![LangChain](https://img.shields.io/badge/LangChain-AI%20Agent-green)
![LangGraph](https://img.shields.io/badge/LangGraph-Orchestration-purple)
![Supabase](https://img.shields.io/badge/Supabase-Database-3ECF8E)

## Deskripsi Proyek

DataPilot AI merupakan aplikasi berbasis AI Agent yang dirancang
untuk membantu pengguna mengolah, menganalisis, dan memvisualisasikan
data melalui percakapan menggunakan bahasa natural.

## Status Pengembangan

DataPilot AI menggabungkan natural language interaction, visual workflow
canvas, dan interactive analytics dashboard. Pengguna memilih dataset dan
memberikan instruksi; AI Agent merencanakan workflow analisis. Backend executor
MVP tersedia untuk trusted isolated callers, sedangkan approval dan eksekusi
user-facing belum terintegrasi.

Frontend redesign Phase 1 tersedia sebagai prototipe Mock/Demo dengan
AI Workflow Canvas, node inspector, AI assistant panel, execution logs,
dataset management, AI-generated dashboard, reports, execution history,
dan settings.

Phase 2 — Foundation (2.1–2.11) telah Completed. Regression non-PNG mencapai
237 passed dan local PNG export 2 passed pada environment pengguna. Phase 3.1–3.11
selesai untuk cakupan MVP dan Phase 3.11 telah Live Verified. Targeted live
testing 6/6, dynamic chart identity regression 1/1, full Live Gemini
regeneration 15/15, dan final backend non-PNG regression 561/561 berhasil.
Phase 3.12.3 Agent & LangGraph Tracing telah Completed & Live Verified. Full
backend non-PNG regression **574/574**, Live Agent Tracing Harness **6/6**, dan
root/child trace persistence serta privacy suppression berhasil diverifikasi.
`LANGSMITH_TRACING=false` tetap default. Phase 3.12.4 — Workflow Lifecycle
Tracing menjadi tahap berikutnya.
Phase 3.7 telah menjalankan workflow secara
sequential melalui existing registry dalam isolated backend integration tests;
production approval dan frontend execution integration belum tersedia.

Pengguna dapat mengunggah dataset dalam format CSV atau Excel,
kemudian memberikan instruksi kepada AI Agent untuk melakukan
analisis statistik, pengolahan data, pembuatan visualisasi,
serta menghasilkan insight dan laporan tanpa perlu menulis kode.

Proyek ini dikembangkan sebagai sarana pembelajaran dan portofolio
AI Engineering yang menggabungkan Agentic AI, Data Analytics,
dan Full-Stack Development.

## Tujuan Proyek

- Mempermudah proses pengolahan dan analisis data.
- Mengotomatisasi analisis data menggunakan AI Agent.
- Menghasilkan visualisasi dan insight berdasarkan data aktual.
- Memungkinkan pengguna melakukan analisis melalui bahasa natural.
- Mempelajari implementasi AI Agent secara bertahap.
- Menghasilkan aplikasi AI yang layak dijadikan portofolio.

## Fitur Utama

Berikut merupakan fitur yang direncanakan dalam pengembangan
DataPilot AI.

| Fitur | Deskripsi |
|---|---|
| Data Management | Mengunggah, melihat, dan mengelola dataset CSV atau Excel. |
| Data Preprocessing | Menangani missing values, duplikasi, tipe data, dan outliers. |
| Data Analysis | Melakukan analisis statistik, agregasi, korelasi, dan tren. |
| Data Visualization | Menghasilkan berbagai jenis grafik interaktif. |
| Conversational AI | Melakukan analisis melalui percakapan dengan AI Agent. |
| AI Insight | Menghasilkan insight dan rekomendasi berdasarkan hasil analisis. |
| Reporting | Membuat dan mengunduh laporan analisis. |
| Agent Memory | Mengingat konteks percakapan dan analisis sebelumnya. |
| Human-in-the-Loop | Meminta persetujuan pengguna sebelum melakukan perubahan data. |
| Advanced Intelligence | Mengintegrasikan RAG, MCP, dan Multi-Agent System. |
| Security & Monitoring | Melindungi data pengguna dan memantau aktivitas agent. |

## Arsitektur Sistem

```mermaid
flowchart TD
    U[Pengguna] --> F[Next.js Frontend]
    F --> B[FastAPI Backend]
    B --> A[AI Agent]

    A --> L[Google Gemini]
    A --> T[Agent Tools]
    A --> M[Memory and State]

    T --> P[Data Processing]
    T --> DA[Data Analysis]
    T --> V[Data Visualization]
    T --> R[Report Generator]

    P --> PN[Pandas dan NumPy]
    DA --> PN
    V --> PL[Plotly]

    B --> D[(Supabase)]
    M --> D

    A -.-> S[LangSmith Monitoring]
```

## Technology Stack

| Kategori | Teknologi |
|---|---|
| Frontend | Next.js, TypeScript |
| Styling | Tailwind CSS |
| UI Components | shadcn/ui |
| Backend | Python, FastAPI |
| AI Framework | LangChain |
| Agent Orchestration | LangGraph |
| Large Language Model | Google Gemini |
| Data Processing | Pandas, NumPy |
| Data Visualization | Plotly |
| Data Validation | Pydantic |
| Database | Supabase PostgreSQL |
| Workspace Mode | Single-user local workspace |
| File Storage | Supabase Storage |
| Vector Database | Supabase pgvector |
| External Integration | MCP |
| Monitoring | LangSmith |
| Testing | Pytest, Playwright |
| Version Control | Git, GitHub |

## Dokumentasi

| Dokumen | Deskripsi |
|---|---|
| [ROADMAP.md](ROADMAP.md) | Tahapan pengembangan dan checklist progress proyek. |
| [REQUIREMENTS.md](docs/REQUIREMENTS.md) | Kebutuhan fungsional dan non-fungsional aplikasi. |
| [USER_FLOW.md](docs/USER_FLOW.md) | Alur interaksi pengguna dengan aplikasi. |
| [UI_DESIGN.md](docs/UI_DESIGN.md) | Design system, layout, dan wireframe aplikasi. |
| [FRONTEND_PROGRESS.md](docs/FRONTEND_PROGRESS.md) | Status implementasi, pengujian, keterbatasan, dan validasi frontend. |

## Catatan historis Phase 1 Mock/Demo

Phase 1 belum terhubung ke FastAPI, database, Supabase, LLM, atau API
eksternal. Upload dataset, analisis, export report, dan persistence masih
berupa simulasi frontend dengan dummy data. Authentication dan user account
management tidak termasuk scope single-user saat ini; dapat ditambahkan
sebagai fitur opsional apabila aplikasi dikembangkan menjadi multi-user.
Chart saat ini menggunakan visualisasi ringan berbasis CSS dan belum
merepresentasikan hasil analisis data aktual.

## Status Pengujian Frontend

- `npx eslint .` — lulus.
- `npx tsc --noEmit` — lulus.
- `npx next build --webpack` — lulus.
- `npm run build` dengan Turbopack — terbatas pada environment karena
  gagal melakukan process binding ke port (`EPERM`) saat memproses CSS.
- HTTP smoke test route utama dan detail — berhasil.

---

**DataPilot AI**

Transforming raw data into meaningful insights through
intelligent AI agents.
## Backend API

Dokumentasi API terpusat tersedia di [docs/API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md), dengan panduan integrasi frontend pada [docs/API_INTEGRATION_GUIDE.md](docs/API_INTEGRATION_GUIDE.md).
## Hybrid Workflow status

Hybrid Workflow Enhancement **Completed**. Frontend acceptance criteria **Passed**.
Phase 3 Readiness **Ready**.

Manual browser testing dikonfirmasi langsung oleh pengguna sebanyak **29/29 passed**.
Dataset Source Integration memiliki evidence sebelumnya **9/9 passed**.
Automated testing sebelumnya mencatat **20 passed, 0 failed, 0 skipped**,
terdiri dari Schema Prediction 9/9 dan Configuration Validation 11/11.
ESLint passed dengan 0 warning, TypeScript passed, dan Webpack production build passed.
Finalisasi dokumentasi ini menggunakan evidence tersebut tanpa menjalankan pengujian tambahan.

- AI Workflow dan Manual Builder memakai shared workflow draft.
- Dataset Source memakai API aktual dan meneruskan konteks ke AI Assistant.
- Node Library expandable memiliki 5 kategori dan 32 workflow operations.
- Drag-and-drop, node connections, dan dynamic Node Configuration Dialog tersedia.
- Single-column dan multi-column selectors memakai metadata serta column type filtering.
- Upstream schema prediction mengikuti edges dan saved parameters.
- Downstream configuration validation menampilkan Valid, Invalid, Incomplete, dan Pending Validation.
- Configuration tersimpan dalam draft state selama workspace aktif.
- Light/dark mode dan responsive workflow canvas telah divalidasi pengguna.
- Backend AI Workflow Planner menghasilkan canonical sequential workflow plan tanpa menjalankan tools.
- Backend Workflow Validator melakukan static validation untuk workflow draft.
- User-facing workflow execution dan production backend approval masih planned;
  backend MVP executor tersedia dengan fail-closed authorization.

Pada saat frontend sign-off kemampuan ini masih direncanakan. Status backend
terkini menambahkan executor MVP pada Phase 3.7, tetapi tidak membuka eksekusi
melalui UI atau API.

- Memory & Persistence.
- Production backend approval enforcement dan user-facing execution integration.
- Runtime checks untuk data-dependent results yang schema-nya belum diketahui.

Phase 3.1–3.11 selesai untuk cakupan MVP implementation. LangGraph routes
existing assistant, planner, dan validator, tetapi belum memanggil executor.
Live Gemini regeneration Phase 3.11 telah diverifikasi 15/15; Phase 3.12 —
Evaluation & Tracing adalah milestone berikutnya. Detail LangGraph ada di
[docs/LANGGRAPH_AGENT_INTEGRATION.md](docs/LANGGRAPH_AGENT_INTEGRATION.md), executor ada di
[docs/WORKFLOW_EXECUTOR.md](docs/WORKFLOW_EXECUTOR.md), dengan state/context di
[docs/WORKFLOW_STATE_CONTEXT.md](docs/WORKFLOW_STATE_CONTEXT.md). Local Live
Gemini routing dan proposal validation dikonfirmasi pengguna **9/9 passed**;
Phase 3.11 final backend non-PNG regression **561 passed** dan full live
regeneration **15/15 passed**. Ini tidak mengaktifkan execution, approval, persistence, atau
frontend integration. Detail: [docs/WORKFLOW_REGENERATION.md](docs/WORKFLOW_REGENERATION.md).
