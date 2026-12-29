# DataPilot AI — Roadmap Pengembangan

## 1. Gambaran Umum

Roadmap ini menjadi panduan pengembangan DataPilot AI secara bertahap, menggunakan pendekatan **Frontend First**. Setiap checklist dicentang setelah pekerjaan selesai dan hasilnya telah diverifikasi.

## 2. Tahapan Pengembangan

| Phase | Tahapan | Status |
|---|---|---|
| 0 | Project Planning & Design | Dalam proses |
| 1 | Frontend Development & Workflow Redesign | In Progress (Mock/Demo) |
| 2 | Foundation | Completed |
| 3 | Workflow Intelligence, Memory & State | In Progress (11/15 milestones; Phase 3.12 has 3/9 completed; MVP Workflow API in progress) |
| 4 | Advanced Interaction | Belum dimulai |
| 5 | Agent Control | Belum dimulai |
| 6 | Advanced Intelligence | Belum dimulai |
| 7 | Testing & Monitoring | Belum dimulai |
| 8 | Production | Belum dimulai |

```mermaid
flowchart TD
    P0[Phase 0 - Planning] --> P1[Phase 1 - Frontend]
    P1 --> P2[Phase 2 - Foundation]
    P2 --> P3[Phase 3 - Memory and State]
    P3 --> P4[Phase 4 - Advanced Interaction]
    P4 --> P5[Phase 5 - Agent Control]
    P5 --> P6[Phase 6 - Advanced Intelligence]
    P6 --> P7[Phase 7 - Testing and Monitoring]
    P7 --> P8[Phase 8 - Production]
```

---

## Phase 0 — Project Planning & Design

**Tujuan:** Menyusun konsep dan dokumentasi sebagai acuan pengembangan.

### Project Definition
- [x] Menentukan tema AI Data Analyst Agent
- [x] Menentukan nama DataPilot AI
- [x] Menentukan deskripsi, tujuan, dan target pengguna
- [x] Menentukan cakupan proyek
- [x] Menentukan fitur MVP dan fitur lanjutan

### System Design
- [x] Menyusun skema fitur
- [x] Menyusun Functional Requirements
- [x] Menyusun User Flow
- [x] Menyusun Agent Workflow awal
- [x] Menyusun System Architecture awal
- [x] Menentukan Technology Stack awal
- [x] Menyusun UI/UX Design dan Wireframe

### Documentation
- [x] Membuat folder proyek
- [x] Membuat README.md awal
- [x] Menyimpan docs/REQUIREMENTS.md
- [x] Menyimpan docs/USER_FLOW.md
- [x] Menyimpan docs/UI_DESIGN.md
- [ ] Menyimpan README.md versi ringkas
- [ ] Menyimpan ROADMAP.md
- [ ] Review konsistensi seluruh dokumentasi
- [ ] Finalisasi Project Blueprint

**Output:** Dokumentasi proyek siap digunakan sebagai acuan implementasi.

- [ ] Phase 0 selesai

---

## Phase 1 — Frontend Development & Workflow Redesign

**Tujuan:** Membangun platform AI-generated workflow untuk analisis data, visualisasi, dashboard, dan report menggunakan dummy data.

**Status:** Frontend redesign menggunakan mock data. Single-user workspace tanpa authentication.

### Phase 1 Redesign Deliverables
- [x] AI Workflow Canvas berbasis React Flow
- [x] AI Assistant panel terintegrasi
- [x] Node inspector dan execution logs
- [x] Mock workflow approval dan execution
- [x] AI-generated dashboard berbasis Plotly
- [x] Workflow, visualization, dan dashboard documentation
- [ ] Final visual validation untuk redesign baru

### 1.1 Project Setup
- [x] Inisialisasi Next.js dengan TypeScript
- [x] Konfigurasi Tailwind CSS
- [x] Setup shadcn/ui dan Lucide React
- [x] Menyusun struktur folder frontend
- [x] Menyiapkan konfigurasi environment

### 1.2 UI/UX dan Layout
- [x] Implementasi design system, warna, dan typography
- [x] Membuat AppShell, header, dan sidebar
- [x] Membuat navigasi dan routing
- [x] Membuat responsive layout
- [x] Implementasi light mode dan dark mode
- [x] Membuat komponen loading, empty, dan error state

### 1.3 Single-user Workspace
- [x] Menetapkan workspace tanpa authentication
- [x] Akses langsung ke dashboard
- [x] Menghapus user account management dari scope Phase 1

### 1.4 Dashboard
- [x] Membuat dashboard overview
- [x] Membuat summary cards
- [x] Menampilkan recent datasets
- [x] Menampilkan recent analysis dan conversations
- [x] Membuat quick actions

### 1.5 AI Chat
- [x] Membuat new conversation
- [x] Membuat chat history dan conversation actions
- [x] Membuat message input dan send button
- [x] Membuat user message dan assistant message
- [x] Membuat file attachment dan dataset selector
- [x] Membuat loading indicator dan Markdown renderer
- [x] Membuat suggested prompts dan dummy response

### 1.6 Dataset Management
- [x] Membuat upload CSV dan Excel UI
- [x] Membuat dataset list, search, filter, dan sort
- [x] Membuat halaman Dataset Detail
- [x] Membuat dataset preview dan pagination
- [x] Menampilkan informasi kolom dan kualitas data
- [x] Membuat simulasi rename dan delete dataset

### 1.7 Analysis Workspace
- [x] Membuat interactive data table
- [x] Membuat statistical summary
- [x] Membuat dummy chart visualization
- [x] Membuat AI insight panel
- [x] Membuat tampilan hasil analisis
- [x] Membuat simulasi approval dialog

### 1.8 Reports, History, dan Settings
- [x] Membuat halaman Reports dan Report Detail
- [x] Membuat simulasi report preview dan export
- [x] Membuat halaman History
- [x] Membuat profile dan application settings

### 1.9 Frontend Testing
- [x] Menguji navigasi seluruh halaman
- [x] Menguji responsive layout dan theme
- [x] Menguji komponen dan form
- [x] Menguji end-to-end dummy workflow
- [x] Memperbaiki bug frontend

**Output:** Prototipe web lengkap dengan simulasi interaksi. Belum menggunakan autentikasi nyata, database, backend, atau LLM.

- [ ] Phase 1 selesai — menunggu validasi redesign workflow dan dashboard

---

## Phase 2 — Foundation

**Tujuan:** Membangun backend dan AI Agent pertama yang mampu mengolah dataset melalui tools.

**Status:** Completed setelah final Foundation Testing & Validation Phase 2.11.

### 2.1 Backend Setup
- [ ] Membuat Python virtual environment
- [ ] Menginstal dependencies dan FastAPI
- [ ] Menyiapkan environment variables
- [ ] Menyusun struktur backend
- [ ] Membuat health check dan konfigurasi CORS

### 2.2 LangChain Foundation
- [ ] Instalasi LangChain dan LangGraph
- [ ] Konfigurasi Google Gemini API
- [ ] Mempelajari Quickstart
- [ ] Mempelajari Models
- [ ] Mempelajari Messages
- [ ] Mempelajari Agents
- [ ] Mempelajari Tools dan Tool Calling
- [ ] Membuat dan menguji agent pertama

### 2.3 Data Management Tools
- [ ] Load CSV
- [ ] Load Excel
- [ ] Dataset information
- [ ] Dataset preview
- [ ] Column information

### 2.4 Data Preprocessing Tools
- [ ] Detect missing values
- [ ] Handle missing values
- [ ] Detect duplicates
- [ ] Remove duplicates
- [ ] Change data type
- [ ] Filter data
- [ ] Sort data
- [ ] Rename column
- [ ] Drop column
- [ ] Detect outliers
- [ ] Menjaga dataset asli dan menggunakan working copy
- [ ] Memvalidasi input tools dan hasil pengolahan

### 2.5 Data Analysis Tools
- [x] 2.7.1 Data Analysis Project Setup
- [x] 2.7.2 Data Analysis Service
- [x] 2.7.3 Descriptive Statistics
- [x] 2.7.4 Aggregation Analysis
- [x] 2.7.5 Group By Analysis
- [x] 2.7.6 Calculated Columns
- [x] 2.7.7 Correlation Analysis
- [x] 2.7.8 Trend Analysis
- [x] 2.7.9 Outlier Detection
- [x] 2.7.10 Ranking Analysis
- [x] 2.7.11 Frequency Analysis
- [x] 2.7.12 Pivot Table Analysis
- [x] 2.7.13 LangChain Analysis Tools
- [x] 2.7.14 Testing & Validation

**Status:** Completed untuk Data Analysis Service dan offline LangChain tool
registry. Final audit menghasilkan 87 passed tests. API integration, Workflow
Executor, dan Data Visualization tetap berada di phase berikutnya.

### 2.8 Data Visualization Tools
- [x] 2.8.1 Data Visualization Project Setup
- [x] 2.8.2 Visualization Service
- [x] 2.8.3 Bar & Horizontal Bar Chart
- [x] 2.8.4 Line & Area Chart
- [x] 2.8.5 Pie & Donut Chart
- [x] 2.8.6 Scatter Plot
- [x] 2.8.7 Histogram
- [x] 2.8.8 Box Plot
- [x] 2.8.9 Heatmap
- [x] 2.8.10 Chart Configuration & Customization
- [x] 2.8.11 Chart Export (JSON)
- [x] 2.8.12 LangChain Visualization Tools
- [x] 2.8.11 Chart Export (PNG; validated on local user environment)
- [x] 2.8.13 Testing & Validation, termasuk Workflow A-F dan local PNG export

**Status:** Completed. PNG export berhasil divalidasi pada environment lokal
pengguna melalui service dan LangChain tool. Dedicated sequential integration
tests untuk Workflow A-E dan coverage Workflow F telah tersedia.

### 2.9 API Development
- [x] 2.9.1 API Architecture & Project Setup
- [x] 2.9.2 Request & Response Schemas
- [ ] 2.9.3 Dataset API
- [ ] 2.9.4 Preprocessing API
- [ ] 2.9.5 Analysis API
- [ ] 2.9.6 Visualization API

**Status 2.9.1:** Completed. Modular routing, `/api/v1` versioning, versioned
health endpoint, existing endpoint compatibility, Swagger/OpenAPI, ReDoc, and
CORS configuration passed 9 API setup tests. Tahap berikutnya adalah validasi
Request & Response Schemas pada 2.9.2.

**Status 2.9.2:** Completed. Request/response schemas, Pydantic validation,
FastAPI response model integration, dan OpenAPI schema validation passed 17
schema tests. Global error handling dan pagination metadata calculation belum
diimplementasikan.

**Status 2.9.3:** Completed. Dataset Upload API dan security validation telah
diaudit. Dedicated upload suite memiliki 16 passed tests, seluruh API suite 42
passed tests, dan combined non-PNG regression 152 passed tests. Parsing timeout,
granular memory quota, dan compression-ratio policy ditunda ke Phase 5 — Agent
Control & Security. Tahap 2.9.4 belum dimulai.
- [ ] Descriptive statistics
- [ ] Aggregation
- [ ] Grouping
- [ ] Frequency analysis
- [ ] Correlation analysis
- [ ] Trend analysis
- [ ] Comparative analysis
- [ ] Top and bottom analysis
- [ ] Percentage analysis

### 2.6 Backend dan Frontend Integration
- [ ] Membuat API upload dengan validasi file dan batas ukuran
- [ ] Membuat API informasi dan preview dataset
- [ ] Membuat API dataset management
- [ ] Membuat API agent chat
- [ ] Implementasi basic error handling
- [ ] Menghubungkan frontend dengan backend
- [ ] Mengganti dummy data sesuai fitur yang sudah tersedia
- [ ] Menguji basic agent workflow dengan dataset yang diketahui hasilnya

### 2.6.9 LangChain Preprocessing Tools
- [x] 2.6.9.1 Preprocessing Context Setup
- [x] 2.6.9.2 Data Cleaning Tools
- [x] 2.6.9.3 Data Type & Column Tools
- [x] 2.6.9.4 Filtering & Sorting Tools
- [x] 2.6.9.5 Save Dataset Tool
- [x] 2.6.9.6 Tool Registration & Testing

### 2.6.10 Testing & Validation
- [x] Regression testing preprocessing dan tool regression suite
- [x] Edge-case, isolation, serialization, dan original dataset protection testing
- [x] Validasi FastAPI root, health, dan OpenAPI smoke test
- [ ] Validasi integration dengan workflow executor (belum tersedia pada scope ini)

**Status 2.6:** Completed untuk Data Preprocessing Tools. Seluruh tool telah
diuji melalui direct invocation dan belum diberikan kepada active Data Analyst
Agent. Workflow executor dan API integration tetap menjadi pekerjaan phase
berikutnya.

**Output:** Agent dapat membaca, mengolah, dan menganalisis dataset melalui aplikasi lokal. Akses masih terbatas untuk pengembangan; jangan membuka API privat ke publik sebelum autentikasi dan otorisasi tersedia. Perubahan data memerlukan konfirmasi eksplisit sejak awal.

- [ ] Phase 2 selesai

---

## Phase 3 — Memory & State

> **Historical initial planning snapshot.** This original outline predates the
> shared workflow schema and execution milestones and is not the current Phase 3
> sequence. Use the current ordered milestone table and acceptance design in
> [docs/PHASE_3_ROADMAP.md](docs/PHASE_3_ROADMAP.md), plus the current status
> section later in this file. This note preserves the original plan without
> changing current milestone sequencing.

**Tujuan:** Menambahkan konteks percakapan, autentikasi, dan penyimpanan data.

### 3.1 Agent Memory dan State
- [ ] Short-term memory
- [ ] Long-term memory dan preferensi pengguna
- [ ] Conversation memory
- [ ] Dataset context management
- [ ] LangGraph State
- [ ] Checkpoint dan persistence
- [ ] Runtime
- [ ] Context Engineering
- [ ] Session management

### 3.2 Database dan Supabase
- [ ] Setup Supabase
- [ ] Mendesain database schema
- [ ] Membuat tabel profiles
- [ ] Membuat tabel conversations dan messages
- [ ] Membuat tabel datasets
- [ ] Membuat tabel analysis_history dan reports
- [ ] Membuat foreign keys dan indexes
- [ ] Konfigurasi Row Level Security (RLS)
- [ ] Konfigurasi Supabase Storage dan access policies

### 3.3 Authentication (Opsional Masa Depan)
- [ ] Evaluasi kebutuhan authentication jika aplikasi berkembang menjadi multi-user
- [ ] Integrasi registration, login, session, dan protected routes hanya jika scope multi-user disetujui

### 3.4 Data Persistence
- [ ] Menyimpan percakapan dan messages
- [ ] Menyimpan dataset dan metadata
- [ ] Menyimpan hasil analisis
- [ ] Menyiapkan penyimpanan laporan
- [ ] Memulihkan history setelah refresh
- [ ] Menguji isolasi data antar pengguna
- [ ] Menguji memory dan dataset context

**Output:** Aplikasi memiliki autentikasi nyata, penyimpanan data, dan agent yang dapat mengingat konteks.

- [ ] Phase 3 selesai

---

## Phase 4 — Advanced Interaction

**Tujuan:** Menghasilkan interaksi real-time, visualisasi, insight, dan laporan.

### 4.1 Agent Interaction
- [ ] Streaming
- [ ] Event streaming
- [ ] Structured output dengan Pydantic
- [ ] Human-in-the-loop dengan approval dan reject
- [ ] Clarification
- [ ] Follow-up analysis
- [ ] Stop generation

### 4.2 Data Visualization
- [ ] Integrasi Plotly
- [ ] Bar chart
- [ ] Line chart
- [ ] Pie chart
- [ ] Scatter plot
- [ ] Histogram
- [ ] Box plot
- [ ] Heatmap
- [ ] Area chart
- [ ] Automatic chart selection
- [ ] Interactive chart configuration dan export

### 4.3 AI Insight
- [ ] Dataset summary
- [ ] Automatic insight
- [ ] Anomaly explanation
- [ ] Trend explanation
- [ ] Rekomendasi berdasarkan data
- [ ] Validasi insight terhadap hasil tools

### 4.4 Reporting
- [ ] Generate report dan statistical summary
- [ ] Menambahkan grafik dan insight ke laporan
- [ ] Report preview
- [ ] Export PDF
- [ ] Export processed dataset CSV
- [ ] Export processed dataset Excel
- [ ] Report history

### 4.5 Frontend Integration
- [ ] Integrasi streaming chat dan tool execution status
- [ ] Integrasi structured analysis result
- [ ] Integrasi interactive charts dan insight panel
- [ ] Integrasi approval dialog
- [ ] Integrasi report preview dan export
- [ ] Menguji alur interaksi secara menyeluruh

**Output:** Agent interaktif dengan visualisasi aktual, persetujuan perubahan data, dan laporan yang dapat diunduh.

- [ ] Phase 4 selesai

---

## Phase 5 — Agent Control

**Tujuan:** Meningkatkan keamanan, keandalan, dan kontrol eksekusi agent.

### 5.1 Middleware
- [ ] Mempelajari middleware fundamentals
- [ ] Implementasi prebuilt middleware
- [ ] Implementasi custom middleware
- [ ] Tool execution control
- [ ] Model call dan tool call limits
- [ ] Retry, timeout, dan error handling

### 5.2 Guardrails
- [ ] Input validation
- [ ] Output validation
- [ ] Tool input dan output validation
- [ ] Prompt injection protection
- [ ] Membatasi instruksi dan tools yang tidak didukung
- [ ] Mencegah hasil perhitungan yang tidak berdasarkan data
- [ ] Secure tool execution tanpa arbitrary code

### 5.3 Security dan Data Protection
- [ ] Memperkuat validasi tipe dan ukuran file
- [ ] Memperkuat dataset access control dan data isolation
- [ ] Menangani data sensitif
- [ ] Mengamankan API dan environment variables
- [ ] Implementasi rate limiting dan resource limits
- [ ] Memverifikasi dataset asli tetap terlindungi
- [ ] Memverifikasi working copy dan human approval
- [ ] Implementasi change history dan activity logs
- [ ] Menguji penolakan akses dan operasi tanpa persetujuan

**Output:** Agent memiliki batasan tindakan dan mekanisme keamanan yang teruji. Kontrol keamanan dasar tetap diterapkan sejak phase sebelumnya.

- [ ] Phase 5 selesai

---

## Phase 6 — Advanced Intelligence

**Tujuan:** Memperluas kemampuan agent dengan sumber pengetahuan dan integrasi eksternal.

### 6.1 Retrieval-Augmented Generation (RAG)
- [ ] Mempelajari arsitektur RAG
- [ ] Document loading
- [ ] Text splitting
- [ ] Embeddings
- [ ] Vector store dengan pgvector
- [ ] Retriever dan retrieval pipeline
- [ ] Integrasi dokumentasi dataset dan data dictionary
- [ ] Evaluasi hasil retrieval

### 6.2 Model Context Protocol (MCP)
- [ ] Mempelajari arsitektur MCP
- [ ] Setup MCP client
- [ ] Mempelajari dan membuat MCP server sederhana
- [ ] Integrasi external tools
- [ ] Menguji MCP tool calling dan izin akses

### 6.3 Multi-Agent System
- [ ] Mendesain multi-agent architecture
- [ ] Membuat Supervisor Agent
- [ ] Membuat Data Cleaning Agent
- [ ] Membuat Data Analysis Agent
- [ ] Membuat Visualization Agent
- [ ] Membuat Reporting Agent
- [ ] Implementasi routing dan delegation
- [ ] Implementasi komunikasi dan state antar-agent
- [ ] Menguji multi-agent workflow dan akurasi hasil

### 6.4 External Integrations
- [ ] Database integration
- [ ] Read-only SQL tools dengan akses terbatas
- [ ] External API integration
- [ ] Multiple dataset analysis
- [ ] Dataset merging
- [ ] Dataset joining

**Output:** Agent dapat memanfaatkan pengetahuan tambahan, tools eksternal, dan kolaborasi antar-agent. Fitur lanjutan ini bukan syarat MVP.

- [ ] Phase 6 selesai

---

## Phase 7 — Testing & Monitoring

**Tujuan:** Memastikan aplikasi berjalan sesuai requirements dan hasil analisis dapat dipercaya.

### 7.1 LangSmith
- [ ] Setup LangSmith
- [ ] Menggunakan Studio
- [ ] Agent tracing
- [ ] Tool execution monitoring
- [ ] Token usage dan latency monitoring
- [ ] Memastikan tracing tidak membocorkan data sensitif

### 7.2 Backend Testing
- [ ] Unit testing dengan Pytest
- [ ] API testing
- [ ] Tool testing
- [ ] Database dan RLS testing
- [ ] Authentication dan authorization testing
- [ ] File upload testing
- [ ] Error handling testing

### 7.3 Agent Evaluation
- [ ] Menguji response dan tool selection
- [ ] Menguji tool calling
- [ ] Menguji akurasi data analysis
- [ ] Menguji data preprocessing
- [ ] Menguji memory dan structured output
- [ ] Menguji human-in-the-loop dan guardrails
- [ ] Menguji RAG dan multi-agent workflow

### 7.4 Frontend Testing
- [ ] Component testing
- [ ] Responsive dan navigation testing
- [ ] API integration testing
- [ ] Chat dan dataset workflow testing
- [ ] Chart dan report export testing
- [ ] End-to-end testing dengan Playwright

### 7.5 Observability dan Validation
- [ ] Error monitoring
- [ ] Performance monitoring
- [ ] Activity logs
- [ ] Evaluation report
- [ ] Regression testing
- [ ] Memperbaiki bug dan memvalidasi acceptance criteria

**Output:** Aplikasi telah diuji dengan hasil evaluasi terdokumentasi. Pengujian dasar dilakukan juga pada setiap phase, bukan hanya di akhir.

- [ ] Phase 7 selesai

---

## Phase 8 — Production

**Tujuan:** Menyiapkan aplikasi untuk deployment dan portofolio.

### 8.1 Optimization
- [ ] Prompt optimization
- [ ] Tool execution optimization
- [ ] Token usage optimization
- [ ] Response time optimization

### 2.9.4 Dataset Management API
- [x] 2.9.4.1 Review Existing Dataset Service
- [x] 2.9.4.2 Dataset Management Schemas
- [x] 2.9.4.3 Dataset List API
- [x] 2.9.4.4 Dataset Detail API
- [x] 2.9.4.5 Dataset Preview API
- [x] 2.9.4.6 Dataset Columns API
- [x] 2.9.4.7 Pagination Implementation
- [x] 2.9.4.8 Testing & Validation
- [x] 2.9.4.9 Documentation

**Status 2.9.4:** Completed. Dataset Management API, extended validation,
corrupted content handling, pagination, security checks, dan CSV/XLSX
temporary-storage end-to-end workflows telah berhasil diuji.

### 2.9.5 Dataset Profiling API
- [x] Dataset Profiling Service baseline
- [x] Dataset Overview
- [x] Dataset Quality
- [x] Column Profiling
- [x] Statistical Profiling
- [x] Profiling Pydantic Schemas
- [x] Profiling API endpoints
- [x] LangChain Dataset Tool refactor
- [x] Comprehensive Testing & Validation
- [x] Profiling Documentation

**Status 2.9.5:** Completed. Profiling service, typed schemas, four endpoints,
LangChain compatibility, comprehensive tests, dan E2E CSV/XLSX validation telah
berhasil. Phase 2.9.6 belum dimulai.

### 2.9.6 Data Preprocessing API

- [x] Stateless preprocessing preview architecture
- [x] Typed request and response schemas
- [x] Sequential operation allowlist using existing preprocessing services
- [x] Isolated `PreprocessingContext` per request
- [x] Bounded preview and operation-count validation
- [x] Dedicated CSV/XLSX upload-to-preview end-to-end validation

**Status 2.9.6:** Completed for stateless preprocessing preview API. Preview API,
parameter hardening, dedicated CSV/XLSX E2E, and full non-PNG regression are
passing. Persistent
processed-dataset save remains deferred until backend-enforced workflow approval
is available.
- [ ] Database optimization
- [ ] Frontend performance optimization

### 8.2 Deployment
- [ ] Menyiapkan production environment dan secrets
- [ ] Deploy frontend
- [ ] Deploy backend
- [ ] Konfigurasi production database dan storage
- [ ] Konfigurasi production authentication dan security
- [ ] Konfigurasi monitoring dan batas penggunaan

### 8.3 Final Validation
- [ ] Smoke testing
- [ ] Final end-to-end testing
- [ ] Final feature validation
- [ ] Security dan performance validation
- [ ] Final bug fixing

### 8.4 Portfolio Documentation
- [ ] Memperbarui README.md
- [ ] Finalisasi system architecture dan agent workflow
- [ ] Membuat API dan database documentation
- [ ] Membuat panduan instalasi dan penggunaan
- [ ] Menambahkan screenshot aplikasi
- [ ] Membuat demo video
- [ ] Merapikan GitHub repository
- [ ] Membuat final project report

**Output:** Aplikasi siap digunakan sesuai cakupan yang telah diuji, dengan dokumentasi dan demo portofolio.

- [ ] Phase 8 selesai

---

## 3. Development Milestones

| Milestone | Phase | Target |
|---|---|---|
| M1 | 0–1 | Dokumentasi dan prototipe web |
| M2 | 2–3 | AI Agent fungsional, memory, dan persistence |
| M3 | 4–5 | Agent interaktif, visualisasi, laporan, dan kontrol keamanan |
| M4 | 6 | RAG, MCP, dan multi-agent |
| M5 | 7–8 | Aplikasi tervalidasi dan siap deployment |

## 4. Release Plan

| Versi | Cakupan |
|---|---|
| V1 — Basic Data Analyst | Single agent, CSV/Excel, preview, preprocessing dan analisis dasar, chat, autentikasi, memory dasar, persistence |
| V2 — Intelligent Data Analyst | Visualisasi interaktif, streaming, structured output, human-in-the-loop, insight, laporan, middleware, guardrails |
| V3 — Advanced Data Analyst | RAG, MCP, multi-agent, database eksternal, API, monitoring, deployment |

V1 ditargetkan setelah Phase 3 sebagai MVP internal. Rilis publik memerlukan validasi keamanan dan pengujian yang memadai.

## 5. Estimasi Timeline

| Phase | Durasi |
|---|---:|
| 0 — Planning | 1 minggu |
| 1 — Frontend | 3 minggu |
| 2 — Foundation | 4 minggu |
| 3 — Memory & State | 2 minggu |
| 4 — Advanced Interaction | 3 minggu |
| 5 — Agent Control | 2 minggu |
| 6 — Advanced Intelligence | 2 minggu |
| 7 — Testing & Monitoring | 2 minggu |
| 8 — Production | 1 minggu |
| **Total** | **20 minggu** |

Estimasi sekitar lima bulan untuk pembelajaran dan pengembangan individu. Durasi fleksibel, bukan deadline wajib.

## 6. Definition of Done

- [ ] (Opsional multi-user) Pengguna dapat login dan mengelola dataset miliknya.
- [ ] Pengguna dapat menganalisis data melalui bahasa natural.
- [ ] Agent menghasilkan perhitungan aktual, grafik, dan insight yang tervalidasi.
- [ ] Dataset asli terlindungi dan perubahan memerlukan persetujuan.
- [ ] Pengguna dapat mengunduh hasil pengolahan dan laporan.
- [ ] Memory, keamanan, dan penanganan error telah diuji.
- [ ] Fitur lanjutan sesuai cakupan rilis telah diuji.
- [ ] Dokumentasi, deployment, dan demo tersedia.

## 7. Fokus Saat Ini

**Phase 2 — Foundation (In Progress)**

Phase 1 Frontend Development telah selesai sebagai prototipe Mock/Demo
dan divalidasi secara manual oleh pengguna. Fokus berikutnya adalah
persiapan backend dan fondasi AI Agent sesuai scope Phase 2. Implementasi
Phase 2 belum dilakukan dalam sesi finalisasi ini.

## 8. Dokumentasi Terkait

- [README.md](README.md)
- [Functional Requirements](docs/REQUIREMENTS.md)
- [User Flow](docs/USER_FLOW.md)
- [UI/UX Design](docs/UI_DESIGN.md)
### 2.9.7 Data Analysis API

- [x] Analysis preview endpoint
- [x] Typed request/response schemas
- [x] Ten existing analysis operations
- [x] Optional sequential preprocessing
- [x] Calculated-column dependencies
- [x] Named request-scoped results
- [x] CSV/XLSX E2E validation
- [x] Regression testing and documentation

**Status 2.9.7:** Completed. Analysis preview is stateless and uses existing
analysis services. Persistent results, workflow executor, approval enforcement,
and visualization integration remain deferred.
### 2.9.8 Data Visualization API

- [x] Stateless visualization preview endpoint
- [x] Ten chart types
- [x] Optional preprocessing and analysis integration
- [x] Named source references
- [x] Request-scoped chart artifact registry
- [x] Chart configuration allowlist
- [x] CSV/XLSX E2E validation
- [x] Regression testing and documentation

**Status 2.9.8:** Completed for stateless visualization preview API. Persistent
export/download, workflow executor, and approval enforcement remain deferred.
### 2.9.9 File Download API

- [x] Secure original dataset download endpoint
- [x] CSV and XLSX binary response
- [x] MIME type and attachment headers
- [x] Path traversal and symlink protection
- [x] CSV/XLSX E2E validation
- [x] Regression testing and documentation
- [ ] Processed/analysis/chart/report/workflow artifact downloads

**Status 2.9.9:** Completed for original dataset download. Future artifact
downloads require trusted artifact registry, workflow approval, and authorization
scope.
### 2.9.10 Agent Chat API

- [x] Lazy existing agent integration
- [x] Typed chat request/response
- [x] Dataset context validation
- [x] Safe bounded tool metadata
- [x] Offline deterministic API tests
- [x] Regression testing and documentation
- [x] Live Gemini smoke validation (manual Swagger UI)

**Status 2.9.10:** Completed. Automated offline tests and full regression passed;
manual Live Gemini Validation melalui Swagger UI juga telah dikonfirmasi Passed
untuk General Chat, Statistical Tool Calling, Dataset Discovery, Dataset Quality,
dan Dataset Context. Conversation memory, streaming, workflow planner/executor,
persistence, dan production security masih deferred.
### 2.9.11 API Error Handling

- [x] Centralized exception handlers
- [x] Standard error response and stable codes
- [x] Request ID header and body correlation
- [x] Validation and secret/path sanitization
- [x] Agent provider error handling
- [x] Offline error tests and full regression
- [x] Documentation

**Status 2.9.11:** Completed. Successful API contracts and binary downloads
remain compatible; production-grade observability and security hardening remain
future work.
### 2.9.12 API Documentation

- [x] Centralized API documentation
- [x] Actual OpenAPI endpoint inventory
- [x] Error and request ID contract documentation
- [x] Usage examples and sequential API flow
- [x] Frontend integration guide
- [x] Capability matrix
- [x] Documentation validation and regression

**Status 2.9.12:** Completed. API documentation reflects current implementation;
deferred workflow, persistence, authorization, and production-security features
are explicitly marked.
### 2.9.13 Final API Testing & Validation

- [x] OpenAPI endpoint and contract validation
- [x] Dataset/preprocessing/analysis/visualization/download validation
- [x] Agent offline tool validation
- [x] Centralized error and request ID validation
- [x] CSV/XLSX final E2E validation
- [x] Security and integrity audit
- [x] Full regression and documentation

**Status 2.9.13:** Completed. **Phase 2.9 — API Development:** Completed.
Phase 2.10 frontend/backend integration remains the next phase; workflow
execution, persistence, authorization, and production security remain deferred.
### 2.10 — Frontend & Backend Integration: AI Assistant

- [x] Centralized frontend Agent API client
- [x] Typed Agent Chat contracts
- [x] Real Assistant request flow
- [x] Dataset context integration
- [x] Tool metadata rendering
- [x] Loading, validation, and safe error handling
- [x] Workflow demo separation
- [x] Manual browser/live frontend validation (production mode, 21/21)

**Status:** Completed. Backend Agent Chat integration and frontend production
validation are available; conversation remains stateless.
### 2.10 — File Download Integration

- [x] Dataset List download integration
- [x] Dataset Detail download integration
- [x] Binary Blob handling and Content-Disposition filename
- [x] Loading and duplicate request prevention
- [x] Safe error and Request ID handling
- [x] Manual browser validation (tercakup dalam validasi production 21/21)

**Status:** Completed dalam scope original dataset download. Processed dataset
dan artifact downloads remain outside current scope.
### 2.10.9–2.10.11 — Data Processing API Integration

- [x] Typed preprocessing preview client
- [x] Typed analysis preview client
- [x] Typed visualization preview client
- [x] Processing API clients and TypeScript contracts
- [x] Manual Dataset Detail Processing Preview UI removed to align with AI-generated workflow concept
- [x] Stateless request context and safe error handling
- [x] Manual browser validation (production mode, 21/21)

**Status:** API clients implemented; user-facing processing integration deferred
until workflow intelligence is available. Phase 2.10 remains in progress;
workflow execution and persistence are not implemented.
### 2.10.12–2.10.15 — Final Frontend & Backend Integration

- [x] Integration audit and API contract review
- [x] Loading/error/empty state review
- [x] Font strategy and Webpack production build
- [x] Final documentation and manual validation checklist
- [x] Latest browser manual validation (production mode, 21/21)

**Status:** 2.10.12–2.10.15 Completed. Phase 2.10 — Frontend & Backend
Integration — Completed. Phase 2.11 remains outside the completed scope.

### Hybrid Workflow Enhancement

- [x] AI Workflow dan Manual Builder memakai shared workflow draft.
- [x] Dataset Source memakai API aktual dan meneruskan konteks ke AI Assistant.
- [x] Node Library expandable memiliki 5 kategori dan 32 workflow operations.
- [x] Drag-and-drop, node connections, dan dynamic Node Configuration Dialog tersedia.
- [x] Single-column dan multi-column selectors memakai metadata serta column type filtering.
- [x] Upstream schema prediction mengikuti edges dan saved parameters.
- [x] Downstream configuration validation menampilkan Valid, Invalid, Incomplete, dan Pending Validation.
- [x] Configuration tersimpan dalam draft state selama workspace aktif.
- [x] Light/dark mode dan responsive workflow canvas telah divalidasi pengguna.

- [x] Frontend acceptance criteria Passed
- [x] Manual browser testing 29/29 passed
- [x] Automated testing 20/20 passed

Hybrid Workflow Enhancement **Completed**. Frontend acceptance criteria **Passed**.
Phase 3 Readiness **Ready**.

Manual browser testing dikonfirmasi langsung oleh pengguna sebanyak **29/29 passed**.
Dataset Source Integration memiliki evidence sebelumnya **9/9 passed**.
Automated testing sebelumnya mencatat **20 passed, 0 failed, 0 skipped**,
terdiri dari Schema Prediction 9/9 dan Configuration Validation 11/11.
ESLint passed dengan 0 warning, TypeScript passed, dan Webpack production build passed.
Finalisasi dokumentasi ini menggunakan evidence tersebut tanpa menjalankan pengujian tambahan.

Pada saat frontend sign-off, kemampuan berikut masih direncanakan. Sejak itu,
shared schema, operator registry, planner, static validator, state foundation,
dengan sequential executor dan LangGraph orchestration selesai pada Phase 3.2–3.10.

- Memory & Persistence.
- Production backend approval enforcement dan user-facing execution integration.
- Runtime validation untuk named analysis results yang schema-nya belum diketahui.

Phase 3.6–3.10 telah selesai dan LangGraph orchestration Live Verified 9/9
untuk cakupan MVP. Phase 3.11 Workflow Regeneration MVP implementation selesai;
local Live Gemini verification masih pending. Phase 3.12 Evaluation & Tracing
menjadi milestone berikutnya setelah gate verifikasi.

### 2.11 — Final Foundation Testing & Validation

- [x] 2.11.1 Foundation Architecture Review
- [x] 2.11.2 LLM & Agent Validation
- [x] 2.11.3 Data Services Validation
- [x] 2.11.4 API & Frontend Validation
- [x] 2.11.5 Security & Data Integrity Review
- [x] 2.11.6 Full Regression Testing
- [x] 2.11.7 Documentation & Foundation Sign-off

**Status:** Completed. Phase 2 — Foundation is Completed. Regression non-PNG
berhasil 237 passed dan local PNG export berhasil 2 passed pada environment
MacBook pengguna. Dua PNG tests sebelumnya gagal pada environment audit karena
Chrome/Kaleido tidak dapat berjalan di sana; angka 239 adalah gabungan hasil
lintas environment, bukan satu test run. Project siap memasuki Phase 3 —
Workflow Intelligence, Memory & State.

### Phase 3.1 — Hybrid Workflow Architecture & Project Setup

- [x] Review actual services, context, registries, API dan frontend contracts
- [x] Mapping 32 operations ke 31 tools dan dataset source resolver
- [x] Proposed module structure, state boundaries, approval dan security decisions
- [x] LangGraph readiness dan dependencies review
- [x] Dokumentasi architecture dan acceptance criteria

Status Phase 3.1–3.11 Completed untuk cakupan MVP implementation; live
verification 3.11 masih pending. Phase 3.12 menjadi tahap berikutnya setelah
gate verifikasi. Urutan ini mengikuti
docs/PHASE_3_ROADMAP.md dan menggantikan penamaan 3.1 Agent Memory/State pada
roadmap awal. Detail review dan contract gaps tersedia pada
docs/WORKFLOW_ARCHITECTURE.md.

### Phase 3.2 — Shared Structured Workflow Schema

- [x] Shared Pydantic workflow definition untuk AI dan manual
- [x] Structural validation, JSON round-trip, references dan presentation separation
- [x] Focused tests 15 passed, combined non-PNG regression 252 passed

Status: Completed. Centralized operator registry dan AI Workflow Planner juga
sudah selesai pada Phase 3.3–3.4. Detail kontrak tersedia pada
docs/WORKFLOW_SCHEMA.md.

### Phase 3.4 — AI Workflow Planner

- [x] Typed planner draft dan canonical WorkflowDefinition conversion
- [x] Bounded dataset profiling context dan operator catalog integration
- [x] Structured output, bounded retry, clarification dan failure states
- [x] Unknown operator dan safety boundary checks
- [x] Focused planner tests dan manual Gemini test script

Status: Completed untuk MVP plan generation dan refinement. Historical Live
Gemini evidence tetap dicatat terpisah; final architectural improvement retest
oleh pengguna adalah 1 PASS/0 FAIL. Workflow Validator selesai pada Phase 3.5;
state dan executor MVP selesai pada 3.6–3.7, lalu LangGraph orchestration MVP
selesai pada 3.8–3.10. Production approval, persistence, dan runtime-dependent
validation tetap planned.

Final sign-off berdasarkan evidence pengguna: Phase 3.4 MVP Completed. Final
architectural improvement retest 1 PASS/0 FAIL, dengan historical Live Gemini V3
7 PASS/1 FAIL dan targeted regression 2 PASS/1 FAIL tetap dicatat terpisah.
Phase 3.5 Workflow Validator, Phase 3.6 Workflow State & Execution Context, dan
Phase 3.7 Sequential Workflow Executor dan Phase 3.8–3.10 LangGraph Agent
Integration telah selesai untuk cakupan MVP. Phase 3.11 Workflow Regeneration
MVP implementation dan local live verification telah selesai.

### Phase 3.3 — Centralized Operator & Tool Registry

- [x] Registry metadata untuk seluruh 32 workflow operations
- [x] Mapping 31 existing LangChain tools dan dataset source resolver
- [x] Parameter schema, defaults, allowed values, mutation dan reference metadata
- [x] Context-bound tool resolution tanpa global mutable context
- [x] Unknown operator rejection dan JSON-safe planner catalog
- [x] Focused registry tests 8 passed

Status: Completed. Registry contract tersedia pada docs/OPERATOR_REGISTRY.md.
Phase 3.4 AI Workflow Planner juga Completed untuk cakupan MVP.

### Phase 3.5 — Workflow Validator

- [x] 3.5.1 Architecture Audit & Validation Design
- [x] 3.5.2 Validation Result Schema
- [x] 3.5.3 Structural & Dataset Validation
- [x] 3.5.4 Operator & Parameter Validation
- [x] 3.5.5 Upstream Schema & Data Type Validation
- [x] 3.5.6 Named Result & Chart Reference Validation
- [x] 3.5.7 Output & Execution Readiness Validation
- [x] 3.5.8 AI Planner Integration
- [x] 3.5.9 Testing & Regression Validation
- [x] 3.5.10 Documentation & Final Sign-off

Status: **Completed untuk MVP deterministic static validation**. Workflow
Validator memeriksa seluruh 32 registered operations, existing dataset policies,
working/named-result schemas, chart references, outputs, serta execution
readiness boundary tanpa menjalankan operators atau menghasilkan artifacts.
Focused workflow/schema/planner/registry tests 132 passed; full backend non-PNG
regression 384 passed, 0 failed, 0 skipped; `pip check`, `compileall app`, dan
SHA-256 seluruh 41 dataset files passed. Detail implementation dan keterbatasan
ada di docs/WORKFLOW_VALIDATOR.md.

`valid` berarti static validation lulus dan workflow dapat diajukan ke future
approval. Ini bukan human approval, execution authorization, runtime guarantee,
atau production security. Full read-only dataset parsing masih menggunakan
loader existing; parsing timeout dan granular memory quota belum tersedia.

### Phase 3.6 — Workflow State & Execution Context — Completed (MVP)

- [x] Workflow execution dan node state schemas, timestamps, structured errors, dan progress.
- [x] Workflow snapshot, revision, validation, dan dataset metadata identity binding.
- [x] Explicit per-execution context initialization memakai `PreprocessingContext`.
- [x] Runtime result/artifact references terpisah dari serializable state.
- [x] Deterministic lifecycle dan sequential node metadata transitions.
- [x] Focused state/context + workflow tests: 175 passed.
- [x] Backend regression non-PNG: 412 passed, 0 failed, 0 skipped.
- [x] `pip check`, `compileall app`, dan SHA-256: 41 dataset files unchanged.

Context initialization tidak menjalankan operator dan selalu berhenti pada
`awaiting_approval`. Approval reference adalah kontrak untuk trusted boundary,
bukan approval mechanism atau production security control. Pada saat Phase 3.6
sign-off, persistence dan LangGraph belum diimplementasikan; LangGraph MVP
diselesaikan kemudian pada Phase 3.8–3.10. Detail: docs/WORKFLOW_STATE_CONTEXT.md.

### Phase 3.7 — Sequential Workflow Executor — Completed (MVP)

- [x] Registry-backed adapter untuk seluruh 32 operations
- [x] Sequential execution berdasarkan graph, state transitions, fail-fast, dan downstream skip
- [x] Validation/revision/dataset fingerprint checks dengan default deny authorization
- [x] Actual preprocessing, calculated column, group-by named result, chart, JSON export, dan processed CSV E2E
- [x] AI-origin dan Manual-origin execution pada temporary isolated storage
- [x] Focused state/executor/validator/planner/registry/schema tests: 186 passed
- [x] Full backend regression non-PNG: 412 passed, 0 failed, 0 skipped
- [x] `pip check`, `compileall app`, `git diff --check`, dan SHA-256 41 files unchanged

**Status:** Completed untuk backend MVP executor. Tanpa trusted authorization
verifier, run ditolak. Belum ada production approval issuer, public execution
API, frontend integration, retry, resume, atau transactional rollback. Actual
PNG export melalui executor tidak diuji pada environment ini; JSON export
berhasil. Detail: docs/WORKFLOW_EXECUTOR.md.

### Phase 3.8–3.10 — LangGraph Agent Integration — Completed & Live Verified (MVP)

- [x] 3.8 Reuse LangGraph 1.3.6, typed graph state, StateGraph dan compiled graph
- [x] 3.9 Structured intent routing untuk chat, dataset, read-only analysis, workflow, validation, execution-blocked, clarification, dan unsupported
- [x] 3.10 Integrasi existing assistant, planner, centralized validator, dan proposal `awaiting_approval`
- [x] Workflow modification mempertahankan workflow ID dan menaikkan revision
- [x] Execution intent diblokir; graph tidak memanggil executor atau menerbitkan approval
- [x] Focused LangGraph tests: 13 passed; workflow tests: 200 passed
- [x] Full backend non-PNG regression: 437 passed, 0 failed, 0 skipped
- [x] `pip check`, `compileall app`, `git diff --check`, dan SHA-256 41 dataset files unchanged
- [x] Manual local Live Gemini: 9 passed, 0 failed (user-confirmed)

Manual live scenarios passed: General conversation, Dataset discovery, Read-only
analysis, Workflow generation, Workflow modification, Workflow validation,
Workflow execution blocked, Clarification, dan Unsupported request. User
confirmed that no executor was called, no workflow was approved or persisted,
valid proposal stayed `awaiting_approval`, and modification preserved workflow ID
while incrementing revision. This live evidence is separate from automated
offline counts; Gemini was not called during final documentation. Details and
remaining limitations are in docs/LANGGRAPH_AGENT_INTEGRATION.md.

No checkpointer, memory, persistence, streaming, tracing, approval issuer, public
execution API, or frontend integration. Phase 3.11 regeneration implementation
is complete and live verified for MVP.

### Remaining Phase 3 milestones — current order

| Milestone | Current status | Planned scope |
|---|---|---|
| 3.11 Workflow Regeneration | Completed & Live Verified (MVP) | Full workflow regeneration, versioning, preservation, semantic checks, and bounded correction. |
| 3.12 Evaluation & Tracing | 3/9 completed; 3.12.4 next | 3.12.1–3.12.3 Completed & Live Verified; Workflow Lifecycle Tracing follows. |
| 3.13 Agent Control & Security | Planned | Guardrails, prompt/data boundaries, execution limits and security. |
| 3.14 Supabase Integration | Planned | Workflow/context/history persistence and short-term session/checkpoint storage design. |
| 3.15 Long-term Memory | Planned | Scoped, provenance-aware long-term memory. |

Phase 3.11 final evidence: targeted live testing 6/6 passed, dynamic chart
identity regression 1/1 passed, full Live Gemini regeneration 15/15 passed,
and backend non-PNG regression 561/561 passed in 30.94 seconds. PNG export
local tests were excluded from the final offline regression. The regeneration
harness invoked no executor or workflow operator. Subphase gates and
memory/context placement are in docs/PHASE_3_ROADMAP.md. Phase 3.12 remains the
next milestone; no milestone order is changed here.
