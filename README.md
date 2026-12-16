# DataPilot AI

> Intelligent Conversational Data Analyst Agent

![Status](https://img.shields.io/badge/Status-In%20Development-orange)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-000000?logo=nextdotjs)
![LangChain](https://img.shields.io/badge/LangChain-AI%20Agent-green)
![LangGraph](https://img.shields.io/badge/LangGraph-Orchestration-purple)
![Supabase](https://img.shields.io/badge/Supabase-Database-3ECF8E)

## Deskripsi Proyek

DataPilot AI merupakan aplikasi berbasis AI Agent yang dirancang
untuk membantu pengguna mengolah, menganalisis, dan memvisualisasikan
data melalui percakapan menggunakan bahasa natural.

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
| Authentication | Supabase Auth |
| File Storage | Supabase Storage |
| Vector Database | Supabase pgvector |
| External Integration | MCP |
| Monitoring | LangSmith |
| Testing | Pytest, Playwright |
| Version Control | Git, GitHub |

## Roadmap Pengembangan

Proyek ini menggunakan pendekatan Frontend First, yaitu membangun
antarmuka aplikasi terlebih dahulu sebelum mengembangkan backend
dan mengintegrasikan AI Agent.

| Phase | Tahapan | Status |
|---|---|---|
| Phase 0 | Project Planning & Design | Dalam Proses |
| Phase 1 | Frontend Development | Belum Dimulai |
| Phase 2 | Foundation | Belum Dimulai |
| Phase 3 | Memory & State | Belum Dimulai |
| Phase 4 | Advanced Interaction | Belum Dimulai |
| Phase 5 | Agent Control | Belum Dimulai |
| Phase 6 | Advanced Intelligence | Belum Dimulai |
| Phase 7 | Testing & Monitoring | Belum Dimulai |
| Phase 8 | Production | Belum Dimulai |

Detail tahapan pengembangan dan checklist pengerjaan dapat
dilihat pada [ROADMAP.md](ROADMAP.md).

## Struktur Proyek

```text
datapilot-ai/
├── frontend/       # Aplikasi frontend
├── backend/        # Backend API dan AI Agent
├── data/           # Dataset untuk pengujian
├── docs/           # Dokumentasi proyek
│   ├── REQUIREMENTS.md
│   ├── USER_FLOW.md
│   └── UI_DESIGN.md
├── README.md
└── ROADMAP.md
```

Struktur tersebut merupakan rancangan awal dan akan dikembangkan
secara bertahap sesuai kebutuhan setiap phase.

## Dokumentasi

| Dokumen | Deskripsi |
|---|---|
| [ROADMAP.md](ROADMAP.md) | Tahapan pengembangan dan checklist progress proyek. |
| [REQUIREMENTS.md](docs/REQUIREMENTS.md) | Kebutuhan fungsional dan non-fungsional aplikasi. |
| [USER_FLOW.md](docs/USER_FLOW.md) | Alur interaksi pengguna dengan aplikasi. |
| [UI_DESIGN.md](docs/UI_DESIGN.md) | Design system, layout, dan wireframe aplikasi. |

## Instalasi dan Penggunaan

Panduan instalasi, konfigurasi environment, dan cara menjalankan
aplikasi akan ditambahkan setelah tahap implementasi dimulai.

## Status Proyek

Proyek sedang berada pada tahap perencanaan dan desain
(Project Planning & Design).

Seluruh fitur dan arsitektur yang tercantum dalam dokumentasi
ini merupakan rancangan pengembangan dan belum sepenuhnya
diimplementasikan.

---

**DataPilot AI**

Transforming raw data into meaningful insights through
intelligent AI agents.