# Shared Workflow Schema — Phase 3.2

Phase 3.2 Completed untuk structural Pydantic contract. AI Planner dan Manual
Builder menghasilkan `WorkflowDefinition` yang sama. Contract ini menyimpan
definisi dan metadata presentasi, tanpa runtime state atau result payload.

## Model

- `WorkflowDefinition` berisi `schema_version="1.0"`, `workflow_id`,
  `revision>=1`, `origin` (ai/manual), `metadata`, `dataset`, `nodes`,
  `edges`, dan optional `presentation`.
- `WorkflowNode` berisi unique `id`, stable `operator_id`,
  JSON-compatible `parameters`, optional `result_name`/`chart_name`,
  serta `result_reference` atau `chart_reference`.
- `DatasetReference.filename` adalah stored filename. `NamedResultReference`
  menunjuk name dan producer_node_id. `ChartArtifactReference` menunjuk
  producer_node_id dan optional chart_id.
- `presentation.nodes` hanya menyimpan posisi per node. Ini terpisah dari
  parameter dan tidak memengaruhi rencana eksekusi.

Contoh manual. AI menggunakan payload identik dengan `origin="ai"`.

```json
{
  "schema_version": "1.0",
  "workflow_id": "sales-flow",
  "revision": 1,
  "origin": "manual",
  "metadata": {"name": "Sales"},
  "dataset": {"filename": "sales.csv"},
  "nodes": [
    {"id": "load", "operator_id": "load_dataset", "parameters": {"filename": "sales.csv"}},
    {"id": "calc", "operator_id": "create_calculated_column",
     "parameters": {"new_column": "revenue", "operation": "multiply",
       "left": {"type": "column", "value": "quantity"},
       "right": {"type": "column", "value": "price"}}},
    {"id": "chart", "operator_id": "create_bar_chart",
     "parameters": {"x_column": "product", "y_column": "revenue"}}
  ],
  "edges": [{"source": "load", "target": "calc"}, {"source": "calc", "target": "chart"}],
  "presentation": {"nodes": {"chart": {"x": 320.0, "y": 140.0}}}
}
```

## Frontend mapping dan contract gaps

Frontend `draft.id` → `workflow_id`, `draft.name` → `metadata.name`,
`datasetFilename` → `dataset.filename`, `node.operator` → `operator_id`,
`node.parameters` → `parameters`, `node.position` → `presentation.nodes`.
`origin="hybrid"` dalam draft harus resolved menjadi `ai` atau `manual`
ketika definisi dibuat. `configured` dan frontend validation/approval status
tidak dibawa ke execution contract.

Calculated Column `left/right` harus berbentuk structured operand dict sesuai
service, misalnya `{"type":"column","value":"quantity"}`. Frontend draft yang
masih memakai string memerlukan adapter sebelum validasi structural. Chart
parameters berbeda menurut chart type: pie/donut memakai `names_column`/
`values_column`, histogram `column`, box `value_column`/`group_column`.
Operator-specific normalization dan allowed values ditetapkan oleh centralized
registry Phase 3.3. Named result alias diikat producer node serta execution
context. Chart reference diselesaikan ke chart_id aktual saat runtime.

`schema_version` memilih format contract dan saat ini hanya menerima 1.0.
`revision` meningkat pada perubahan semantic workflow dan diperlukan untuk
approval binding di milestone berikutnya. Struktur ini tidak menyimpan hash
dataset atau approval record.

## Validation boundaries

Pydantic memeriksa required/type, extra fields, nonempty IDs, revision, versi,
JSON-compatible parameter values (termasuk nested non-finite), duplicate node
IDs, dan edge endpoint IDs. Empty parameters atau edges bisa lolos structural
validation sebagai draft. Validitas operator, topology sequential, dataset
existence, column type, result availability, dan execution readiness belum
diputuskan schema ini. Arbitrary executable code tidak memiliki field contract
dan tidak boleh dieksekusi. Backend registry/validator harus menolak unknown
operator dan parameter pada tahapan berikutnya.

## Testing aktual

`python -m pytest tests/workflows/test_workflow_schema.py -q`: 15 passed.
Combined regression non-PNG untuk api, analysis, visualization, preprocessing,
dataset dan workflows: 252 passed, 0 failed, 0 skipped.
`python -m pip check`: passed. `python -m compileall app`: passed.
Dua PNG tests lokal sebelumnya tetap evidence historis, tidak dijalankan ulang.
Testing menggunakan virtual environment existing. Tidak ada Gemini request.

Phase 3.3 centralized registry siap dimulai setelah instruksi berikutnya.
