# Phase 3.7 — Sequential Workflow Executor

Status: **Completed untuk cakupan backend MVP**. Executor menjalankan workflow
canonical secara berurutan melalui existing registry dan services. Eksekusi
ditolak secara default sampai ada trusted authorization verifier; Phase 3.7
belum menyediakan approval issuer, approval API, atau UI.

## Architecture

`backend/app/workflows/executor.py` berisi:

- `SequentialWorkflowExecutor`: pemeriksaan preconditions, atomic execution
  claim, node lifecycle, fail-fast handling, dan final state.
- `OperatorExecutionAdapter`: adapter dispatch satu node ke metadata dan binding
  pada `registry.py`.
- `ExecutionAuthorizationVerifier`: protocol untuk trusted approval boundary.
- `DenyAllAuthorizationVerifier`: default yang menolak setiap run.

Input tetap berupa `WorkflowDefinition`, `WorkflowValidationResult`, dan
`WorkflowExecutionContext`. AI Planner dan Manual Builder tidak memiliki engine
terpisah. Urutan node berasal dari edge topology yang telah divalidasi; node
array order dan visual position tidak dipakai untuk menentukan urutan.

`Load Dataset` tidak dipanggil ulang: `initialize_execution_context()` telah
membuat satu isolated `PreprocessingContext` yang memuat sumber dataset. Node
Load Dataset mencatat summary dan operation history dari context tersebut.
Operator lainnya dipanggil melalui `resolve_tool_binding()` dan LangChain
`invoke()`; seluruh business logic tetap berada pada existing tools/services.

## Execution and safety boundary

Execution memerlukan seluruh kondisi berikut sebelum node pertama berjalan:

1. State berstatus `approved`, approval reference cocok dengan workflow
   revision dan validation fingerprint.
2. Validation result berstatus `valid`, identitas/revision/fingerprint cocok.
3. Snapshot WorkflowDefinition dan graph-derived order cocok dengan state.
4. Current dataset metadata fingerprint sama dengan fingerprint saat validation.
5. Trusted injected verifier memberikan authorization.

Verifier default adalah deny-all. Tidak ada `force_run`, implicit approval,
public API, approval issuer, atau production verifier pada tahap ini. Integration
tests menginjeksi verifier fixture yang hanya berada di `tests/workflows`; fixture
itu tidak menjadi mekanisme approval aplikasi. `ApprovalReference` sendiri bukan
bukti kriptografis. Jangan menerima approved state JSON langsung dari client.

Executor mengklaim state sekali menggunakan lock per execution context, lalu
menjalankan satu node pada satu waktu. Error node disanitasi menjadi structured
`EXECUTION.OPERATOR_FAILED`; node berikutnya ditandai skipped. Tidak ada retry,
resume, branching, parallel, atau arbitrary code execution.

## Registry coverage

Adapter mencakup semua **32 registered operations** melalui satu generic dispatch
path:

| Category | Operations | Dispatch |
|---|---:|---|
| Dataset Source | 1 | Existing context load (tidak membaca ulang) |
| Preprocessing | 8 | Existing context-bound preprocessing tools |
| Analysis | 10 | Existing context-bound analysis tools; named result diberi workflow alias |
| Visualization | 11 | Existing chart tools; logical chart ID dipetakan ke runtime artifact ID |
| Output | 2 | Existing processed-dataset save dan chart export tools |

Registry/binding coverage test memastikan seluruh 32 metadata entries mempunyai
binding yang dapat di-resolve. Tool/service contracts tetap menjadi sumber
parameter validation. Tidak ada duplicated pandas operations.

## State and artifacts

Perubahan DataFrame hanya oleh tool yang memang mengubah working dataset.
Analysis results berada pada `PreprocessingContext` named-result registry dan
tidak mengganti working DataFrame. Chart creation menghasilkan actual Plotly
artifact di context. Logical chart references dari WorkflowDefinition dipetakan
ke chart ID runtime sehingga update/export downstream memakai artifact yang
benar.

Save Processed Dataset menulis file baru dengan service UUID filename dan
register `ProcessedDatasetReference`. Export Chart JSON/PNG memakai existing
chart service dan mencatat execution-owned export reference. State hanya menyimpan
bounded metadata, bukan DataFrame, Plotly payload, binary bytes, atau absolute
filesystem path. Runtime objects tetap berada di execution context.

Eksekusi tidak transaksional. Jika node sesudah save/export gagal, file dan chart
artifact yang sudah berhasil dibuat tetap ada; workflow state menjadi `failed`
dan downstream nodes `skipped`. Tidak ada rollback atau cleanup lintas node.
Failed run tidak dilaporkan sebagai seluruh output berhasil.

## Actual E2E evidence

Pytest menjalankan actual existing services/tools pada salinan sementara
`sales_dirty.csv`, dengan original, processed, dan chart directories terisolasi.
Expected data dihitung terpisah memakai Python `csv` dan `statistics`, lalu
dibandingkan dengan hasil executor.

| Measurement | Independently expected | Observed |
|---|---:|---:|
| Source rows | 12 | 12 |
| Duplicate rows removed | 2 | 2 |
| Rows after deduplication | 10 | 10 |
| Median quantity | 3 | 3 |
| Median price | 450,000 | 450,000 |
| Remaining missing quantity/price | 0 / 0 | 0 / 0 |
| Headset revenue | 2,700,000 | 2,700,000 |
| Keyboard revenue | 3,150,000 | 3,150,000 |
| Laptop revenue | 25,500,000 | 25,500,000 |
| Monitor revenue | 8,400,000 | 8,400,000 |
| Mouse revenue | 2,250,000 | 2,250,000 |

Both AI-origin and Manual-origin workflow cases completed the same eight nodes:
Load Dataset → Remove Duplicates → Handle Missing Values → Calculated Column →
Group By Analysis → Bar Chart → Export Chart JSON → Save Processed Dataset.
The processed CSV was read back and compared with the working DataFrame; chart
trace x/y values and exported JSON were compared with independent grouped totals.
All test output directories were temporary. The original fixture copy was
SHA-256 identical before and after each E2E case.

A dedicated multi-visualization E2E also completed eight nodes: Load Dataset →
Group By Analysis → Bar Chart → Horizontal Bar Chart → second Bar Chart → Update
Chart Configuration → Export the horizontal chart → Export the second bar chart.
All three charts consumed the named `product_prices` result. The runtime chart
IDs were unique and retained their individual producer-node references; updating
the first chart left the other two configurations unchanged. Each export JSON
contained the chart ID and type selected by its own export node. The final state
contained all three chart references and both export references, and the working
DataFrame matched its pre-visualization snapshot exactly.

Commands from `backend/`:

```bash
# Actual isolated AI + Manual E2E execution; prints expected/observed values.
python -m pytest tests/workflows/test_sequential_executor.py -k actual_sequential_workflow_end_to_end -v -s

# Multi-chart identity, named-result, update/export targeting, and data immutability.
python -m pytest tests/workflows/test_sequential_executor.py -k multiple_charts_named_results_updates_and_exports -v -s

# All focused executor, state, validator, planner, registry, and schema checks.
python -m pytest tests/workflows/test_sequential_executor.py tests/workflows/test_execution_state.py tests/workflows/test_execution_context.py tests/workflows/test_state_transitions.py tests/workflows/test_validation_types.py tests/workflows/test_workflow_validator.py tests/workflows/test_workflow_planner.py tests/workflows/test_operator_registry.py tests/workflows/test_workflow_schema.py -q
```

The existing AI/Manual E2E terminal output now includes each node's execution
status, working dataset summary, actual named analysis result reference, every
chart/export reference, and processed dataset artifact reference. Run with `-s`
to see these details and the independently calculated expected values.

Focused executor tests: **12 passed**. Combined focused workflow/state suite:
**187 passed**. Full backend non-PNG regression: **424 passed, 0 failed,
0 skipped**. `pip check`, `compileall app`, and `git diff --check` passed. A
SHA-256 comparison found **41 original and processed storage files unchanged**.
No Gemini API was called. PNG export via this executor was not run in the Codex
environment; actual JSON export was exercised. Existing local PNG/Kaleido
evidence remains separate.

## Limitations and next milestone

- No trusted production authorization verifier or human approval service exists.
  Without an injected trusted verifier, execution fails closed. The test fixture
  must never be wired into an application runtime.
- No public execution API, persistence, distributed manager, LangGraph, retry,
  resume, cancellation endpoint, or cross-process recovery exists.
- Metadata fingerprint is not a content hash; same-size/same-mtime replacement
  could evade stale detection. A dataset can also change after the pre-run
  identity check while a long execution is underway.
- Pandas resource checks remain post-parse; parsing timeout and granular memory
  quotas are deferred. PNG export may require local Chrome/Kaleido setup.
- Outputs are non-transactional; already-produced artifacts remain after a later
  node fails.
- Runtime service failures can still happen after static validation. The
  executor reports safe failure metadata, not a runtime success guarantee.

Phase 3.8 — LangGraph Project Setup is Next. This phase does not add LangGraph,
approval enforcement, persistence, frontend integration, or production security.
