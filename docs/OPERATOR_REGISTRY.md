# Centralized Operator & Tool Registry

## Scope

Phase 3.3 menyediakan registry backend terpusat untuk metadata dan binding 32
workflow operations. Registry ini bersifat read-only pada saat lookup: tidak
memuat dataset, tidak menjalankan tool, tidak memanggil LLM, dan tidak menyimpan
global `DataFrame` atau `PreprocessingContext`.

## Inventory

| Category | Jumlah |
|---|---:|
| Dataset Source | 1 |
| Preprocessing | 8 |
| Analysis | 10 |
| Visualization | 11 |
| Output | 2 |
| **Total** | **32** |

31 operasi mengarah ke LangChain tool factory existing. `load_dataset` adalah
dataset source operation yang mengarah ke `dataset_service.load_dataset` ketika
binding diminta. Save Processed Dataset dan Export Chart tetap menggunakan tool
registry existing; tidak ada tool backend yang dihapus atau didaftarkan langsung
ke active Data Analyst Agent.

## Metadata contract

Setiap `OperatorDefinition` memiliki stable `operator_id`, display name,
category, description, parameter definitions, input/output kind, mutation
semantics, named-result/chart-artifact references, side effects, dan binding.
Parameter metadata berisi nama, tipe, required flag, default, allowed values,
dan deskripsi. Tipe `operand`, `array[string]`, `object`, serta reference kinds
dipertahankan agar planner berikutnya tidak perlu menebak bentuk input.

Public helpers:

- `list_operators(category=None)` untuk inventory terurut.
- `get_operator(operator_id)` untuk definisi tunggal; ID tidak dikenal ditolak.
- `get_parameter_schema()` dan `get_operator_metadata()` untuk contract metadata.
- `planner_catalog()` untuk metadata JSON-serializable tanpa callable atau runtime state.
- `resolve_tool_binding(operator_id, context)` untuk membuat binding context-scoped.

Factory dipanggil hanya ketika binding context diminta. Setiap context workflow
menghasilkan binding yang terisolasi; context lain tidak berbagi mutable state.

## Boundaries

Registry ini bukan workflow planner, validator, executor, approval gate, atau
active-agent integration. Validasi semantic parameter, ordering, named-result
schema, approval, persistence, dan execution context dilanjutkan pada milestone
Phase 3 berikutnya. Active Data Analyst Agent tetap menggunakan 10 tools existing.

## Testing

Focused registry suite: **8 passed**. Suite memeriksa inventory 32 operasi,
category counts, unknown ID rejection, JSON-safe metadata, actual calculation dan
chart parameter contracts, context isolation, no-load lookup, serta preservasi
10 active agent tools. Regression non-PNG dijalankan terpisah setelah perubahan
registry; PNG/LLM tidak dijalankan pada tahap ini.
