# Phase 3.4 — AI Workflow Planner

Phase 3.11 regeneration reuses this planner for complete workflow revisions.
Final verification: 15/15 full Live Gemini scenarios passed, 6/6 targeted live
scenarios passed, and dynamic chart identity regression passed 1/1.

Planner menerima instruksi natural language, stored dataset filename, metadata
dataset, bounded profiling, dan catalog dari centralized operator registry.
Planner meminta structured output typed `PlannerDraft`, lalu mengonversinya ke
canonical `WorkflowDefinition` Phase 3.2. Planner tidak mengeksekusi tool,
mengubah dataset, membuat artifact, atau memberikan approval.

Status hasil: `plan_generated`, `clarification_required`, `unsupported_request`
(status tersedia sebagai contract untuk provider/request policy berikutnya), dan
`planning_failed`. Unknown operator, response invalid, provider error, dan
dataset yang tidak tersedia menghasilkan hasil typed tanpa stack trace ke user.
Retry provider dibatasi maksimal dua percobaan.

## Refinement findings and fixes

Initial Live Gemini evidence: 8 scenarios, 3 passed dan 5 partial passed.
Temuan tersebut dicatat sebagai historical evidence. Retesting V2 menghasilkan
8 skenario: Remove Duplicates passed, Missing Values passed dengan catatan
optimasi, Calculated Column passed, Data Analysis partial, Visualization failed,
Complex Workflow failed, Unsupported Request passed dengan catatan konsistensi
status, dan Invalid Column passed dengan catatan penjelasan. Root causes yang
diperbaiki:

- Operand calculated column sebelumnya dapat keluar sebagai string; planner kini
  mengubah string yang cocok dengan kolom aktual menjadi `{type: "column", value: ...}`.
- Planner tidak memiliki lightweight topology guard; kini menolak branching,
  cycle, disconnected nodes, multiple source, dan chain yang tidak dimulai
  `load_dataset`.
- Canonical node sebelumnya tidak mengisi named result/chart references; planner
  kini memberi reference stabil berbasis node ID untuk producer yang relevan.
- Schema awareness hanya memeriksa kolom yang diketahui dan menambahkan hasil
  calculated/rename/select/drop secara berurutan. Parameter output filename tidak
  dianggap sebagai dataset column.
- Instruksi unsupported seperti arbitrary Python menghasilkan status
  `unsupported_request`; planner tidak menambahkan save/export tanpa output node
  dari structured response pengguna.

Automated refinement tests: **10 focused tests passed** dan regression non-PNG:
**270 passed**. Live Gemini Retesting V2 tetap pending. Planner tetap tidak
menebak strategi preprocessing, tidak menjalankan tools, dan
tidak melakukan full semantic validation Phase 3.5.

## Refinement V3

Aggregation contract kini dinormalisasi secara operator-scoped: `agg` atau
`agg_func` hanya diterima sebagai alias tidak ambigu untuk `operation` pada
operator yang memiliki parameter `aggregations`, lalu alias non-canonical
dihapus. Kombinasi alias yang bertentangan ditolak. Live checker juga memeriksa
required parameters, canonical aggregation operation, named result source, dan
invalid-column clarification; topology saja tidak lagi cukup untuk PASS.

Hasil automated V3: **20 focused tests passed**, **272 regression tests passed**,
`pip check` passed, dan `compileall app` passed. Live Gemini Retesting V3 belum
dijalankan dan tetap menjadi tanggung jawab pengguna.

Final audit evidence: Live Gemini Retesting V3 menghasilkan **7 PASS dan 1
FAIL**. Tujuh skenario memvalidasi intent alignment, canonical aggregation,
derived metric, named result schema, sequential topology, explicit multi-column
missing values, dan unsupported arbitrary Python. Invalid Column menghasilkan
`clarification_required` dengan `workflow: null`, sehingga aman secara fungsi;
limitas non-blocking-nya adalah explanation belum selalu menyebut nama kolom
invalid secara eksplisit.

Producer analysis memakai `result_reference` dengan `producer_node_id` producer,
sedangkan chart memakai `source_reference` ke nama result dan
`chart_reference` ke producer chart. Aggregation canonical backend menggunakan
`operation`; checker menolak output yang masih menyisakan `agg` atau `agg_func`.

Targeted V3 scenarios dapat dijalankan tanpa input manual:

```bash
python -m tests.workflows.live_test_workflow_planner --targeted-v3
```

Command ini tetap memanggil live Gemini dan sengaja belum dijalankan pada audit.

System prompt mewajibkan satu `load_dataset`, workflow sequential, operator dan
parameter dari registry, kolom aktual, structured operands, serta melarang kode
arbitrer dan klaim eksekusi. Dataset context dibatasi pada overview, quality, dan
maksimal 50 column profiles; seluruh DataFrame tidak dikirim ke LLM.

## Manual local test

Dari folder `backend` dengan virtual environment existing:

```bash
python -m tests.workflows.manual_test_workflow_planner
```

Alternatif jika package execution tidak digunakan:

```bash
PYTHONPATH=. python tests/workflows/manual_test_workflow_planner.py
```

Contoh prompt: `Bersihkan missing values pada quantity, hitung revenue dari
quantity dan price, lalu buat bar chart revenue per product.` Script menggunakan
Gemini yang terkonfigurasi dan hanya mencetak plan JSON. Live Gemini belum
dijalankan oleh audit ini.

Centralized structural, parameter, schema, and reference validation is now
implemented in Phase 3.5. Approval, execution context, executor, persistence,
and runtime-dependent result validation remain later milestones.

## Architectural audit

Root cause branching berulang adalah `PlannerDraft` sebelumnya menerima edges
yang dibentuk LLM, sehingga model masih dapat mengembalikan graph bercabang
meskipun prompt melarangnya. Planner kini memperlakukan urutan `nodes` sebagai
logical operator plan dan membangun edges deterministically sebagai chain
`node[i] -> node[i+1]` ketika draft tidak menyertakan edges. Jika LLM menyertakan
edges, backend memvalidasi bahwa edges tersebut persis sama dengan ordered chain;
branching, parallel, cycle, disconnected, atau reorder tetap ditolak dan tidak
dikonversi diam-diam.

Canonical `WorkflowDefinition` tetap digunakan sehingga Manual Builder dan AI
Planner memiliki contract yang sama. Validator pusat kini menjadi authority
untuk semantic validation setelah canonical construction. Planner retains only
planning-specific normalization and deterministic edge handling.

Automated focused tests: **23 passed**. Full backend regression non-PNG:
**275 passed**. `pip check` dan `compileall app` passed. Live Gemini tidak
dijalankan pada audit ini.

## Phase 3.4 Final Sign-off

Final architectural improvement retest oleh pengguna berhasil: **1 PASS, 0
FAIL**. Generated workflow memiliki 8 nodes dan 7 sequential edges: Load Dataset,
Remove Duplicates, dua Handle Missing Values, Calculated Column revenue, Group By
Analysis dengan `operation: sum` dan alias `total_revenue`, Bar Chart dari named
analysis result, lalu Save Processed Dataset.

Evidence tetap dipisahkan: focused planner + registry 23 passed, backend
regression non-PNG 275 passed, `pip check` passed, `compileall app` passed,
Live Gemini V3 7 PASS/1 FAIL, targeted regression 2 PASS/1 FAIL, dan final
architectural improvement retest 1 PASS/0 FAIL. Tidak ada klaim seluruh live
scenario dijalankan ulang.

Remaining non-blocking limitations: strategi missing values yang sama kadang
terpisah menjadi beberapa node; metadata/explanation dapat masih berbahasa
Inggris; invalid-column clarification belum selalu eksplisit; live LLM generation
tidak deterministik; full workflow validation dan actual execution belum tersedia.

Status: **Phase 3.4 Completed untuk cakupan MVP plan generation**. Phase 3.5
Workflow Validator kini Completed untuk cakupan MVP static validation.

## Targeted Regression Bug Fix

Targeted Live Gemini Regression menghasilkan Missing Values PASS, Parallel Multi
Dataset PASS, dan Sequential Revenue Workflow FAIL dengan error `Aggregation
operation is required.` Root cause-nya adalah nested aggregation contract belum
cukup eksplisit di prompt dan diagnostic validation belum menyebut lokasi
parameter. Planner kini mendokumentasikan `aggregations[index].column`, canonical
`operation`, dan optional `alias`. Error retry menyebut node ID, operator ID,
parameter path, serta expected contract. Alias `agg`/`agg_func` hanya
dinormalisasi bila tidak ambigu; operation tidak diisi otomatis jika ambigu.

Live testing tidak dijalankan ulang oleh audit ini. Automated focused tests:
**21 passed**; backend regression non-PNG: **273 passed**; `pip check` dan
`compileall app` passed. Ulangi hanya skenario yang gagal dengan:

```bash
python -m tests.workflows.live_test_workflow_planner --scenario "Targeted Sequential Revenue Workflow"
```

## Phase 3.5 integration follow-up

The canonical planner now forms `WorkflowDefinition` before it invokes the
central validator. Existing planner-side column and named-result validation was
removed to avoid conflicting working-frame vs named-result decisions. The
central validator checks chart columns against the explicit named result schema
and never falls back to the working dataset for an invalid or opaque source.
Group By result columns are predicted from `group_columns` and aggregation
aliases; structured analysis outputs are rejected as chart DataFrame sources;
data-dependent pivot schemas remain pending.

The deterministic edge regression's first fixture had empty required calculated
column and save parameters. It now supplies valid formula operands and output
filename, so the test measures edge generation while keeping validator rules
strict. Existing explicit branching/parallel rejection remains covered.

Final current-tree test evidence: focused planner/registry/validator/schema suite
132 passed; full backend non-PNG regression 384 passed, 0 failed, 0 skipped;
`pip check` and `compileall app` passed. No live Gemini test ran as part of Phase
3.5 validation.

## Phase 3.11 — Workflow Regeneration integration

Regeneration uses this planner rather than adding a second planning pipeline.
The regeneration service passes a bounded, explicitly untrusted base workflow,
schema-only dataset metadata, user instruction, and normalized feedback to
`WorkflowPlanner.plan()`. The planner retains its bounded correction retry and
the centralized validator remains authoritative. Backend code replaces the
candidate identity with the supplied workflow ID and `base_revision + 1`, then
validates it again before creating a fresh `awaiting_approval` proposal state.
Neither planner nor LangGraph regeneration executes workflow tools.

Current full non-PNG evidence: 561 passed, 0 failed, 0 skipped. A real Gemini
regeneration harness is available at
`backend/tests/workflows/live_test_workflow_regeneration.py`; it was compiled
but not run in this session. See [WORKFLOW_REGENERATION.md](WORKFLOW_REGENERATION.md)
for context limits and stale-state boundaries.
