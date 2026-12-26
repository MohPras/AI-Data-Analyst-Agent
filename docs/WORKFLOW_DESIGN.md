# DataPilot AI — Workflow Design

## MVP

MVP menggunakan AI-generated sequential workflow. Pengguna membuat atau memperbaiki workflow melalui prompt. Node dapat dipindahkan secara visual, tetapi logika, parameter, dan koneksi harus berasal dari workflow tervalidasi.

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
