# DataPilot AI

> Intelligent Conversational Data Analyst Agent

![Status](https://img.shields.io/badge/Status-In%20Development-yellow)
![Python](https://img.shields.io/badge/Python-Backend-blue)
![Next.js](https://img.shields.io/badge/Next.js-Frontend-black)
![LangChain](https://img.shields.io/badge/LangChain-AI%20Agent-green)
![LangGraph](https://img.shields.io/badge/LangGraph-Orchestration-purple)

---

## 1. Project Overview

DataPilot AI adalah aplikasi AI Agent yang dirancang untuk membantu
pengguna melakukan pengolahan data, analisis statistik, visualisasi,
dan pembuatan laporan melalui instruksi bahasa natural.

Pengguna dapat mengunggah dataset dalam format CSV atau Excel,
kemudian berinteraksi dengan AI Agent untuk melakukan analisis
tanpa harus memiliki kemampuan programming yang mendalam.

Agent akan memahami instruksi pengguna, memilih tools yang sesuai,
menjalankan proses analisis, dan menghasilkan insight berdasarkan
hasil pengolahan data aktual.

Proyek ini menggunakan pendekatan Frontend First, dilanjutkan dengan
pengembangan backend, AI Agent, integrasi sistem, testing, dan deployment.

### Project Information

| Information | Description |
|---|---|
| Project Name | DataPilot AI |
| Project Type | AI Data Analyst Agent |
| Development Approach | Frontend First |
| Difficulty | Beginner to Advanced |
| Target | AI Engineer Portfolio |
| Input | CSV, Excel, Natural Language |
| Output | Data, Statistics, Chart, Insight, Report |
| Total Phase | 9 Phases |
| Status | In Development |

---

## 2. Project Objectives

- Mempermudah analisis data tanpa perlu menulis kode.
- Mengotomatisasi proses pengolahan dan analisis data.
- Menghasilkan visualisasi berdasarkan dataset.
- Memberikan insight berdasarkan hasil analisis.
- Membantu pengguna memahami informasi dalam dataset.
- Mengimplementasikan konsep AI Agent secara bertahap.
- Menghasilkan aplikasi AI yang layak dijadikan portofolio.

---

## 3. Target Users

- Students
- Beginner Data Analysts
- Business Analysts
- Researchers
- Small Business Owners
- Non-Technical Users

---

## 4. Main Features

### 4.1 Data Management

- Upload CSV and Excel
- Dataset Preview
- Dataset Information
- Column Information
- Multiple Dataset Management
- Dataset History

### 4.2 Data Preprocessing

- Detect Missing Values
- Handle Missing Values
- Detect Duplicate Data
- Remove Duplicate Data
- Change Data Type
- Filter Data
- Sort Data
- Rename Column
- Drop Column
- Detect Outliers

### 4.3 Data Analysis

- Descriptive Statistics
- Aggregation
- Grouping
- Frequency Analysis
- Correlation Analysis
- Trend Analysis
- Comparative Analysis
- Top and Bottom Analysis
- Percentage Analysis

### 4.4 Data Visualization

- Bar Chart
- Line Chart
- Pie Chart
- Scatter Plot
- Histogram
- Box Plot
- Heatmap
- Area Chart
- Automatic Chart Selection

### 4.5 AI Insight and Reporting

- Dataset Summary
- Automatic Insight
- Anomaly Explanation
- Data-Based Recommendations
- Generate Analysis Report
- Export PDF Report
- Export Processed CSV
- Export Processed Excel

### 4.6 Conversational AI

- Natural Language Chat
- Tool Calling
- Short-Term Memory
- Long-Term Memory
- Streaming Response
- Event Streaming
- Structured Output
- Follow-Up Analysis
- Clarification Handling
- Human-in-the-Loop

### 4.7 Advanced Intelligence

- Retrieval-Augmented Generation (RAG)
- Model Context Protocol (MCP)
- Multi-Agent System
- Database Integration
- External API Integration
- Multiple Dataset Analysis

### 4.8 Security and Monitoring

- Authentication
- Data Privacy
- File Validation
- Middleware
- Guardrails
- Human Approval
- Activity Logs
- Agent Tracing
- Error Handling
- Agent Evaluation

---

## 5. Application Pages

| Page | Description |
|---|---|
| Login | User authentication |
| Register | User registration |
| Forgot Password | Password recovery |
| Dashboard | Overview of user activities |
| AI Chat | Interaction with AI Agent |
| My Datasets | Dataset management |
| Analysis Workspace | Data analysis and visualization |
| Reports | Generated analysis reports |
| History | Conversation and analysis history |
| Settings | User profile and preferences |

---

## 6. Agent Workflow

```mermaid
flowchart TD
    A([Start]) --> B[Upload Dataset]
    B --> C[Dataset Validation]
    C --> D{Valid Dataset?}

    D -->|No| E[Display Error]
    E --> B

    D -->|Yes| F[Dataset Profiling]
    F --> G[User Prompt]
    G --> H[AI Agent]

    H --> I{Understand User Intent?}

    I -->|No| J[Request Clarification]
    J --> G

    I -->|Yes| K[Select Appropriate Tools]

    K --> L{Modifies Dataset?}

    L -->|Yes| M[Request Human Approval]
    M --> N{Approved?}
    N -->|No| G
    N -->|Yes| O[Create Working Copy]

    O --> P[Execute Tools]
    L -->|No| P

    P --> Q[Data Preprocessing]
    P --> R[Data Analysis]
    P --> S[Data Visualization]

    Q --> T[Validate Result]
    R --> T
    S --> T

    T --> U{Valid Result?}

    U -->|No| V{Retry Limit Reached?}
    V -->|No| K
    V -->|Yes| W[Explain Failure]
    W --> G

    U -->|Yes| X[Generate Insight]
    X --> Y[Final Response]

    Y --> Z[Text, Table, Chart, Report]
    Z --> AA{Follow-Up Analysis?}

    AA -->|Yes| G
    AA -->|No| AB([End])
```

---

## 7. System Architecture

```mermaid
flowchart TD
    U[User] --> F[Frontend - Next.js]

    F --> B[Backend - FastAPI]

    B --> A[AI Agent]

    A --> LC[LangChain]
    A --> LG[LangGraph]
    A --> LLM[Google Gemini]

    A --> T[Agent Tools]

    T --> DM[Data Management]
    T --> DP[Data Preprocessing]
    T --> DA[Data Analysis]
    T --> DV[Data Visualization]
    T --> RP[Report Generator]

    DM --> PD[Pandas]
    DP --> PD
    DA --> PD
    DA --> NP[NumPy]
    DV --> PL[Plotly]

    A --> MEM[Memory and State]
    A --> RAG[RAG]
    A --> MCP[MCP Integration]

    B --> DB[(Supabase PostgreSQL)]
    B --> FS[Supabase Storage]

    MEM --> DB
    RAG --> VS[(Vector Database)]

    A -.-> LS[LangSmith Monitoring]
    B -.-> LS

    A --> B
    B --> F
    F --> U
```

---

## 8. Advanced Multi-Agent Architecture

Multi-agent architecture akan dikembangkan setelah single agent
berhasil diimplementasikan dan diuji.

```mermaid
flowchart TD
    U[User Request] --> S[Supervisor Agent]

    S --> C[Data Cleaning Agent]
    S --> A[Data Analysis Agent]
    S --> V[Visualization Agent]
    S --> R[Reporting Agent]

    C --> CT[Preprocessing Tools]
    A --> AT[Analysis Tools]
    V --> VT[Visualization Tools]
    R --> RT[Reporting Tools]

    CT --> S
    AT --> S
    VT --> S
    RT --> S

    S --> O[Integrated Analysis Result]
    O --> U
```

### Agent Responsibilities

| Agent | Responsibility |
|---|---|
| Supervisor Agent | Planning, routing, and task delegation |
| Data Cleaning Agent | Data validation and preprocessing |
| Data Analysis Agent | Statistics and data analysis |
| Visualization Agent | Chart generation |
| Reporting Agent | Insight and report generation |

---

## 9. Technology Stack

| Category | Technology |
|---|---|
| Frontend | Next.js |
| Programming Language | TypeScript, Python |
| Styling | Tailwind CSS |
| UI Components | shadcn/ui |
| Backend | FastAPI |
| AI Framework | LangChain |
| Agent Orchestration | LangGraph |
| Large Language Model | Google Gemini |
| Data Processing | Pandas |
| Numerical Processing | NumPy |
| Data Visualization | Plotly |
| Data Validation | Pydantic |
| Database | Supabase PostgreSQL |
| Authentication | Supabase Auth |
| File Storage | Supabase Storage |
| Vector Database | Supabase pgvector |
| External Tools | MCP |
| Monitoring | LangSmith |
| Testing | Pytest, Playwright |
| Version Control | Git and GitHub |
| Frontend Deployment | Vercel |
| Backend Deployment | Railway or Render |

---

## 10. Development Roadmap

```mermaid
flowchart TD
    A([Start Project]) --> P0

    P0["Phase 0 - Project Planning and Design"]
    P1["Phase 1 - Frontend Development"]
    P2["Phase 2 - Foundation"]
    P3["Phase 3 - Memory and State"]
    P4["Phase 4 - Advanced Interaction"]
    P5["Phase 5 - Agent Control"]
    P6["Phase 6 - Advanced Intelligence"]
    P7["Phase 7 - Testing and Monitoring"]
    P8["Phase 8 - Production"]

    P0 --> P1
    P1 --> P2
    P2 --> P3
    P3 --> P4
    P4 --> P5
    P5 --> P6
    P6 --> P7
    P7 --> P8

    P8 --> Z([Portfolio Project Completed])
```

---

## Phase 0 — Project Planning & Design

### Objective

Menentukan konsep, kebutuhan, fitur, arsitektur, dan batasan proyek
sebelum memulai proses development.

### 0.1 Project Definition

- [x] Menentukan tema proyek
- [x] Menentukan nama proyek
- [x] Menentukan project overview
- [x] Menentukan project objectives
- [x] Menentukan target users
- [x] Menentukan project scope
- [x] Menentukan MVP dan advanced features

### 0.2 System Design

- [x] Membuat feature schema
- [ ] Membuat detailed functional requirements
- [ ] Membuat detailed user flow
- [x] Membuat initial agent workflow
- [x] Membuat initial system architecture
- [x] Menentukan initial technology stack

### 0.3 Project Documentation

- [ ] Membuat final UI wireframe
- [x] Membuat development roadmap
- [x] Membuat initial README.md
- [ ] Finalisasi project blueprint

### Expected Output

Dokumentasi proyek dan blueprint yang siap digunakan sebagai
panduan pengembangan aplikasi.

---

## Phase 1 — Frontend Development

### Objective

Membangun tampilan aplikasi web yang lengkap dan interaktif
menggunakan dummy data sebelum mengimplementasikan AI Agent.

### 1.1 Project Setup

- [ ] Setup Next.js
- [ ] Setup TypeScript
- [ ] Setup Tailwind CSS
- [ ] Setup shadcn/ui
- [ ] Membuat struktur folder frontend
- [ ] Setup environment configuration

### 1.2 UI/UX and Layout

- [ ] Menentukan design system
- [ ] Menentukan color palette
- [ ] Menentukan typography
- [ ] Membuat application layout
- [ ] Membuat sidebar navigation
- [ ] Membuat responsive layout
- [ ] Implementasi dark mode
- [ ] Implementasi light mode

### 1.3 Authentication Pages

- [ ] Membuat login page
- [ ] Membuat register page
- [ ] Membuat forgot password page
- [ ] Membuat form validation UI

### 1.4 Dashboard

- [ ] Membuat overview dashboard
- [ ] Membuat dataset summary cards
- [ ] Membuat recent datasets
- [ ] Membuat recent analysis
- [ ] Membuat quick actions

### 1.5 AI Chat Interface

- [ ] Membuat new conversation
- [ ] Membuat chat history
- [ ] Membuat message input
- [ ] Membuat user message component
- [ ] Membuat assistant message component
- [ ] Membuat file attachment
- [ ] Membuat loading indicator
- [ ] Membuat markdown rendering
- [ ] Membuat dummy conversation

### 1.6 Dataset Management

- [ ] Membuat upload CSV interface
- [ ] Membuat upload Excel interface
- [ ] Membuat dataset list
- [ ] Membuat dataset preview
- [ ] Membuat dataset information
- [ ] Membuat delete dataset interface
- [ ] Membuat dummy dataset

### 1.7 Analysis Workspace

- [ ] Membuat interactive data table
- [ ] Membuat statistical summary
- [ ] Membuat chart visualization
- [ ] Membuat AI insight panel
- [ ] Membuat analysis result interface
- [ ] Membuat dummy analysis result

### 1.8 Reports and Settings

- [ ] Membuat report page
- [ ] Membuat export report interface
- [ ] Membuat profile settings
- [ ] Membuat application settings

### 1.9 Frontend Testing

- [ ] Navigation testing
- [ ] Responsive testing
- [ ] Component testing
- [ ] Dummy workflow testing
- [ ] Frontend bug fixing

### Expected Output

Frontend DataPilot AI yang lengkap, responsif, interaktif,
dan mampu mendemonstrasikan alur aplikasi menggunakan dummy data.

### Phase Status

- [ ] Phase 1 Completed

---

## Phase 2 — Foundation

### Objective

Membangun backend dan AI Agent pertama yang mampu menggunakan
tools untuk membaca, mengolah, dan menganalisis dataset.

### 2.1 Backend Setup

- [ ] Setup Python virtual environment
- [ ] Install backend dependencies
- [ ] Setup FastAPI
- [ ] Setup environment variables
- [ ] Membuat backend project structure
- [ ] Implementasi health check
- [ ] Implementasi CORS

### 2.2 LangChain Foundation

- [ ] Install LangChain
- [ ] Install LangGraph
- [ ] Setup Google Gemini API
- [ ] LangChain Quickstart
- [ ] Models
- [ ] Messages
- [ ] Agents
- [ ] Tools
- [ ] Tool Calling
- [ ] Membuat AI Agent pertama

### 2.3 Data Management Tools

- [ ] Implementasi load CSV
- [ ] Implementasi load Excel
- [ ] Implementasi dataset information
- [ ] Implementasi data preview
- [ ] Implementasi column information

### 2.4 Data Preprocessing Tools

- [ ] Detect missing values
- [ ] Handle missing values
- [ ] Detect duplicate data
- [ ] Remove duplicate data
- [ ] Change data type
- [ ] Filter data
- [ ] Sort data
- [ ] Rename column
- [ ] Drop column
- [ ] Detect outliers

### 2.5 Data Analysis Tools

- [ ] Descriptive statistics
- [ ] Aggregation
- [ ] Grouping
- [ ] Frequency analysis
- [ ] Correlation analysis
- [ ] Trend analysis
- [ ] Comparative analysis
- [ ] Top and bottom analysis
- [ ] Percentage analysis

### 2.6 Backend API

- [ ] Implementasi upload dataset API
- [ ] Implementasi dataset information API
- [ ] Implementasi dataset preview API
- [ ] Implementasi dataset management API
- [ ] Implementasi agent chat API
- [ ] Implementasi basic error handling

### 2.7 Frontend and Backend Integration

- [ ] Integrasi upload dataset
- [ ] Integrasi dataset preview
- [ ] Integrasi dataset management
- [ ] Integrasi AI chat
- [ ] Mengganti dummy response dengan agent response
- [ ] Pengujian basic agent workflow

### Expected Output

AI Agent yang mampu menggunakan tools untuk membaca,
membersihkan, dan menganalisis dataset melalui aplikasi web.

### Phase Status

- [ ] Phase 2 Completed

---

## Phase 3 — Memory & State

### Objective

Membuat agent mampu mengingat percakapan, dataset,
preferensi pengguna, dan konteks analisis sebelumnya.

### 3.1 Memory

- [ ] Short-term memory
- [ ] Long-term memory
- [ ] Conversation memory
- [ ] Dataset context management
- [ ] User preference memory

### 3.2 State Management

- [ ] LangGraph state
- [ ] LangGraph checkpoint
- [ ] Runtime
- [ ] Context engineering
- [ ] Session management

### 3.3 Database Setup

- [ ] Setup Supabase
- [ ] Membuat database schema
- [ ] Membuat profiles table
- [ ] Membuat conversations table
- [ ] Membuat messages table
- [ ] Membuat datasets table
- [ ] Membuat analysis_history table
- [ ] Membuat reports table
- [ ] Setup foreign keys
- [ ] Setup indexes
- [ ] Implementasi Row Level Security

### 3.4 Authentication

- [ ] Implementasi user registration
- [ ] Implementasi user login
- [ ] Implementasi user logout
- [ ] Implementasi password recovery
- [ ] Implementasi session authentication
- [ ] Implementasi protected routes
- [ ] Integrasi authentication dengan backend

### 3.5 Data Persistence

- [ ] Menyimpan conversation history
- [ ] Menyimpan messages
- [ ] Menyimpan dataset metadata
- [ ] Setup Supabase Storage
- [ ] Menyimpan uploaded dataset
- [ ] Menyimpan analysis history
- [ ] Menyimpan generated reports
- [ ] Menampilkan data milik pengguna
- [ ] Pengujian data isolation

### Expected Output

Agent memiliki memory, state management, authentication,
dan penyimpanan data permanen.

### Phase Status

- [ ] Phase 3 Completed

---

## Phase 4 — Advanced Interaction

### Objective

Meningkatkan interaksi pengguna melalui streaming,
structured output, visualisasi, dan human-in-the-loop.

### 4.1 Advanced Agent Interaction

- [ ] Streaming
- [ ] Event streaming
- [ ] Structured output
- [ ] Human-in-the-loop
- [ ] Clarification handling
- [ ] Follow-up analysis

### 4.2 Data Visualization

- [ ] Setup Plotly
- [ ] Bar chart
- [ ] Line chart
- [ ] Pie chart
- [ ] Scatter plot
- [ ] Histogram
- [ ] Box plot
- [ ] Heatmap
- [ ] Area chart
- [ ] Automatic chart selection
- [ ] Interactive chart configuration

### 4.3 AI Insight

- [ ] Dataset summary
- [ ] Automatic insight
- [ ] Anomaly explanation
- [ ] Trend explanation
- [ ] Data-based recommendations
- [ ] Insight validation

### 4.4 Reporting

- [ ] Generate analysis report
- [ ] Generate statistical summary
- [ ] Generate chart report
- [ ] Export PDF report
- [ ] Export processed CSV
- [ ] Export processed Excel
- [ ] Report history

### 4.5 Frontend Integration

- [ ] Integrasi streaming chat
- [ ] Integrasi event streaming
- [ ] Integrasi tool execution status
- [ ] Integrasi structured output
- [ ] Integrasi interactive charts
- [ ] Integrasi AI insight panel
- [ ] Integrasi human approval dialog
- [ ] Integrasi report generation
- [ ] Integrasi export functionality

### Expected Output

Agent memberikan respons secara real-time, menghasilkan
visualisasi dan laporan, serta meminta persetujuan pengguna
sebelum melakukan perubahan dataset.

### Phase Status

- [ ] Phase 4 Completed

---

## Phase 5 — Agent Control

### Objective

Meningkatkan kontrol, keamanan, validasi, dan keandalan agent.

### 5.1 Middleware

- [ ] Middleware fundamentals
- [ ] Prebuilt middleware
- [ ] Custom middleware
- [ ] Tool execution control
- [ ] Model call limits
- [ ] Tool call limits
- [ ] Retry mechanism
- [ ] Advanced error handling

### 5.2 Guardrails

- [ ] Input guardrails
- [ ] Output guardrails
- [ ] Tool input validation
- [ ] Tool output validation
- [ ] Prompt injection protection
- [ ] Restrict unsupported operations
- [ ] Prevent fabricated analysis results
- [ ] Secure tool execution

### 5.3 Data Security

- [ ] File type validation
- [ ] File size validation
- [ ] Dataset access control
- [ ] User data isolation
- [ ] Sensitive data handling
- [ ] API security
- [ ] Environment variable protection
- [ ] Rate limiting

### 5.4 Data Protection

- [ ] Preserve original dataset
- [ ] Create working dataset copy
- [ ] Human approval before deleting data
- [ ] Human approval before modifying data
- [ ] Dataset change history
- [ ] Activity logging

### Expected Output

Agent memiliki kontrol dan batasan yang jelas,
mampu menangani error, dan melindungi data pengguna.

### Phase Status

- [ ] Phase 5 Completed

---

## Phase 6 — Advanced Intelligence

### Objective

Mengembangkan kemampuan agent menggunakan retrieval,
external tools, multi-agent, dan integrasi sumber data.

### 6.1 Retrieval-Augmented Generation (RAG)

- [ ] Memahami RAG architecture
- [ ] Document loading
- [ ] Text splitting
- [ ] Embeddings
- [ ] Vector store
- [ ] Retriever
- [ ] Retrieval pipeline
- [ ] Setup Supabase pgvector
- [ ] RAG untuk dataset documentation
- [ ] RAG untuk data dictionary
- [ ] RAG response evaluation

### 6.2 Model Context Protocol (MCP)

- [ ] Memahami MCP architecture
- [ ] Setup MCP client
- [ ] Integrasi MCP server
- [ ] Menghubungkan external tools
- [ ] MCP tool calling
- [ ] MCP integration testing

### 6.3 Multi-Agent System

- [ ] Memahami multi-agent architecture
- [ ] Membuat Supervisor Agent
- [ ] Membuat Data Cleaning Agent
- [ ] Membuat Data Analysis Agent
- [ ] Membuat Visualization Agent
- [ ] Membuat Reporting Agent
- [ ] Implementasi agent routing
- [ ] Implementasi task delegation
- [ ] Implementasi agent communication
- [ ] Implementasi multi-agent state
- [ ] Multi-agent workflow testing

### 6.4 External Integrations

- [ ] Database integration
- [ ] Read-only SQL analysis
- [ ] External API integration
- [ ] Multiple dataset analysis
- [ ] Dataset merging
- [ ] Dataset joining

### Expected Output

Agent mampu membaca dokumentasi dataset, menggunakan
external tools, mengakses sumber data tambahan, dan
melakukan kolaborasi antar-agent.

### Phase Status

- [ ] Phase 6 Completed

---

## Phase 7 — Testing & Monitoring

### Objective

Memastikan seluruh fitur aplikasi berjalan dengan benar,
akurat, konsisten, dan dapat dipantau.

### 7.1 LangSmith

- [ ] Setup LangSmith
- [ ] LangSmith Studio
- [ ] Agent tracing
- [ ] Tool execution monitoring
- [ ] Token usage monitoring
- [ ] Response latency monitoring

### 7.2 Backend Testing

- [ ] Unit testing
- [ ] API testing
- [ ] Tool testing
- [ ] Database testing
- [ ] Authentication testing
- [ ] File upload testing
- [ ] Error handling testing

### 7.3 Agent Testing

- [ ] Agent response evaluation
- [ ] Tool selection evaluation
- [ ] Tool calling evaluation
- [ ] Data analysis accuracy testing
- [ ] Data preprocessing testing
- [ ] Memory testing
- [ ] Structured output testing
- [ ] Human-in-the-loop testing
- [ ] Guardrails testing
- [ ] RAG evaluation
- [ ] Multi-agent testing

### 7.4 Frontend Testing

- [ ] Component testing
- [ ] Responsive testing
- [ ] Navigation testing
- [ ] API integration testing
- [ ] Chat interface testing
- [ ] Dataset management testing
- [ ] Visualization testing
- [ ] Report export testing

### 7.5 Observability

- [ ] Error monitoring
- [ ] Performance monitoring
- [ ] Activity logs
- [ ] Evaluation report
- [ ] End-to-end testing
- [ ] Regression testing
- [ ] Bug fixing

### Expected Output

Seluruh fitur aplikasi berhasil diuji, hasil analisis
dapat diverifikasi, dan aktivitas agent dapat dipantau.

### Phase Status

- [ ] Phase 7 Completed

---

## Phase 8 — Production

### Objective

Menyiapkan aplikasi agar dapat digunakan, di-deploy,
dan dipresentasikan sebagai proyek portofolio.

### 8.1 Optimization

- [ ] Prompt optimization
- [ ] Tool execution optimization
- [ ] Token usage optimization
- [ ] Response time optimization
- [ ] Database query optimization
- [ ] Frontend performance optimization

### 8.2 Deployment

- [ ] Setup production environment
- [ ] Setup production environment variables
- [ ] Deploy frontend
- [ ] Deploy backend
- [ ] Setup production database
- [ ] Setup production storage
- [ ] Setup production authentication
- [ ] Setup production security
- [ ] Setup production monitoring

### 8.3 Final Validation

- [ ] Production smoke testing
- [ ] Final end-to-end testing
- [ ] Final feature validation
- [ ] Final security testing
- [ ] Final performance testing
- [ ] Final bug fixing

### 8.4 Portfolio Documentation

- [ ] Final README.md
- [ ] System architecture documentation
- [ ] API documentation
- [ ] Agent workflow documentation
- [ ] Database documentation
- [ ] User guide
- [ ] Project screenshots
- [ ] Demo video
- [ ] GitHub repository cleanup
- [ ] Final project report

### Expected Output

DataPilot AI siap digunakan, didemonstrasikan,
dan dimasukkan ke portofolio AI Engineer.

### Phase Status

- [ ] Phase 8 Completed

---

## 11. Development Milestones

| Milestone | Phase | Target |
|---|---|---|
| Milestone 1 | Phase 0-1 | Interactive Web Prototype |
| Milestone 2 | Phase 2-3 | Functional AI Agent |
| Milestone 3 | Phase 4-5 | Interactive and Secure Agent |
| Milestone 4 | Phase 6 | Advanced AI Agent |
| Milestone 5 | Phase 7-8 | Production-Ready Application |

---

## 12. Release Plan

### Version 1.0 — Basic Data Analyst

- Single AI Agent
- CSV and Excel Upload
- Dataset Preview
- Basic Data Preprocessing
- Basic Data Analysis
- Conversational Interface
- Basic Memory
- Authentication and Persistence

### Version 2.0 — Intelligent Data Analyst

- Advanced Data Analysis
- Interactive Visualization
- Streaming Response
- Structured Output
- Human-in-the-Loop
- AI Insight
- Report Generation
- Middleware and Guardrails

### Version 3.0 — Advanced Data Analyst

- Retrieval-Augmented Generation
- MCP Integration
- Multi-Agent System
- Database Integration
- External API Integration
- Advanced Monitoring
- Production Deployment

---

## 13. Estimated Timeline

| Phase | Activity | Duration |
|---|---|---|
| Phase 0 | Project Planning & Design | 1 Week |
| Phase 1 | Frontend Development | 3 Weeks |
| Phase 2 | Foundation | 4 Weeks |
| Phase 3 | Memory & State | 2 Weeks |
| Phase 4 | Advanced Interaction | 3 Weeks |
| Phase 5 | Agent Control | 2 Weeks |
| Phase 6 | Advanced Intelligence | 2 Weeks |
| Phase 7 | Testing & Monitoring | 2 Weeks |
| Phase 8 | Production | 1 Week |
| **Total** | **Project Development** | **20 Weeks** |

Timeline bersifat estimasi dan dapat disesuaikan berdasarkan
progress pembelajaran, kompleksitas fitur, dan hasil pengujian.

---

## 14. Proposed Project Structure

```text
datapilot-ai/
│
├── frontend/
│   ├── app/
│   ├── components/
│   ├── hooks/
│   ├── lib/
│   ├── types/
│   ├── public/
│   ├── package.json
│   └── next.config.ts
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   ├── agents/
│   │   ├── tools/
│   │   │   ├── data_management.py
│   │   │   ├── preprocessing.py
│   │   │   ├── analysis.py
│   │   │   ├── visualization.py
│   │   │   └── reporting.py
│   │   ├── services/
│   │   ├── schemas/
│   │   ├── database/
│   │   ├── memory/
│   │   ├── middleware/
│   │   ├── guardrails/
│   │   └── config/
│   └── tests/
│
├── data/
│   └── samples/
│
├── docs/
│   ├── architecture/
│   ├── requirements/
│   ├── workflows/
│   └── screenshots/
│
├── .venv/
├── .env
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
└── ROADMAP.md
```

Struktur folder dikembangkan secara bertahap sesuai phase.
Tidak semua folder harus dibuat pada awal development.

---

## 15. Environment Variables

Environment variables berikut akan digunakan secara bertahap
sesuai kebutuhan masing-masing phase.

```env
# AI Model
GOOGLE_API_KEY=

# LangSmith
LANGSMITH_API_KEY=
LANGSMITH_TRACING=false
LANGSMITH_PROJECT=datapilot-ai

# Supabase
SUPABASE_URL=
SUPABASE_SERVICE_ROLE_KEY=

# Frontend Public Configuration
NEXT_PUBLIC_SUPABASE_URL=
NEXT_PUBLIC_SUPABASE_ANON_KEY=
NEXT_PUBLIC_API_URL=http://localhost:8000
```

Gunakan satu file `.env` utama di root project dengan konfigurasi
loading yang sesuai untuk frontend dan backend.

Jangan menyimpan API key atau credentials asli di GitHub.
Gunakan `.env.example` sebagai template konfigurasi.

SUPABASE_SERVICE_ROLE_KEY hanya boleh digunakan pada backend
dan tidak boleh diekspos ke frontend.

---

## 16. Project Scope and Limitations

### In Scope

- Structured data
- CSV and Excel
- Data preprocessing
- Statistical analysis
- Data visualization
- Conversational AI
- AI insight
- Report generation
- Agent memory
- RAG and MCP
- Multi-agent system

### Out of Scope

- Large-scale big data processing
- Training machine learning models
- Deep learning model development
- Image and video analysis
- Complex predictive analytics
- Unrestricted arbitrary code execution

### Data Protection Rules

- Dataset asli tidak boleh diubah secara langsung.
- Pengolahan data dilakukan pada working copy.
- Operasi destruktif membutuhkan persetujuan pengguna.
- Dataset pengguna harus terisolasi.
- Hasil analisis harus berdasarkan perhitungan aktual.
- Agent tidak boleh mengarang hasil analisis.
- Percobaan ulang tools harus memiliki batas.
- Kegagalan analisis harus dijelaskan kepada pengguna.

---

## 17. Project Deliverables

- [ ] Interactive Web Application
- [ ] Functional Backend API
- [ ] AI Data Analyst Agent
- [ ] Data Management System
- [ ] Data Preprocessing Tools
- [ ] Data Analysis Tools
- [ ] Interactive Visualization
- [ ] AI Insight and Reporting
- [ ] Authentication and Database
- [ ] Agent Memory and State
- [ ] RAG Integration
- [ ] MCP Integration
- [ ] Multi-Agent System
- [ ] Security and Guardrails
- [ ] Testing and Monitoring
- [ ] Production Deployment
- [ ] Complete Project Documentation
- [ ] GitHub Repository
- [ ] Project Demo Video

---

## 18. Definition of Done

Proyek dinyatakan selesai apabila:

- Pengguna dapat melakukan registrasi dan login.
- Pengguna dapat mengunggah dan mengelola dataset.
- Agent mampu memahami instruksi bahasa natural.
- Agent mampu memilih dan menjalankan tools yang sesuai.
- Agent mampu melakukan pengolahan dan analisis data.
- Hasil analisis sesuai dengan perhitungan aktual.
- Agent mampu menghasilkan grafik dan insight.
- Pengguna dapat mengunduh laporan analisis.
- Riwayat percakapan dan analisis tersimpan.
- Data setiap pengguna terlindungi.
- Seluruh fitur utama telah diuji.
- Aplikasi berhasil di-deploy.
- Dokumentasi proyek tersedia secara lengkap.

---

## 19. Current Project Progress

| Phase | Status |
|---|---|
| Phase 0 - Project Planning & Design | In Progress |
| Phase 1 - Frontend Development | Not Started |
| Phase 2 - Foundation | Not Started |
| Phase 3 - Memory & State | Not Started |
| Phase 4 - Advanced Interaction | Not Started |
| Phase 5 - Agent Control | Not Started |
| Phase 6 - Advanced Intelligence | Not Started |
| Phase 7 - Testing & Monitoring | Not Started |
| Phase 8 - Production | Not Started |

### Current Focus

Phase 0 — Project Planning & Design

### Next Phase

Phase 1 — Frontend Development

---

## 20. References

- [LangChain Documentation](https://docs.langchain.com/)
- [LangGraph Documentation](https://docs.langchain.com/)
- [LangSmith Documentation](https://docs.langchain.com/)
- [Next.js Documentation](https://nextjs.org/docs)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Supabase Documentation](https://supabase.com/docs)
- [Pandas Documentation](https://pandas.pydata.org/docs/)
- [NumPy Documentation](https://numpy.org/doc/)
- [Plotly Documentation](https://plotly.com/python/)
- [Google Gemini API Documentation](https://ai.google.dev/gemini-api/docs)
- [Model Context Protocol](https://modelcontextprotocol.io/)

---

## 21. Author

Developed as an AI Engineering learning and portfolio project.

**Project Name:** DataPilot AI

**Focus:** AI Agent Development, Data Analysis,
Full-Stack Development, and Agentic AI Systems.

---

> DataPilot AI — Transforming raw data into meaningful insights
> through intelligent AI agents.