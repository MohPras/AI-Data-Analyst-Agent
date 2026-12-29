# DataPilot AI — Intelligent AI-Powered Data Analysis & Hybrid Visual Workflow Platform

![alt text](image.png)

> AI Agent dan visual workflow untuk membersihkan, menganalisis, dan memvisualisasikan dataset melalui natural-language instruction.

![Status](https://img.shields.io/badge/Status-V1%20MVP%20Implemented-2ea44f)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-000000?logo=next.js&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-Orchestration-6f42c1)
![LangSmith](https://img.shields.io/badge/LangSmith-Optional%20Tracing-1f883d)

## Project Overview

DataPilot AI adalah project portofolio AI Engineering yang menggabungkan AI Agent berbasis LangChain/LangGraph, canonical workflow, centralized operator registry, deterministic validation, human approval, dan sequential execution.

Pengguna memilih dataset, memberi instruksi natural language atau menyusun workflow secara visual, meninjau validasi, menyetujui revision tertentu, lalu menjalankan workflow secara eksplisit.

## Project Status — V1 (MVP)

V1 telah diimplementasikan untuk local, single-user portfolio workspace. Backend dan frontend terhubung melalui Workflow API. LangSmith tracing optional dan disabled by default.

### Implemented

- AI Workflow Generation dan Regeneration.
- Manual Visual Workflow Builder.
- Intent Routing dan LangGraph Agent orchestration.
- Canonical WorkflowDefinition dan 32 workflow operators.
- Centralized validation untuk topology, dataset, operator, parameter, schema, references, output, dan execution readiness.
- Server-side human approval sebelum execution.
- Sequential Workflow Executor tanpa branching/parallel execution.
- Dataset preprocessing, analysis, interactive Plotly visualization, multiple charts, named analysis results, Workflow API, dan safe artifact downloads.
- Optional privacy-safe LangSmith Agent Tracing.

### Verified

- Backend non-PNG regression: **574/574 passed** pada baseline frontend/tracing terakhir yang terdokumentasi.
- Workflow Regeneration live verification: **15/15 passed**.
- LangSmith Agent Tracing live harness: **6/6 passed**.
- Frontend checks terdokumentasi: ESLint, TypeScript, dan Webpack production build passed.
- Manual browser testing: **29/29 passed** berdasarkan verifikasi pengguna.

Evidence tersebut tidak dimaksudkan sebagai klaim browser E2E universal atau production readiness.

### V1 Limitations

- Single-user local workspace.
- Workflow, approval, execution, dan result state masih in-memory dan dapat hilang ketika backend restart.
- Execution bersifat sequential; branching dan parallel workflow belum didukung.
- Gemini response tetap nondeterministic dan memerlukan validasi backend.
- Authentication, multi-user isolation, dan distributed locking belum tersedia.
- LangSmith tracing disabled by default dan bukan production monitoring system.

## Demo & Screenshots

Screenshot dan demo URL tidak dibuat secara artifisial. Jalankan aplikasi lokal untuk melihat workflow canvas, validation, approval, execution status, dataset preview, analysis results, charts, dan download actions.

## Key Features

| Area | Kemampuan V1 |
|---|---|
| AI Agent | Intent routing, workflow planning, clarification, safe rejection, regeneration |
| Workflow | Canonical nodes/edges, deterministic sequential topology, revision-aware proposals |
| Validation | Structural, dataset, operator, parameter, schema, result, chart, output, readiness |
| Safety | Server-side approval, stale revision guard, immutable accepted base, no arbitrary code execution |
| Data | CSV/Excel loading, missing-value handling, deduplication, type conversion, filtering, sorting |
| Analysis | Aggregation, group-by, statistics, correlation, calculated columns, analysis results |
| Visualization | Bar, line, pie/donut, scatter, dan Plotly chart artifacts |
| Frontend | React Flow canvas, node configuration, AI assistant, results panel, downloads |
| Observability | Optional privacy-safe LangSmith root/child agent traces |

## How It Works

```mermaid
flowchart LR
    U[User instruction or Manual Builder] --> F[Next.js Workflow UI]
    F --> API[FastAPI Workflow API]
    API --> G[LangGraph Agent]
    G --> P[Workflow Planner]
    P --> W[Canonical WorkflowDefinition]
    F --> M[Manual Workflow Submission]
    M --> W
    W --> V[Centralized Workflow Validator]
    V --> A[Explicit Approval]
    A --> E[Sequential Workflow Executor]
    E --> R[Dataset, Analysis, Chart, and Artifact Results]
```

## System Architecture

```mermaid
flowchart TD
    User[User] --> Frontend[Next.js + TypeScript]
    Frontend --> WorkflowAPI[FastAPI Workflow API]
    WorkflowAPI --> Agent[LangGraph Agent]
    Agent --> Planner[AI Workflow Planner]
    Planner --> Canonical[Canonical WorkflowDefinition]
    WorkflowAPI --> Registry[Centralized Operator Registry - 32 operators]
    Canonical --> Validator[Deterministic Workflow Validator]
    Validator --> Approval[Server-side Approval]
    Approval --> Executor[Sequential Workflow Executor]
    Executor --> Services[Dataset, Preprocessing, Analysis, Visualization Services]
    Services --> Outputs[Processed Dataset, Named Results, Plotly Charts]
    Agent -. optional, disabled by default .-> Tracing[LangSmith Agent Tracing]
```

## AI Agent Architecture

```mermaid
flowchart TD
    Input[User message + selected dataset] --> Route[Intent Router]
    Route --> Conversation[General Conversation]
    Route --> Generate[Generate Workflow]
    Route --> Modify[Regenerate Workflow]
    Route --> Clarify[Clarification]
    Generate --> Planner[Workflow Planner]
    Modify --> Context[Accepted workflow + revision context]
    Context --> Planner
    Planner --> Candidate[Workflow proposal]
    Candidate --> StaticValidation[Centralized validation]
    StaticValidation --> Proposal[Awaiting approval]
    Proposal --> Approval[Human approval]
    Approval --> Executor[Sequential executor]
```

## Workflow Operators

Registry menyediakan 32 operators untuk dataset source/output, preprocessing, analysis, dan visualization. Operator metadata dan parameter contract bersumber dari centralized registry, bukan frontend-only definitions.

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js, React, TypeScript, React Flow, Tailwind CSS |
| Backend | Python, FastAPI, Pydantic, Uvicorn |
| AI | LangChain, LangGraph, Google Gemini |
| Data | Pandas, NumPy, CSV/XLSX services |
| Visualization | Plotly |
| Validation | Pydantic dan deterministic workflow validator |
| Tracing | LangSmith SDK, optional and fail-open |
| Testing | Pytest, frontend schema tests, ESLint, TypeScript, Webpack build |

Supabase, RAG, MCP, Multi-Agent System, dan long-term persistence belum menjadi bagian V1 implementation.

## Getting Started

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Backend tersedia di `http://127.0.0.1:8000`; frontend di `http://localhost:3000`.

### LangSmith tracing (optional)

```bash
cd backend
LANGSMITH_TRACING=true python -m scripts.check_langsmith_connection
```

Tracing tetap disabled by default. Jangan commit `.env` atau credential.

## Testing & Validation

```bash
cd backend
python -m pytest tests/workflows -q
python -m pytest -q --ignore=tests/visualization/test_png_export_local.py
```

```bash
cd frontend
npm run lint -- --no-cache
npx tsc --noEmit
node tests/workflow-schema.test.mjs
node tests/workflow-config-validation.test.mjs
npx next build --webpack
```

Live Gemini verification bergantung pada environment dan tidak dijalankan otomatis oleh test suite.

## Development Roadmap

### V1 — Implemented MVP

Workflow generation, regeneration, manual builder, validation, approval, sequential execution, results, downloads, dan optional agent tracing.

### V2 — Planned

- Advanced Evaluation & Monitoring.
- Agent Control, Security, Middleware, dan Guardrails.
- Supabase Database & Storage Integration.
- Long-term Memory & Persistence.
- Streaming dan real-time execution.

### V3 — Planned

- Retrieval-Augmented Generation (RAG).
- Model Context Protocol (MCP).
- Multi-Agent System.
- Advanced Agentic Intelligence.
- Production readiness, authentication, dan multi-user deployment.

Detail roadmap: [ROADMAP.md](ROADMAP.md) dan [docs/PHASE_3_ROADMAP.md](docs/PHASE_3_ROADMAP.md).

## Documentation

- [docs/WORKFLOW_API.md](docs/WORKFLOW_API.md) — Workflow API endpoints dan contracts.
- [docs/WORKFLOW_ARCHITECTURE.md](docs/WORKFLOW_ARCHITECTURE.md) — canonical workflow architecture.
- [docs/WORKFLOW_PLANNER.md](docs/WORKFLOW_PLANNER.md) — AI planner dan regeneration.
- [docs/WORKFLOW_VALIDATOR.md](docs/WORKFLOW_VALIDATOR.md) — validation pipeline.
- [docs/WORKFLOW_EXECUTOR.md](docs/WORKFLOW_EXECUTOR.md) — sequential executor.
- [docs/WORKFLOW_STATE_CONTEXT.md](docs/WORKFLOW_STATE_CONTEXT.md) — state dan execution context.
- [docs/LANGGRAPH_AGENT_INTEGRATION.md](docs/LANGGRAPH_AGENT_INTEGRATION.md) — LangGraph orchestration.
- [docs/EVALUATION_TRACING_ARCHITECTURE.md](docs/EVALUATION_TRACING_ARCHITECTURE.md) — LangSmith dan evaluation architecture.
- [docs/FRONTEND_PROGRESS.md](docs/FRONTEND_PROGRESS.md) — frontend implementation evidence.

## Portfolio Note

DataPilot AI dikembangkan sebagai project pembelajaran dan portofolio AI Engineering. V1 ditujukan untuk local single-user demonstration, bukan deployment production multi-tenant.
