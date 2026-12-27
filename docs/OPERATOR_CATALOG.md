# Operator Catalog

Typed catalog frontend disediakan sebagai metadata UI, bukan authoritative
backend registry. Workflow catalog berisi 32 operations: 1 Dataset Source, 8
Preprocessing, 10 Analysis, 11 Visualization, dan 2 Output. Backend inventory
tetap 41 tools: 5 Statistical, 5 Dataset Management, 9 Preprocessing, 10
Analysis, dan 12 Visualization.

Preprocessing, Analysis, Visualization, dan Output operators dipetakan ke tool
registry existing. Parameter final mengikuti backend schema; frontend catalog
menyediakan required fields, allowed values, input/output contract, dan dynamic
form metadata. Save Processed Dataset dan Export Chart hanya berubah kategori
UI, bukan backend registry.
Unknown atau unsupported parameter tidak boleh dikirim ke Agent Chat API.
# Final catalog audit

Frontend catalog contains 32 operations across five categories: Dataset Source
(1), Preprocessing (8), Analysis (10), Visualization (11), and Output (2).
The backend inventory of 41 tools remains unchanged. Dataset Source uses the
stored filename returned by the Dataset API and passes it into the shared draft
and AI Assistant request context.

The catalog is a frontend configuration surface only. It does not authorize
tool execution, validate workflows on the backend, or mutate datasets.

## Frontend sign-off

Hybrid Workflow Enhancement Completed. Frontend acceptance criteria Passed.
32 operations tersebar pada 5 kategori. Inventory existing berjumlah 41 backend tools.
Single/multi-column selectors, column type filtering, upstream schema prediction,
dan downstream configuration validation telah diselesaikan dalam scope frontend.
Named result dengan schema belum diketahui memakai Pending Validation sampai
runtime validation tersedia.

Evidence tercatat pada [HYBRID_WORKFLOW_TESTING.md](HYBRID_WORKFLOW_TESTING.md).
