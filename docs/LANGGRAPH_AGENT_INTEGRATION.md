# LangGraph Agent Integration

Status: **Completed & Live Verified untuk orchestration MVP**. Implementasi
menghubungkan routing, existing assistant, planner, validator, dan proposal
execution state tanpa menambahkan public execution atau persistence.

Phase 3.11 regeneration kemudian mencapai sign-off MVP: targeted live testing
6/6 passed, dynamic chart identity regression 1/1 passed, dan full Live Gemini
regression 15/15 passed. Regeneration tetap menghasilkan proposal baru yang
memerlukan fresh approval dan tidak memanggil executor atau workflow operator.

## Dependency dan module

`backend/requirements.txt` sudah memuat `langgraph==1.3.6`; virtual environment
project juga telah memiliki versi tersebut. Tidak ada package yang ditambahkan
atau dinaikkan untuk integrasi ini. Implementasi menggunakan `StateGraph`, `START`,
dan `END` dari dependency yang tersedia.

| Module | Responsibility |
|---|---|
| `app/graphs/types.py` | Intent enum, typed invocation input/output, Pydantic classification dan `WorkflowAgentState` TypedDict |
| `app/graphs/intent_router.py` | Satu structured LLM classification per invocation; bukan keyword-only router |
| `app/graphs/workflow_agent.py` | Graph builder, conditional routing, adapters ke assistant/planner/validator/state |
| `app/workflows/planner.py` | Existing bounded workflow planning dan canonical conversion; dipakai ulang |
| `app/workflows/validator.py` | Existing authoritative deterministic validation; dipakai ulang |
| `app/workflows/execution_context.py` | Existing isolated context initialization untuk proposal `awaiting_approval` |
| `app/workflows/executor.py` | Existing fail-closed executor; graph tidak memanggilnya |

`get_llm()` tetap menjadi satu-satunya konfigurasi Gemini. Graph menyimpan satu
LLM instance untuk classifier dan planner. Assistant route memakai existing
`agent_service.chat`, yang mempertahankan LangChain agent serta daftar read-only
tools existing. Tidak ada API endpoint atau perubahan frontend.

## Intent taxonomy dan routes

Classifier structured output mengembalikan satu intent:

- `general_conversation`, `dataset_information`, `read_only_analysis` → existing
  Agent Chat service dan tool set yang ada.
- `workflow_generation` → existing `WorkflowPlanner`; hasil canonical
  `WorkflowDefinition` diperiksa kembali oleh centralized validator.
- `workflow_modification` → meminta workflow yang sedang direvisi, mengirimkan
  current workflow sebagai konteks data ke planner, mempertahankan `workflow_id`,
  menaikkan `revision`, lalu menjalankan validator yang sama. Tanpa workflow atau
  jika dataset request tidak cocok, graph meminta klarifikasi.
- `workflow_validation` → validator untuk workflow yang disertakan; hasil valid
  tidak menerbitkan approval.
- `workflow_execution` → safe blocked response. Graph tidak memanggil executor,
  tidak menerima authorization verifier dari invocation input, dan tidak membuat
  approval.
- `clarification_required` → respons klarifikasi.
- `unsupported_request` → terminal safe response; graph tidak menjalankan tool.

Router menggunakan model structured output dan taxonomy/context prompt; bukan
sekadar pencocokan kata. Dataset content tidak dimasukkan ke classifier. Existing
assistant dan planner tetap diwajibkan memperlakukan data sebagai untrusted input.
Classification hanya satu call; planning memakai bounded retry milik planner.
Graph tidak memiliki retry loop tambahan.

## Graph flow

```text
START → classify_intent
  ├─ general / dataset info / read-only → assistant → END
  ├─ workflow generation / modification → plan_workflow
  │    ├─ clarification / unsupported / failure → END
  │    └─ canonical proposal → validate_workflow
  │         ├─ invalid/incomplete/pending → rejected response → END
  │         └─ valid → initialize isolated execution context
  │                    → awaiting_approval proposal → END
  ├─ workflow validation → validate_existing → END
  ├─ workflow execution → block_execution → END
  ├─ clarification → clarify → END
  └─ unsupported → unsupported → END
```

`WorkflowAgentState` adalah state satu invocation. Tidak ada checkpointer,
conversation memory, checkpoint persistence, streaming, event bus, atau API.
Workflow proposal mengembalikan `WorkflowDefinition`, validation result, dan
serializable `WorkflowExecutionState` pada `awaiting_approval`. Runtime
`WorkflowExecutionContext` hanya hidup sementara dalam invocation dan tidak
dikeluarkan sebagai output JSON. UI/backend handoff untuk approval dan rehidrasi
context belum tersedia.

## Safety boundaries

- Existing Agent Chat hanya dirutekan untuk percakapan dan read-only operations.
- Planner membuat proposal; validator menjadi sumber validasi deterministic.
- Workflow modification menghasilkan revision baru dan tidak mengedit input object.
- Workflow valid tidak sama dengan approved.
- Execution intent diblokir di graph; tidak ada automatic executor call.
- Existing executor tetap menggunakan default deny dan trusted injected verifier.
- Graph tidak menjalankan arbitrary code, tidak memakai Supabase, dan tidak
  menyimpan memory.
- Tool/provider error dibatasi ke safe generic output, tanpa traceback atau path.

## Testing

Focused automated graph tests menggunakan mocked router/planner/assistant: **13
passed**. Cakupan meliputi compile dan typed path, seluruh read-only routing,
generation dan central validation, revision-aware modification, invalid proposal,
clarification, unsupported request, execution blocking, dan no persistence.

User-confirmed local live Gemini verification: **9/9 passed** — General
conversation, Dataset discovery, Read-only analysis, Workflow generation,
Workflow modification, Workflow validation, Workflow execution blocked,
Clarification, dan Unsupported request. Safety checks confirmed by the user:
executor tidak dipanggil, workflow tidak approved atau persisted, valid proposal
tetap `awaiting_approval`, dan modification menjaga workflow ID serta menaikkan
revision. Ini manual live evidence dan terpisah dari automated offline results.

Setelah integrasi, workflow tests: **200 passed**; full backend non-PNG regression:
**437 passed, 0 failed, 0 skipped**. `pip check`, `compileall app`, dan
`git diff --check` passed. Hash dataset storage dibandingkan sebelum/sesudah: 41
file identik. Live testing tidak diulang pada dokumentasi finalisasi ini.

Manual local live verification (memanggil Gemini dan existing Assistant, tapi
tidak mengeksekusi workflow):

```bash
cd backend
python -m tests.workflows.live_test_langgraph_agent
```

Harness sudah dijalankan pengguna dan hasil 9/9 dicatat di atas. Command hanya
diberikan untuk reproduksi bila diperlukan; finalisasi ini tidak mengulangnya.

## Remaining limitations

- Tidak ada production authorization verifier, approval issuer, atau public
  execution endpoint.
- Invocation stateless; workflow proposal/runtime context belum dapat dipulihkan
  lintas request atau process restart.
- Tidak ada Supabase, memory, streaming, LangGraph checkpoint, atau LangSmith.
- Classifier adalah LLM decision dan dapat salah mengklasifikasikan; caller tetap
  harus menampilkan intent dan menjaga batas backend.
- Workflow metadata dan clarification response dapat berbahasa Inggris; response
  formatting memiliki beberapa masalah minor.
- Tool execution metadata pada live output masih berstatus `requested`; status itu
  tidak membuktikan tool berhasil dijalankan.
- Planner masih memiliki batas determinism dan runtime/data-dependent results.
- Data parsing timeout dan granular memory quota belum tersedia pada existing
  dataset loader.
- Live Gemini 9/9 adalah evidence manual dari pengguna; tidak diulang pada sesi
  dokumentasi ini.
- Phase 3.11 MVP implementation is complete; local Live Gemini regeneration
  verification is pending. See [WORKFLOW_REGENERATION.md](WORKFLOW_REGENERATION.md).
