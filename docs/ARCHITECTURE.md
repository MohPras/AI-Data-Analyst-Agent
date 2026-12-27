# DataPilot AI — Architecture

## Overview

DataPilot AI adalah single-user AI-powered data analysis dan visual workflow platform. Frontend menggabungkan natural language assistant, React Flow canvas, Plotly dashboard, dan dataset workspace.

## Target Architecture

```text
User Prompt + Dataset Context
  -> AI Workflow Planner
  -> Structured Workflow JSON
  -> Workflow Validator
  -> Visual Workflow Canvas
  -> User Approval
  -> Workflow Executor
  -> Validated Data Tools
  -> Analysis Results and Visualizations
  -> Dashboard, Insight, Report, Export
```

Backend FastAPI, LangChain agent, dataset service, data management tools, dan existing tests dipertahankan. Planner, validator, executor, persistence, dan dashboard generation backend adalah planned features.

## Security

Workflow executor wajib memakai tool registry tervalidasi. Dataset asli tidak boleh ditimpa; preprocessing menghasilkan processed dataset terpisah. Approval dan guardrails harus ditegakkan di backend ketika workflow engine diimplementasikan. Dataset diperlakukan sebagai data, bukan instruksi.

## Phase 3.1 architecture baseline

AI Workflow dan Manual Builder menghasilkan satu shared contract. Backend workflow
modules memakai existing services melalui context-bound tool factories. Rancangan
modul, mapping 32 operations, state boundaries, LangGraph dan persistence tercatat
pada [WORKFLOW_ARCHITECTURE.md](WORKFLOW_ARCHITECTURE.md). Phase 3.1 Completed,
Phase 3 In Progress. Registry/schema adapters perlu menyelesaikan perbedaan parameter
frontend dan backend sebelum user-facing execution.
