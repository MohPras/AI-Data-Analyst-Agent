# DataPilot AI — Workflow Design

## MVP

AI-generated dan Manual Builder menghasilkan shared workflow draft dengan satu
dataset source dan sequential edges. Backend contract dan approval akan mengatur
execution. Frontend draft configuration telah tersedia.

## Node Categories

- Input: Load Dataset, Dataset Information, Dataset Preview, Data Quality Check.
- Preprocessing: Handle Missing Values, Remove Duplicates, Select Columns, Filter Dataset, Save Processed Dataset.
- Analysis: Descriptive Statistics, Group By, Aggregation, Correlation, Trend, Distribution, Outlier Detection.
- Visualization: Generate Chart, Generate KPI, Generate Dashboard.
- Output: Generate Insight, Generate Report, Export Dataset, Export Analysis Results.

## Lifecycle

`pending -> awaiting approval -> running -> success | failed | skipped | cancelled`

## JSON Concept

```json
{
  "name": "Sales Analysis Workflow",
  "dataset_id": "sales",
  "nodes": [{ "id": "load", "type": "load_dataset", "parameters": {} }],
  "edges": [{ "source": "load", "target": "quality" }]
}
```

Schema validation dan execution backend adalah planned work. Frontend saat ini menggunakan mock workflow yang ditandai demo.
## Hybrid Workflow Enhancement

AI-generated workflow dan Manual Builder menggunakan satu shared draft state.
MVP bersifat sequential dan satu dataset source. Node configuration dirancang
sebagai dialog compact; tidak ada arbitrary code atau raw JSON execution UI.

## Phase 3.1 decisions

Stable IDs, typed parameters, result aliases, chart references, revision invalidation,
error propagation dan runtime checks mengikuti [WORKFLOW_ARCHITECTURE.md](WORKFLOW_ARCHITECTURE.md).
Daftar kategori di atas adalah target awal. Inventory MVP aktual adalah 1 Dataset
Source, 8 Preprocessing, 10 Analysis, 11 Visualization dan 2 Output operations.
