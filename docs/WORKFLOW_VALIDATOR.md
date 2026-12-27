# Phase 3.5 — Workflow Validator

## Status

**Completed untuk MVP deterministic static validation.** Tahap 3.5.1–3.5.10
selesai. Validator adalah satu entry point backend untuk canonical
`WorkflowDefinition` dari AI Planner atau Manual Builder. Validasi tidak berarti
human approval, tidak memberi izin eksekusi, dan tidak menjamin runtime operation
akan berhasil.

## Architecture dan tanggung jawab

```text
WorkflowDefinition
  → structural inspection
  → read-only dataset inspection
  → operator/parameter rules
  → sequential schema propagation
  → named result dan chart reference checks
  → output/readiness checks
  → WorkflowValidationResult
```

| Module | Responsibility |
|---|---|
| `app/workflows/validation_types.py` | Typed Pydantic enums, issues, summary, dan result contract. |
| `app/workflows/validation_rules.py` | Graph inspection dan dataset reference/metadata inspection menggunakan dataset service. |
| `app/workflows/schema_resolver.py` | Prediksi schema working DataFrame dan named tabular results dari topology serta parameters tersimpan. |
| `app/workflows/validator.py` | Orkestrasi seluruh validation layers, parameter/cross-field/reference/output checks, dan status readiness. |
| `app/workflows/registry.py` | Operator IDs, categories, parameter contract, capabilities, dan result/artifact semantics. |
| `app/workflows/planner.py` | Intent planning, parameter normalization yang tidak ambigu, deterministic edges, lalu memanggil validator pusat sebagai authority. |

Validator tidak memanggil LLM, tool binding, preprocessing operation, analysis
operation, atau chart creation. Ia tidak membuat `PreprocessingContext`, file,
chart artifact, atau perubahan dataset. Chart configuration memakai pure
`validate_chart_configuration()` service helper.

## Result contract dan status

`WorkflowValidationResult` mengembalikan `workflow_id`, `revision`, `status`,
`is_valid`, `errors`, `warnings`, dan `summary`. Issue memuat stable code,
severity/category, optional node/operator/path, dan safe message. Nested path
seperti `aggregations[0].operation` didukung. Summary dihitung dari daftar issue
final.

- `valid`: static checks lulus; memiliki warning `EXECUTION.APPROVAL_REQUIRED`.
  Ini hanya layak diajukan ke approval yang akan tersedia pada tahap berikutnya.
- `invalid`: ada error yang memblokir validasi.
- `incomplete`: parameter wajib/conditional belum diisi.
- `pending`: schema atau execution order belum dapat dipastikan secara statis.

Status selain `valid` mengembalikan `is_valid=false`. Tidak ada status yang
menyatakan approval sudah diberikan atau workflow sudah dijalankan.

## Validation layers

### Structural dan dataset

Structural validation meliputi empty workflow, duplicate node ID/edge, edge
endpoint invalid, self-loop, cycle, branching/parallel, disconnected nodes,
missing/multiple `load_dataset`, dan posisi dataset source. Execution order
diturunkan dari edges memakai deterministic topological walk; urutan array node
dan posisi visual bukan sumber urutan. Single Load Dataset node tanpa edges valid.
Workflow invalid tidak diperbaiki otomatis.

Dataset validation memeriksa workflow reference, konsistensi filename pada source
node, `get_dataset_path()` policy (termasuk filename/path dan symlink checks),
format CSV/XLSX, metadata, readability, non-empty rows/columns, serta batas row
dan column existing loader. Dataset dibaca read-only satu kali per validasi dan
column types diambil dari DataFrame itu. Validation result membawa fingerprint
metadata file untuk mengikat context initialization ke filename, format, byte
size, dan modified time. Error response tidak memuat absolute path atau raw
exception.

### Operator, parameter, dan type

Semua **32 registered workflow operations** diperiksa terhadap centralized
registry. Test membandingkan parameter names dan required flags dengan actual
LangChain tool schemas; `load_dataset` memakai dataset service signature. Rules
mencakup unknown operator/parameter, required/optional, recursive JSON parameter
types, allowed values, duplicate array selections, nested aggregation fields,
calculated operands, conditional parameters, filter value, rename conflicts,
sort directions, numeric bounds, chart configuration, dan output filename.

Aggregation item mengikuti actual analysis service: `column`, `operation`, dan
optional `alias`. Allowed operations berasal dari `SUPPORTED_AGGREGATIONS`;
numeric-only operations menggunakan `NUMERIC_AGGREGATIONS`. `agg`/`agg_func`
alias hanya dinormalisasi planner jika tepat satu alias diberikan; canonical
validator menolak unknown nested fields dan invalid operation.

Numeric type checks mengikuti operasi backend: numeric statistics/correlation,
outlier/ranking, numeric aggregation, calculated operands, trend value, dan
numeric chart axes/values. `trend_analysis` menerima string tanggal yang akan
diparse service; jika source dtype berupa text, validator memberi runtime parsing
warning karena parsing penuh tidak dijalankan saat validasi.

### Upstream schema

Working DataFrame schema dipropagasikan dalam graph order untuk Load Dataset,
Handle Missing Values, Remove Duplicates, Convert Data Type, Rename Columns,
Select Columns, Drop Columns, Filter Dataset, Sort Dataset, dan Calculated
Column. Select mempertahankan urutan requested; rename mengecek target collisions;
drop tidak boleh menghapus seluruh kolom; calculated output ditambahkan hanya
ketika operator/formula dapat diprediksi dengan aman.

Read-only analysis dan visualization tidak mengganti working schema. `Save
Processed Dataset` membaca working schema, bukan result schema. Schema
unpredictable tidak diisi dengan synthetic columns.

### Named result dan chart references

Working DataFrame, named analysis results, dan chart artifact IDs dipisahkan.
Named producer ownership, unique name, canonical `result_reference`, unknown,
self/forward reference, and downstream column existence diperiksa.

- `group_by_analysis`: group columns ditambah aggregation aliases/default aliases.
- `trend_analysis`: `period`, `value`, dan optional change columns.
- `ranking_analysis`: upstream columns dan optional `rank`.
- `frequency_analysis`: `value`, `frequency`, `percentage`, dan
  `cumulative_percentage`.
- `aggregate_dataset`, descriptive statistics, correlation, dan outlier
  responses adalah structured results, sehingga tidak bisa menjadi DataFrame
  source chart.
- `pivot_table_analysis` menghasilkan DataFrame dengan output columns yang
  bergantung pada data. Validator tidak menjalankan pivot; consumer bernama
  memperoleh `pending` (`RESULT.SCHEMA_PENDING`).

Chart tanpa `source_reference` divalidasi terhadap working schema. Explicit
named source memakai schema producer saja; unknown source tidak pernah fallback
ke working DataFrame. Chart ownership, unique IDs, unknown dan forward chart
references diperiksa untuk update/export.

### Output dan execution readiness

Save output memakai aturan filename service (safe basename + CSV/XLSX). Export
Chart memeriksa `chart_id`, JSON/PNG format, filename safety, dan kesesuaian
extension dengan format. Output references harus tersedia lebih dahulu.

Validator memberi status `valid` hanya setelah static issues bersih. Runtime
empty results, provider/tool failures, constraints yang hanya diketahui saat
execution, approval, dan storage collision bukan hal yang bisa dijamin oleh
static validator. `valid` bukan approval maupun execution guarantee.

## Planner integration

Planner tetap menentukan intent dan ordered operators. Backend membuat edges
deterministically dari ordered nodes hanya bila draft tidak menyertakan edges;
explicit edges yang bercabang, paralel, cycle, disconnected atau tidak cocok
dengan urutan operator ditolak. Canonical workflow dibentuk dulu, lalu
`validate_workflow()` menjadi authoritative semantic validator. Invalid,
incomplete, dan pending results tidak dikembalikan sebagai `plan_generated`.
Central issues disertakan sebagai bounded retry feedback. Validation retry tidak
menjalankan workflow tools.

## Stable issue codes

Code families saat ini meliputi:

- `STRUCT.*`: empty/duplicate/invalid edge, self-loop, cycle, branching,
  disconnected graph, dan dataset source position/count.
- `DATASET.*`: missing/unsafe/mismatch/unsupported/unreadable/resource/storage.
- `OPERATOR.*`, `PARAMETER.*`: operator dan field/nested/conditional/type/range.
- `SCHEMA.*`, `TYPE.*`: column, rename/drop, numeric/datetime compatibility.
- `RESULT.*`, `CHART.*`: ownership, name/schema/reference, forward/unknown.
- `OUTPUT.*`: filename/format/reference prerequisites.
- `EXECUTION.*`: approval boundary dan blocked/incomplete/pending readiness.

Message aman tidak menyertakan raw filesystem paths, stack trace, API key, atau
dataset values.

## Testing evidence

Actual validation pada current working tree:

- Focused workflow validator, validation schema, planner, dan registry tests:
  **132 passed**.
- Full backend non-PNG regression: **384 passed, 0 failed, 0 skipped**.
- `pip check`: passed, no broken requirements.
- `compileall app`: passed.
- SHA-256 storage comparison: **41 dataset files unchanged**, termasuk 5
  original datasets.

Dua integration regression sebelumnya kini lulus. Root cause chart rejection:
central validator membandingkan chart column named result dengan working
DataFrame. Perbaikan mengalihkan explicit source ke predicted named result schema
dan menolak fallback. Edge test sebelumnya memakai calculated/save nodes tanpa
required parameters; fixture diganti dengan plan lengkap, validator tidak
dilemahkan.

Commands:

```bash
python -m pytest tests/workflows/test_workflow_validator.py tests/workflows/test_validation_types.py tests/workflows/test_workflow_planner.py tests/workflows/test_operator_registry.py -v
python -m pytest tests --ignore=tests/visualization/test_png_export_local.py -q
python -m pip check
python -m compileall -q app
```

Tidak ada Live Gemini atau PNG export test yang dijalankan pada sesi ini.

## Limitations dan boundary

- Dataset readability memakai full read-only load agar existing row/column
  policies tetap berlaku. Existing limits belum membatasi peak memory sebelum
  Pandas parse selesai.
- Parsing timeout, granular memory quota, dan compression-ratio policy belum
  tersedia; deferred security work tetap di Phase 5.
- Pivot output schema bergantung pada nilai runtime dan berstatus pending untuk
  downstream named-result use.
- String-to-datetime parsing, filter empty output, chart data constraints, dan
  beberapa data-dependent service conditions baru dapat dipastikan saat runtime.
- Human approval, executor, API endpoint, persistence, dan actual execution tidak
  termasuk pada Phase 3.5. Fondasi Workflow State & Execution Context selesai
  terpisah pada Phase 3.6; lihat [WORKFLOW_STATE_CONTEXT.md](WORKFLOW_STATE_CONTEXT.md).
- Validator static success tidak menjamin tool success, data-dependent output,
  atau production security.
