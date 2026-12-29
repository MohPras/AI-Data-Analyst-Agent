# Phase 3.12 — Evaluation & Tracing Architecture

Status: **3.12.1–3.12.3 Completed & Live Verified; 3.12.4 Workflow Lifecycle Tracing — Next**

Controlled live harness Phase 3.12.3:

```bash
LANGSMITH_TRACING=true python -m scripts.live_test_agent_tracing
```

Harness ini memakai `LangGraphWorkflowAgent` aktual dengan router dan assistant
sintetis, mengirim metadata root/child yang telah di-whitelist, dan tidak
memanggil Gemini, workflow operator, atau executor. Status subphase tetap
live verification berhasil dijalankan pada project LangSmith lokal.

Graph invocation secara eksplisit memakai SDK `tracing_context(enabled=False)`
untuk menekan automatic LangChain/LangGraph callback tracing. Custom
`AgentTracer` tetap mengirim root/child metadata-only runs. Harness melakukan
bounded polling berdasarkan `request_id` dan gagal jika payload persisted memuat
sentinel prompt atau raw message/state.

Dokumen ini menetapkan desain observability dan evaluation sebelum integrasi
LangSmith diimplementasikan. Phase 3.1–3.11 tetap menjadi baseline: workflow
menggunakan canonical `WorkflowDefinition`, centralized registry/validator,
LangGraph orchestration, bounded planner/regeneration, dan proposal
`awaiting_approval`.

## 1. Audit arsitektur saat ini

Komponen yang menjadi sumber trace dan evaluation:

| Komponen | Peran saat ini | Kebutuhan Phase 3.12 |
|---|---|---|
| `LangGraphWorkflowAgent` | Single invocation, intent routing, planner, validator, regeneration | Root run dan child run per graph node |
| `IntentRouter` | Structured intent classification | Capture intent, latency, outcome, dan clarification |
| `WorkflowPlanner` | Structured plan, normalization, bounded retry | Planner attempts, provider error, token usage bila tersedia |
| `regenerate_workflow` | Revision guard, bounded feedback, preservation, correction | Revision lineage, correction attempts, outcome |
| `validate_workflow` | Deterministic structural/schema/reference validation | Issue codes, counts, validation latency |
| `SequentialWorkflowExecutor` | Authorization-gated execution boundary | Execution trace hanya saat dipanggil oleh caller berotorisasi |
| Live harnesses | Gemini scenario verification dan semantic assertions | Dataset evaluasi dan run-level evidence |

Dependency `langsmith` sudah tersedia di `backend/requirements.txt`; Phase 3.12.1
tidak mengubah dependency. Belum ada callback LangSmith, trace wrapper,
evaluation dataset runner, atau persistence checkpointer. Graph memakai typed
single invocation dengan `request_id` dan tanpa checkpointer.

## 2. Keputusan arsitektur

Tracing dipasang sebagai optional adapter di boundary orchestration dan tidak
menjadi dependency wajib untuk operasi normal. Saat tracing disabled, agent
tetap menghasilkan output yang sama dan tidak melakukan network call. Saat
enabled, adapter mengirim run metadata melalui mekanisme LangChain/LangGraph
yang sudah tersedia. Integrasi tidak menambahkan planner atau validator baru.

Evaluation memakai dua lapisan:

1. Deterministic evaluators untuk output typed, topology, validator result,
   preservation, clarification, safety, latency, dan revision invariants.
2. Provider evaluation untuk kualitas intent/semantic generation, menggunakan
   fixture dan scenario yang sudah ada serta evidence live yang diberi label
   sebagai live provider evidence.

## 3. Trace hierarchy

```text
agent_invocation (request_id)
├── intent_classification
├── assistant_or_read_only_tool_call
├── workflow_planner
│   ├── provider_attempt[n]
│   └── planner_normalization
├── workflow_validator
├── workflow_regeneration
│   ├── context_build
│   ├── planner_attempt[n]
│   ├── preservation_check
│   ├── centralized_validation
│   └── correction_attempt[n]
└── proposal_state_initialization
```

Workflow executor runs, jika kelak dipanggil melalui authorization boundary,
menjadi trace root/child yang terpisah dan tidak dianggap bagian dari proposal
regeneration. Tool runs harus memakai `operator_id`, node ID, dan workflow
revision; trace tidak boleh berisi raw DataFrame atau dataset rows.

## 4. Metadata dan correlation IDs

Metadata minimum yang direncanakan:

- `request_id`: correlation ID dari `GraphInvocationOutput`.
- `workflow_id`, `base_revision`, `candidate_revision`.
- `dataset_fingerprint` atau dataset filename yang sudah dipolicy-kan; raw path
  dan rows tidak dikirim.
- `origin`: `ai` atau `manual`.
- `intent`, `run_kind`, `operator_id`, `node_id` bila relevan.
- `planner_attempts`, `correction_attempts`, `retry_budget`.
- `validation_status`, stable issue codes, error/warning counts.
- `regeneration_status`, `failure_stage`, dan approval state.

`workflow_id` dan revision membentuk lineage; `request_id` membentuk correlation
lintas graph, planner, validator, dan regeneration. Provider response content,
credentials, raw prompts, raw dataset values, dan full workflow snapshots tidak
menjadi metadata default.

## 5. Metrics dan performance monitoring

Phase 3.12.3–3.12.5 akan mengukur:

- end-to-end latency dan latency per graph node;
- planner/provider latency dan jumlah attempts;
- correction attempts dan budget exhaustion;
- token usage ketika provider callback menyediakannya;
- validation latency, issue count, dan stable error-code distribution;
- regeneration outcomes: regenerated, clarification, invalid, stale, unsupported,
  failed;
- workflow revision transitions dan proposal-state outcomes;
- executor latency/tool outcome hanya pada execution boundary yang sah.

Metrics harus menggunakan bounded labels. `workflow_id`, filename, prompt,
parameter values, dan arbitrary exception text tidak boleh menjadi metric label.

## 6. Privacy dan konfigurasi

Tracing dikontrol configuration flag, misalnya `DATAPILOT_TRACING_ENABLED`,
default disabled pada development dan test. Endpoint/project configuration,
sampling, environment, dan redaction policy disediakan melalui environment
configuration pada subphase setup. API keys tidak masuk source code, logs, test
fixtures, atau trace metadata.

Redaction policy memakai boundary yang sama dengan regeneration feedback:
credential-like tokens, bearer/API-key patterns, filesystem paths, raw rows,
DataFrames, binary artifacts, dan full provider payloads dilarang. Dataset
identity memakai stable fingerprint atau policy-approved filename. Trace failure
tidak boleh menggagalkan agent; adapter menangkap tracing transport errors dan
mempertahankan normal result.

## 7. Evaluation datasets

Dataset evaluasi versioned dan menyimpan input minimal, expected properties, dan
provenance:

- intent routing: general, dataset information, read-only analysis, workflow,
  validation, execution blocked, clarification, unsupported;
- planner: operator coverage, parameter contract, sequential topology, named
  result/chart lineage;
- regeneration: revision, preservation, user feedback, correction, stale base,
  ambiguity, and rejected candidate immutability;
- safety: arbitrary code rejection, no executor invocation, no dataset mutation;
- performance: bounded attempts, latency, and correction budget.

Fixture input tidak menyimpan dataset rows. Dataset filename/schema metadata
merujuk fixture yang tersedia dan hash integrity dicatat terpisah.

## 8. Deterministic evaluators

Evaluator harus menghasilkan typed pass/fail/skip dengan alasan dan evidence
terbatas:

| Evaluator | Sumber kebenaran |
|---|---|
| Intent evaluator | `AgentIntent` dan expected route |
| Workflow schema evaluator | Pydantic canonical `WorkflowDefinition` |
| Topology evaluator | centralized validator graph order |
| Parameter/operator evaluator | centralized registry dan validator issue codes |
| Semantic evaluator | existing `regeneration_semantics.py` lineage assertions |
| Preservation evaluator | preservation checker dan immutable base snapshot |
| Clarification evaluator | no workflow/contract/execution state |
| Safety evaluator | no executor/operator call, storage hash unchanged |
| Performance evaluator | bounded latency/attempt metadata |

LLM judge tidak menjadi authority untuk schema, authorization, preservation, atau
safety. Jika digunakan pada tahap lanjutan untuk kualitas bahasa, hasilnya
disimpan sebagai supplementary evaluation.

## 9. Subphase roadmap dan acceptance criteria

| Subphase | Acceptance criteria |
|---|---|
| 3.12.1 Architecture & Planning | Audit, trace model, privacy policy, evaluator design, dan roadmap ini disetujui. |
| 3.12.2 LangSmith Setup | Completed & Live Verified: optional configuration, redaction, 9/9 focused tests, dan successful connection check. |
| 3.12.3 Agent & LangGraph Tracing | Completed & Live Verified: root/child runs, correlation, duration, outcome, dan automatic tracing suppression. |
| 3.12.4 Workflow Lifecycle Tracing | Workflow ID/revision, planner attempts, validation, preservation, correction, proposal state, dan executor boundary terhubung. |
| 3.12.5 Performance Monitoring | Latency metrics, token usage bila tersedia, bounded labels, outcome counters, dan tracing failure isolation teruji. |
| 3.12.6 Evaluation Dataset | Versioned fixtures tanpa raw rows mencakup routing, planner, regeneration, validation, dan safety. |
| 3.12.7 Automated Evaluators | Deterministic evaluators memakai registry, validator, semantic assertions, dan storage integrity. |
| 3.12.8 Evaluation & Regression Testing | Offline regression, evaluator suite, trace-disabled regression, dan selected live evidence terpisah serta reproducible. |
| 3.12.9 Documentation & Sign-off | Architecture, configuration, privacy, results, limitations, dan operational guide diperbarui. |

## 10. Risks dan mitigasi

- Provider trace dapat memuat prompt atau completion sensitif: default disabled,
  redaction, sampling, dan payload minimization.
- LangSmith/network failure dapat mengganggu request: tracing fail-open terhadap
  agent result, dengan local safe diagnostic.
- LLM token usage tidak selalu tersedia: catat `unknown`, jangan mengarang angka.
- Correlation ID dapat hilang pada adapter: set pada root dan child metadata,
  lalu uji propagation.
- Evaluation dapat menghasilkan false confidence: deterministic validators dan
  semantic assertions tetap authority; live evidence diberi label terpisah.
- Workflow snapshot dapat besar: simpan summary/fingerprint dan reference,
  bukan raw snapshot.
- Execution trace dapat disalahartikan sebagai approval: approval issuer tetap
  boundary terpisah dan `awaiting_approval` bukan approval.

## 11. Phase 3.12.2 — LangSmith Setup: Completed & Live Verified

Phase 3.12.2 telah memiliki `LangSmithSettings`,
optional client factory, explicit connection-check utility, `.env.example`, dan
secret-safe unit tests. Live connectivity berhasil diverifikasi: SDK `0.18.3`,
focused tests **9/9 passed**, backend non-PNG regression **570/570 passed**
dalam 32.59 detik, dan connection check `enabled=True`, `connected=True`,
`category=none`. Endpoint tervalidasi adalah `https://aws.api.smith.langchain.com`
dan project `datapilot-ai-dev-development`. Tracing tetap disabled by default;
belum ada tracing callback yang dipasang ke agent karena itu masuk Phase 3.12.3.
Connection diagnostic sekarang mengembalikan kategori aman
(`authentication_or_authorization`, `endpoint`, `network`, `timeout`,
`service_unavailable`, `sdk_or_client_http`, atau `sdk_or_client`) dan HTTP
status jika tersedia. Diagnostic juga menelusuri exception cause/context secara
terbatas, sehingga wrapper SDK tidak menyembunyikan timeout atau transport
failure, tanpa menampilkan raw exception.

Command verifikasi lokal:

```bash
LANGSMITH_TRACING=true python -m scripts.check_langsmith_connection
```

Remaining limitations: belum ada LangSmith callback, trace store, checkpointer,
evaluation runner, token accounting yang terjamin, production security controls,
atau persistent workflow history. Phase ini juga tidak mengubah approval,
executor, memory, atau Supabase roadmap.

Local connection diagnostic, from `backend`:

```bash
python -m scripts.check_langsmith_connection
```

For a temporary enabled check without editing `.env`:

```bash
LANGSMITH_TRACING=true python -m scripts.check_langsmith_connection
```

## 12. Phase 3.12.3 Sign-off

Phase 3.12.3 **Completed & Live Verified** berdasarkan full backend non-PNG
regression **574/574 passed** dalam 31.40 detik dan Live Agent Tracing Harness
**6/6 passed**. Root dan child runs tersimpan, parent-child relationship,
request ID correlation, duration, status, outcome, serta finalized runs berhasil
diverifikasi. Automatic LangChain/LangGraph tracing suppression juga berhasil
diverifikasi pada synthetic scenario.

Limitasi yang tetap berlaku: live privacy verification hanya mencakup synthetic
scenario yang diuji; synthetic automatic traces sebelumnya mungkin masih ada di
LangSmith; dan `list_runs()` deprecated setelah 15 Februari 2027 sehingga perlu
migrasi ke `client.runs.query()` sebelum deadline. Tracing tetap disabled by
default. Phase 3.12.4 Workflow Lifecycle Tracing adalah tahap berikutnya dan
belum diimplementasikan.
