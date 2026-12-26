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
