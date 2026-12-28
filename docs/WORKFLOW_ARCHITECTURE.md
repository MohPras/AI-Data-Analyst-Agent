# Workflow Architecture

Phase 3.11 is Completed and Live Verified for the MVP scope. Full Live Gemini
regeneration passed 15/15, targeted live testing passed 6/6, dynamic chart
identity regression passed 1/1, and the final backend non-PNG regression passed
561/561. Regeneration preserves the accepted base, increments revision once,
returns a fresh `awaiting_approval` proposal, and invokes no executor or
workflow operator.

Current backend flow: LangGraph intent routing → existing assistant or Workflow
Planner → shared `WorkflowDefinition` → centralized Validator → proposal state
`awaiting_approval`. A separate Phase 3.7 executor exists behind a trusted,
fail-closed authorization verifier, but LangGraph does not invoke it. Production
approval, public execution integration, persistence, and memory remain planned.

Workflow modification and Workflow Regeneration share one Phase 3.11 pipeline.
The pipeline binds a candidate to a supplied workflow snapshot/revision, adds
bounded untrusted feedback/context, reuses `WorkflowPlanner`, assigns identity
and revision in backend code, then calls the centralized validator. A valid
candidate receives a fresh `awaiting_approval` proposal state. It does not call
the executor or create artifacts. Exact contracts, limits, and test evidence are
in [WORKFLOW_REGENERATION.md](WORKFLOW_REGENERATION.md).

AI-generated dan manual draft menggunakan shared state yang mencakup dataset
reference, nodes, edges, parameters, revision, validation, dan approval status.
Frontend state bukan authorization dan tidak boleh mengaktifkan execution.
# Hybrid frontend audit note

The current frontend provides an AI Workflow/Manual Builder shell, shared draft
state, a five-category operator library, node configuration popup, dataset
selection, and a read-only AI Assistant context. It does not yet call the backend
Workflow Planner or Validator from the workspace and deliberately stops before
approval, executor, persistence, memory, and real execution.

The current canvas allows node connections for draft visualization. Backend
validator/executor determine sequential ordering and enforce the authorization
boundary; frontend canvas state itself is never authorization.

## Frontend sign-off Completed

Frontend memprediksi schema berdasarkan metadata sumber, edges, operator, dan
saved parameters. Read-only analysis mempertahankan working dataframe schema.
Validasi konfigurasi menghitung status per node dan menampilkan alasan pada dialog.
Draft menyimpan parameter dalam state workspace. Persistent storage masih planned.
Manual browser testing 29/29 dan automated testing 20/20 mendukung frontend sign-off.

Pada saat frontend sign-off, kemampuan backend berikut berada di luar
acceptance criteria frontend yang telah lulus. Status backend terkini dicatat
sesudah daftar ini.

- User-facing state, executor, dan workflow execution integration.
- LangGraph integration, Memory & Persistence.
- Production backend approval enforcement dan user-facing execution integration.
- Runtime validation untuk data-dependent results yang schema-nya belum diketahui.

Pada saat frontend sign-off, backend workflow intelligence belum diimplementasikan.
Backend kini memiliki planner, validator, state foundation, executor MVP, dan
LangGraph orchestration (Phase 3.2–3.10). Frontend tetap tidak menjalankan
workflow; LangGraph execution intent diblokir dan production approval belum ada.

## Phase 3.1 — Architecture & Project Setup — Completed

Keputusan berikut merupakan rancangan implementasi berdasarkan source yang tersedia.
Scope 3.1 selesai melalui review dan penetapan struktur modul. Implementasi modul
dimulai pada tahap selanjutnya. Phase 3 berstatus In Progress.

### Alur bersama

AI prompt → planner → shared workflow contract.
Manual configuration → draft adapter → shared workflow contract.
Keduanya → registry → validator → revision tersimpan → backend approval →
execution context → sequential executor → existing tools → results/artifacts.

MVP memiliki satu dataset source dan satu jalur sequential. Validator menentukan
urutan dari edges, menolak cycle, branching, merge, disconnected node, duplicate
ID, serta referensi hasil yang mendahului producer. Posisi visual hanya metadata UI.

### Komponen existing dan pemakaian kembali

| Source | Pemakaian |
|---|---|
| services/dataset_service.py | Resolve stored filename, path validation, CSV/XLSX loader |
| services/dataset_profiling_service.py | Dataset context read-only untuk planner |
| services/preprocessing_context.py | Salinan original/working DataFrame, history, named results, chart artifacts |
| tools/preprocessing.py | Factory dan registry 9 tools terikat context |
| tools/analysis.py | Factory dan registry 10 tools, calculated column mengubah working frame |
| tools/visualization.py | Factory dan registry 12 tools, chart artifacts dan export |
| agents/data_analyst.py | Conversational agent dengan 5 statistical dan 5 dataset tools |
| schemas/analysis.py dan visualization.py | Referensi kontrak preview, result_name/chart_name dan bounded responses |
| api/v1/endpoints/analysis.py dan visualization.py | Referensi binding alias hasil dan artifact, error handling |
| frontend/types/workflow.ts | Draft ID, origin, revision, nodes, edges, parameter dan posisi |
| frontend/lib/workflow-schema.ts | Prediksi frontend dari edges, unknown schema menghentikan propagasi |
| frontend/lib/workflow-config-validation.ts | Umpan balik konfigurasi pada predicted schema |

Inventory existing 41 tools terdiri dari 5 statistical + 5 dataset + 9 preprocessing
+ 10 analysis + 12 visualization. Conversational agent memakai 10 tools.
Business logic tetap berada pada services dan tool factories.

### Proposed module structure

Semua path berikut adalah rencana. File dibuat saat memiliki implementasi yang diperlukan.

| Path di backend/app | Responsibility |
|---|---|
| schemas/workflow.py | Versioned Pydantic contract, typed parameters, references, request/result metadata |
| workflows/registry.py | Metadata operator, schema parameter, input/output kind, binding tool factory |
| workflows/planner.py | Prompt dan dataset profile menjadi draft terstruktur |
| workflows/validator.py | Validasi contract, graph, dataset, references, parameter dan runtime schema |
| workflows/state.py | Status, revision, approval, node progress dan metadata JSON |
| workflows/context.py | Membungkus PreprocessingContext per execution, alias dan artifact ownership |
| workflows/executor.py | Jalankan validated sequential plan, history, failure dan cancellation |
| workflows/approval.py | Validasi approval terhadap revision dan snapshot yang tepat |
| graphs/types.py | Typed intent, invocation input/output, dan LangGraph TypedDict state |
| graphs/intent_router.py | Structured LLM intent classification |
| graphs/workflow_agent.py | Compiled StateGraph, conditional routes, dan adapters ke existing capabilities |
| memory/ | Short-term dan long-term memory adapters sesuai tahap implementasi |

### Shared contract dan references

Contract direncanakan memiliki schema_version, workflow_id, revision, origin,
dataset reference, nodes, edges, serta metadata UI. Node memiliki stable operator_id,
typed parameters, source reference dan output aliases. ID operator mengikuti catalog.
Backend menetapkan status validasi dan approval sendiri.

Dataset diselesaikan melalui stored filename dan loader existing saat execution.
Approval mengikat dataset identity/fingerprint, normalized plan, registry/schema
version dan revision. Perubahan parameter, dataset, edges atau operator membatalkan
approval. Perubahan posisi visual tidak mengubah execution plan.

Satu execution memperoleh PreprocessingContext baru. Frame berada di process memory.
State/checkpoint hanya memuat metadata dan reference, sehingga DataFrame, LLM client,
tool instances dan secret tidak ikut diserialisasi. Read-only analysis menyimpan
named result terpisah. Full result tetap internal, response menggunakan bounded
preview. Alias hasil diikat ke producer node dan execution ID, dengan duplicate alias
ditolak. Visualization source_reference hanya boleh menunjuk DataFrame result yang
sudah tersedia. Chart references diikat ke producer node lalu resolved ke chart_id
pada context yang sama. Runtime validation diperlukan setelah output aktual tersedia.

### Mapping 32 operations

Load Dataset adalah source resolver yang membuat context. Delapan preprocessing
operations berikut bind ke tools/preprocessing.py dengan ID identik.

- handle_missing_values, remove_duplicates, convert_data_type, rename_columns.
- select_columns, drop_columns, filter_dataset, sort_dataset.

Sepuluh analysis operations bind ke tools/analysis.py dengan ID identik.

- descriptive_statistics, aggregate_dataset, group_by_analysis, create_calculated_column.
- correlation_analysis, trend_analysis, detect_outliers, ranking_analysis.
- frequency_analysis, pivot_table_analysis.

Sebelas visualization operations bind ke tools/visualization.py dengan ID identik.

- create_bar_chart, create_horizontal_bar_chart, create_line_chart, create_area_chart.
- create_pie_chart, create_donut_chart, create_scatter_plot, create_histogram.
- create_box_plot, create_heatmap, update_chart_configuration.

Dua Output operations adalah save_processed_dataset dari preprocessing factory
dan export_chart dari visualization factory. Total 31 tools + 1 source operation.

### Temuan kontrak dan risiko integrasi

- Frontend calculated operands saat ini string kolom. Backend membutuhkan dict
  dengan type/value. Adapter harus melakukan konversi eksplisit dan menolak input ambigu.
- Catalog chart memakai x_column/y_column untuk seluruh jenis. Backend pie/donut
  memakai names_column/values_column, histogram memakai column, box memakai
  value_column/group_column, heatmap memakai mode/columns. Registry harus
  menjadi sumber schema form pada integrasi berikutnya.
- Catalog correlation menawarkan kendall, sedangkan service mendukung pearson/spearman.
  Allowed values wajib diverifikasi terhadap service, selain tool argument schema.
- Form aggregations berupa teks, backend membutuhkan list of dict. Required/default,
  boolean, null, empty selection dan numeric values perlu normalization bertipe.
- Context menyimpan analysis result berdasarkan nama operation. Repeated operation
  dapat menimpa entry. Executor perlu menangkap hasil dan mengikat alias unik segera.
- get_analysis_result mengembalikan object langsung, sedangkan chart getter memakai
  deepcopy. Context wrapper harus membatasi mutasi hasil dan ownership.
- reset() menghapus working history tetapi tidak membersihkan results/artifacts.
  Lifecycle execution memakai context baru agar hasil lama tidak terbawa.
- Dataset read limits diperiksa setelah parsing Pandas. Timeout dan quota resource
  perlu dirancang sebelum membuka execution untuk penggunaan luas.
- Preview endpoints bersifat request-local. Response preview tidak cukup untuk
  memulihkan full execution context.

### Approval, errors dan data integrity

Original dataset immutable. Semua transformasi memakai working copy per execution.
Registry hanya menerima operator allowlisted dengan parameter schema eksplisit.
LLM menghasilkan structured draft. Arbitrary generated Python tidak dijalankan.
Frontend validation menjadi feedback pengguna. Backend melakukan validasi sebelum
approval dan runtime checks sebelum setiap node.

User-facing execution tetap gated sampai backend approval enforcement tersedia.
Internal executor tests menggunakan context dan storage terisolasi. Mutation tools
tidak ditambahkan ke conversational agent. Approval wajib invalid setelah perubahan
execution plan. Persist processed dataset memakai service existing dengan file baru.

Failure menghentikan jalur sequential, node berikutnya marked skipped. Cancellation
diperiksa antar-node. Response error memakai node ID, safe code dan request ID.
Retries untuk save/export memerlukan idempotency tracking agar artifact tidak
terduplikasi. History hanya mencatat operasi sukses dan failure metadata terpisah.
Public error mengikuti error handler existing tanpa internal path.

### LangGraph, memory dan persistence

requirements.txt mencatat langchain 1.7.1, langgraph 1.3.6,
langgraph-checkpoint 4.4.2 dan langgraph-prebuilt 1.2.0. LangGraph 1.3.6 telah
digunakan dari environment existing tanpa dependency upgrade. Focused graph
tests 13 passed, workflow tests 200 passed, backend non-PNG regression 437
passed; pengguna mengonfirmasi local Live Gemini routing 9/9 passed.

LangGraph Phase 3.8–3.10 mengatur intent routing, reuse planning/validation,
dan proposal state. Graph nodes mendelegasikan domain logic ke workflow modules.
Execution intent diblokir; workflow valid menghasilkan state `awaiting_approval`
dan tidak memanggil executor. Belum ada approval interrupt/resume, execution
orchestration, checkpointer, atau durable runtime context. Kelanjutan setelah
trusted approval harus mengecek ulang revision dan approval. Current graph
stateless dan belum menyimpan short-term conversation memory. Session/checkpoint
state dan storage prerequisites ditempatkan pada Phase 3.14; long-term memory
tetap di Phase 3.15 dan harus scoped serta provenance-aware. Context engineering
untuk workflow regeneration dibatasi pada Phase 3.11; broader conversational
context engineering masih planned.
Supabase nantinya menyimpan metadata workflow, checkpoint references, dataset,
artifact, history dan memory sesuai ownership. Storage failure tidak boleh menghasilkan
status success. Persisted context direhidrasi dari trusted references atau replay
terkendali, tanpa menganggap JSON checkpoint memuat DataFrame aktif.

### Acceptance criteria dan sequence

3.1 selesai ketika review reuse, mapping 32 operations, module ownership, contract
gaps, state boundaries dan approval decisions terdokumentasi. Selanjutnya 3.2
menetapkan shared schema serta acceptance tests untuk kedua mode. Registry/planner/
validator telah dibangun setelah contract. State/context dan executor tersedia
sebagai backend MVP; actual production execution tetap fail-closed sampai ada
trusted approval boundary.
Evidence frontend sebelumnya 29/29 manual dan 20/20 automated tetap historical.

## Phase 3.4 planner

`app/workflows/planner.py` mengambil bounded dataset profile, meminta typed
structured output, lalu mengonversinya ke canonical `WorkflowDefinition`.
Planner hanya menghasilkan plan dan tidak menjalankan tools. Detail safety
boundaries dan manual testing tersedia di [WORKFLOW_PLANNER.md](WORKFLOW_PLANNER.md).
Refinement menambahkan sequential topology guards, structured calculated
operands, upstream column propagation, dan canonical result/artifact references.

Phase 3.4 final sign-off: MVP planner tervalidasi melalui final user Live Gemini
architectural retest 1 PASS/0 FAIL. Ini tidak berarti seluruh historical live
scenarios dijalankan ulang. Workflow Validator selesai pada Phase 3.5; executor
selesai pada Phase 3.7, sementara approval issuer, persistence, dan sebagian
runtime-dependent validation tetap planned.

## Phase 3.5 — Workflow Validator — Completed (MVP)

`backend/app/workflows/validator.py` is the deterministic shared backend
validation entry point for canonical `WorkflowDefinition`. Structural/dataset,
operator/parameter, upstream schema/type, named result/chart references, output,
and readiness checks are implemented. It reuses registry metadata and existing
service validators, never executes tools, and does not grant human approval.
Named result schemas distinguish DataFrame results from structured results;
data-dependent pivot schemas return pending instead of invented columns.
Implementation and exact testing evidence are documented in
[WORKFLOW_VALIDATOR.md](WORKFLOW_VALIDATOR.md).

Focused validator/schema/planner/registry tests at the 3.5 sign-off: 132 passed.
Full backend non-PNG regression at that sign-off: 384 passed. `pip check`,
`compileall app`, and 41 dataset-file SHA-256 comparison passed.

## Phase 3.6 — Workflow State & Execution Context — Completed (MVP)

`backend/app/workflows/execution_state.py` defines serializable workflow/node
states, validation and approval references, progress, structured errors, and
execution-scoped result/artifact references. `state_transitions.py` enforces
metadata-only lifecycle and sequential node transitions. `execution_context.py`
initializes a fresh existing `PreprocessingContext` per proposal, binds it to
the exact workflow revision and dataset metadata fingerprint, and keeps runtime
objects outside serializable output state. Initialization ends at
`awaiting_approval`; the separate Phase 3.7 executor consumes only a trusted
approved state, and LangGraph does not call that executor.

Focused state/context plus workflow regression: 175 passed. Full backend non-PNG
regression: 412 passed, 0 failed, 0 skipped. `pip check`, `compileall app`, and
SHA-256 comparison of all 41 dataset files passed. Details and limitations are
in [WORKFLOW_STATE_CONTEXT.md](WORKFLOW_STATE_CONTEXT.md).

## Phase 3.7 — Sequential Workflow Executor — Completed (MVP)

`backend/app/workflows/executor.py` dispatches canonical nodes through the
central registry, uses graph-derived order, binds the exact validator result,
workflow revision and current dataset metadata, and uses the isolated context
from Phase 3.6. It executes existing tools, manages named result and runtime
chart IDs, registers processed/exported file references, updates node state, and
fails fast with downstream nodes skipped. AI-origin and Manual-origin workflows
use the same executor.

Authorization is fail-closed: the default verifier denies, and only an injected
trusted verifier can claim an already-approved state. The repository has no
production approval issuer, HTTP execution API, or user approval UI. Test-only
authorization exists only in workflow tests. The executor contains no arbitrary
code execution, retries, resume, parallel path, or rollback. Files/artifacts
created before a later failure can remain.

Actual isolated E2E ran preprocessing, calculated revenue, group-by, named-result
bar chart, JSON chart export, and processed CSV save. A separate multi-chart
case verifies unique artifacts, targeted updates/exports, and DataFrame
immutability. Both AI/manual origins matched independent expected values;
details are in [WORKFLOW_EXECUTOR.md](WORKFLOW_EXECUTOR.md). LangGraph 3.8–3.10
integration details are in [LANGGRAPH_AGENT_INTEGRATION.md](LANGGRAPH_AGENT_INTEGRATION.md).

## Phase 3.2 shared contract

Pydantic WorkflowDefinition memisahkan semantic nodes/edges, dataset dan typed
references dari presentation metadata. Structural validation menerima incomplete
draft, sehingga backend registry dan validator masih diperlukan sebelum approval
atau execution. Contract lengkap dan test evidence pada
[WORKFLOW_SCHEMA.md](WORKFLOW_SCHEMA.md).

## Phase 3.3 centralized registry

`backend/app/workflows/registry.py` menjadi sumber metadata dan binding untuk 32
operation. Registry menggunakan factory existing dan tidak menduplikasi business
logic Pandas atau tool logic. Metadata lookup aman untuk planner karena tidak
memuat dataset, tidak menyertakan callable, dan tidak membawa context runtime.
Binding dibuat per `PreprocessingContext`, sehingga workflow berbeda memiliki
state yang independen. Lihat [OPERATOR_REGISTRY.md](OPERATOR_REGISTRY.md) untuk
inventory, parameter contract, dan evidence testing.
