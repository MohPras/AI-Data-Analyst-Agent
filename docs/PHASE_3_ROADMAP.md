# Phase 3 — Workflow Intelligence, Memory & State

Status: **11/15 milestones completed (73.3%)**. Phase 3.11 is Completed and
Live Verified for the MVP scope. Phase 3.12.1–3.12.3 are Completed & Live
Verified; Phase 3.12 progress is **3/9** and Phase 3.12.4 is next.

Phase 3 follows completed Phase 2 Foundation. Workflows use the shared
`WorkflowDefinition`, centralized operator registry, Planner, and deterministic
Validator. Phases 3.1–3.11 are implemented for their MVP scope. Phase 3.11 local
Phase 3.11 is live verified for the MVP scope; Phase 3.12 Evaluation & Tracing
is the next roadmap phase.

## Ordered milestones and current status

| Milestone | Status | Scope |
|---|---|---|
| 3.1 Hybrid Workflow Architecture & Project Setup | Completed | Audit, contracts and boundaries. |
| 3.2 Shared Structured Workflow Schema | Completed | Canonical Pydantic contract for AI and Manual Builder. |
| 3.3 Centralized Operator & Tool Registry | Completed | 32 operation definitions, 31 tool bindings and dataset source resolver. |
| 3.4 AI Workflow Planner | Completed (MVP) | Typed planning, deterministic sequential edges, bounded retry. |
| 3.5 Workflow Validator | Completed (MVP) | Deterministic static validation, no operator execution or approval. |
| 3.6 Workflow State & Execution Context | Completed (MVP) | Serializable state, per-execution context isolation, and deterministic metadata transitions. |
| 3.7 Sequential Workflow Executor | Completed (MVP) | Fail-closed authorized sequential operator execution and actual output registration. |
| 3.8 LangGraph Project Setup | Completed & Live Verified (MVP) | Existing dependency reused, typed graph state and compiled StateGraph. |
| 3.9 Intent Routing | Completed & Live Verified (MVP) | Structured routing across assistant, dataset, workflow, validation, execution-blocked, clarification and unsupported paths. |
| 3.10 LangGraph Workflow Integration | Completed & Live Verified (MVP) | Existing assistant/planner/validator and awaiting-approval proposal integration; no execution path. |
| 3.11 Workflow Regeneration | Completed & Live Verified (MVP) | Revision-aware proposal regeneration with bounded feedback/context and centralized validation. |
| 3.12 Evaluation & Tracing | 3/9 completed; 3.12.4 next | Planner/workflow evaluation and tracing. |
| 3.13 Agent Control & Security | Planned | Guardrails, limits, prompt injection and execution security. |
| 3.14 Supabase Integration | Planned | Workflow/context/history persistence. |
| 3.15 Long-term Memory | Planned | Scoped, provenance-aware memory. |

## Phase 3.5 — Workflow Validator — Completed (MVP)

- [x] 3.5.1 Architecture Audit & Validation Design
- [x] 3.5.2 Validation Result Schema
- [x] 3.5.3 Structural & Dataset Validation
- [x] 3.5.4 Operator & Parameter Validation
- [x] 3.5.5 Upstream Schema & Data Type Validation
- [x] 3.5.6 Named Result & Chart Reference Validation
- [x] 3.5.7 Output & Execution Readiness Validation
- [x] 3.5.8 AI Planner Integration
- [x] 3.5.9 Testing & Regression Validation
- [x] 3.5.10 Documentation & Final Sign-off

The validator consumes canonical `WorkflowDefinition`; derives order from graph
edges; validates all 32 registered operators against registry/tool schemas;
uses existing dataset service limits; predicts working and named-result schemas
without running operators; verifies result/chart ownership and output
configuration; and provides structured planner retry feedback. `valid` means
static checks passed and eligible for a future approval step. It is not approval,
execution readiness authorization, runtime success, or production security.

Current evidence at the 3.5 sign-off: 132 focused workflow/schema/planner/registry
tests passed; full backend non-PNG regression **384 passed, 0 failed, 0 skipped**;
`pip check` and `compileall app` passed. SHA-256 checks found all 41 dataset files
unchanged. Later Phase 3.7 testing is recorded separately in
[WORKFLOW_EXECUTOR.md](WORKFLOW_EXECUTOR.md).

Remaining static/runtime boundaries: dataset parse timeout and granular memory
quota are unavailable; pivot-generated columns and some data-dependent checks
remain pending/runtime-dependent. Production approval mechanism remains
unimplemented. State and context foundation is completed under 3.6. See
[WORKFLOW_VALIDATOR.md](WORKFLOW_VALIDATOR.md).

## Completion gates for subsequent work

### 3.6 Workflow State & Execution Context — Completed (MVP)

- [x] 3.6.1 Architecture Audit & State Design
- [x] 3.6.2 Workflow Execution State Schema
- [x] 3.6.3 Node Execution State Schema
- [x] 3.6.4 Per-execution context initialization reusing `PreprocessingContext`
- [x] 3.6.5 Result/artifact references and bounded serializable summaries
- [x] 3.6.6 Deterministic metadata transitions, stale identity/revision rejection,
  sequential node status and structured errors
- [x] 3.6.7 Focused and full non-PNG testing
- [x] 3.6.8 Documentation and sign-off

See [WORKFLOW_STATE_CONTEXT.md](WORKFLOW_STATE_CONTEXT.md) for actual contracts,
test evidence, approval boundary, and limitations. Context initialization always
stops at `awaiting_approval`; no method issues approval or runs operators.

### 3.7 Sequential Workflow Executor — Completed (MVP)

The executor dispatches all 32 operations through existing registry bindings,
uses graph-derived sequential order, checks current validation/revision/dataset
identity, and requires an injected trusted authorization verifier. Its default
verifier denies execution. Actual isolated AI-origin and Manual-origin E2E runs
produced processed CSV and chart JSON; the detailed results, output values,
authorization boundary, and non-transactional failure behavior are in
[WORKFLOW_EXECUTOR.md](WORKFLOW_EXECUTOR.md). There is still no production
approval issuer, public execution API, or frontend execution integration.

### 3.8–3.10 LangGraph Agent Integration — Completed (MVP)

LangGraph 1.3.6 was already declared and installed; dependency versions were not
changed. `app/graphs/types.py`, `intent_router.py`, and `workflow_agent.py` provide
typed input/output/state, structured intent classification, compiled StateGraph,
and conditional routes. General, dataset information, and read-only analysis
reuse existing Agent Chat. Workflow generation/modification reuse the planner,
then the centralized validator. Valid proposals initialize state at
`awaiting_approval`; execution intent is blocked, and the graph never calls the
executor. No checkpointing or memory is enabled.

Focused graph tests: **13 passed**; workflow tests: **200 passed**; full backend
non-PNG regression: **437 passed, 0 failed, 0 skipped**. User-confirmed local
live Gemini verification: **9 passed, 0 failed** across general conversation,
dataset discovery, read-only analysis, workflow generation/modification/
validation, execution blocked, clarification, and unsupported request. The live
run confirmed no executor invocation, approval, or persistence; valid proposals
remain `awaiting_approval`; modification preserves workflow ID and increments
revision. Manual live results and offline automated evidence are separate.
`pip check`,
`compileall app`, and `git diff --check` passed. SHA-256 of 41 dataset storage
files was unchanged. No live Gemini call was repeated during documentation.
Details:
[LANGGRAPH_AGENT_INTEGRATION.md](LANGGRAPH_AGENT_INTEGRATION.md).

### Phase 3.11 — Workflow Regeneration — Completed & Live Verified (MVP)

This phase refines an existing canonical workflow using a user request and
structured validation/runtime feedback. It does not execute a workflow as part
of regeneration. Reuse `WorkflowPlanner`, `WorkflowDefinition`, centralized
`validate_workflow`, revision binding, LangGraph routes, and the existing
fail-closed execution boundary.

#### Subphases and acceptance criteria

| Subphase | Deliverable and acceptance criteria |
|---|---|
| 3.11.1 Regeneration architecture and contracts | Typed request/result identify workflow ID, base revision, dataset identity, user instruction, feedback source, and candidate revision. Invalid/missing identity is rejected without changing the base. |
| 3.11.2 Feedback normalization and redaction | Convert validator issues and safe node execution errors into bounded structured feedback. Do not include dataset rows, secrets, stack traces, or internal paths. Preserve node/operator/parameter paths when present. |
| 3.11.3 Revision and staleness guards | Candidate is based on the exact supplied workflow revision and dataset identity. Successful regeneration uses the same workflow ID and `revision + 1`; stale/concurrent base revisions are rejected. Base workflow and prior approval state remain immutable. |
| 3.11.4 Bounded regeneration context | Assemble only canonical workflow, relevant dataset profile/schema, user change request, and normalized feedback. Treat user text and dataset-derived strings as untrusted data. Bound context size and avoid sending full dataset rows. |
| 3.11.5 Planner-based candidate generation | Reuse the existing structured WorkflowPlanner and its bounded retry. Preserve unaffected intent/configuration where possible; ambiguous changes return clarification. No nested/unbounded retry loop. |
| 3.11.6 Central validation and reference checks | Every candidate passes the existing centralized validator. Keep sequential edges, operator contracts, named results, chart references, and schema checks authoritative; invalid candidates are not returned as successful proposals. |
| 3.11.7 LangGraph regeneration route | Route explicit modification/regeneration requests and safe feedback to the regeneration node. Return a revised proposal awaiting validation/approval; never call the executor or auto-approve. |
| 3.11.8 Automated regression and safety tests | Mock LLM; cover validation feedback, execution failure feedback, revision increment, stale revision, dataset mismatch, clarification, unsupported requests, retry bound, input immutability, no executor calls, and dataset hash preservation. |
| 3.11.9 Documentation and sign-off | Record actual tests and limitations; final live verification completed. |

#### Phase 3.11 completion gate

- Regeneration produces a full canonical `WorkflowDefinition`, not an ad-hoc
  patch that bypasses shared schema or registry contracts.
- `workflow_id` remains stable and revision increments exactly once from the
  accepted base; the original workflow is unchanged.
- Dataset identity is unchanged unless the user explicitly starts a separate
  workflow; dataset changes invalidate the regeneration base.
- Validation feedback is actionable and safely bounded; the central validator
  remains the only authoritative validation rule set.
- Planner failure/ambiguity yields clarification or a safe failure status, not a
  falsely successful workflow.
- No tool, workflow node, file output, approval, or executor is run by the
  regeneration path.
- All focused and regression tests pass, original dataset hashes are unchanged,
  and live Gemini is only run when explicitly requested by the user.

#### Implementation status and verification

Implemented modules: `app/workflows/regeneration.py`, the typed regeneration
contracts, and a LangGraph regeneration route shared with legacy workflow
modification. The implementation uses the existing planner and validator; it
does not create a parallel planning/validation stack. Full details and exact
local live command are in [WORKFLOW_REGENERATION.md](WORKFLOW_REGENERATION.md).

- Focused regeneration + LangGraph tests: **28 passed**.
- Targeted live testing: **6/6 passed**.
- Dynamic chart identity regression: **1/1 passed**.
- Full Live Gemini regeneration: **15/15 passed, 0 failed**.
- Final backend non-PNG regression: **561/561 passed in 30.94 seconds**.
- `pip check`, `compileall app`, live harness syntax compile, and
  `git diff --check`: passed.
- Dataset storage: **41 file hashes unchanged**.
- PNG export local tests were excluded from the final offline regression.
- No workflow executor or workflow operator was invoked by the live harness.

The stateful concurrency acceptance boundary is limited by the absence of
persistence: supplied ID/revision and optional snapshot digest are checked, but
there is no cross-request authoritative store to detect concurrent updates.
The graph does not approve or execute the candidate.

#### Memory and context placement

Phase 3.8–3.10 is stateless per invocation. Short-term conversation memory is
not implemented and is not required for Phase 3.11; regeneration uses an
explicit workflow/revision and bounded feedback input. Workflow-specific context
engineering (selecting and bounding profile, workflow, and feedback context) is
part of 3.11. Broader conversational context engineering remains planned.
Short-term session/checkpoint persistence should be specified under the existing
3.14 Supabase/context persistence milestone before 3.15 Long-term Memory. This
clarifies ownership without changing milestone order. Long-term memory stays at
3.15 and must remain scoped/provenance-aware.

### 3.12–3.15

### Phase 3.12 — Evaluation & Tracing

3.12.1 Architecture & Planning selesai sebagai dokumentasi. 3.12.2 LangSmith
Setup **Completed & Live Verified**: focused tests 9/9, backend non-PNG
regression 570/570, dan explicit connection check `connected=True`. Agent &
LangGraph Tracing (3.12.3) juga **Completed & Live Verified**: harness 6/6,
root/child persistence, correlation, duration, outcome, dan suppression
automatic tracing berhasil diverifikasi. `LANGSMITH_TRACING=false` tetap default.
Subphase 3.12.4 adalah tahap berikutnya; 3.12.5 hingga 3.12.9 belum dimulai:
Workflow Lifecycle Tracing; Performance Monitoring;
Evaluation Dataset; Automated Evaluators; Evaluation & Regression Testing; dan
Documentation & Sign-off. Detail architecture, privacy boundary, trace hierarchy,
metadata contract, evaluator design, dan acceptance criteria ada di
[EVALUATION_TRACING_ARCHITECTURE.md](EVALUATION_TRACING_ARCHITECTURE.md).

Evaluation/tracing (3.12, next after live sign-off), Agent Control & Security (3.13), Supabase and
short-term context/checkpoint persistence (3.14), then Long-term Memory (3.15)
follow in the existing order. Backend human approval and streaming remain planned
capabilities; do not infer them from LangGraph proposal state.

## Future architecture

```text
User prompt + dataset context
 → AI Planner or Manual Builder
 → WorkflowDefinition
 → deterministic Workflow Validator
 → backend approval (planned)
 → isolated execution context (3.6, completed foundation)
 → sequential executor (3.7, completed MVP, authorization-gated)
 → LangGraph Agent Integration (3.8–3.10, completed MVP)
 → registered tools/services
 → results, charts and exports
 → persistence/memory (later planned milestones)
```

The planner still handles intent and ordered operator selection. The validator
checks static structural, dataset, parameter, schema, reference and output
conditions. Future runtime-dependent rules remain executor responsibility.
