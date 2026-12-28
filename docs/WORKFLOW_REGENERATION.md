# Phase 3.11 — Workflow Regeneration

Status: **Completed and Live Verified (MVP)**.
Regeneration creates a new canonical proposal from an explicit base workflow,
user instruction, and optional bounded feedback. It does not execute workflow
operators and does not call the Phase 3.7 executor.

## Architecture

`app/workflows/regeneration.py` owns typed request/feedback/context/result
contracts, safe context construction, revision checks, reuse of the existing
`WorkflowPlanner`, centralized candidate validation, and fresh proposal-state
initialization. It is not a second planner. Planner retry remains bounded by the
existing planner. The generated candidate must pass `validate_workflow` before
it is returned as successful.

LangGraph routes both the backward-compatible `workflow_modification` intent
and the explicit `workflow_regeneration` intent through one regeneration node.
Modification means applying a targeted user-requested change to an existing
proposal; regeneration means rebuilding a complete proposal from the existing
goal plus explicit user and/or validation feedback. Both return a complete
`WorkflowDefinition`, not a patch, and share the same bounded planner and
validator pipeline.
Explicit regeneration requires caller-provided `expected_workflow_id` and
`expected_revision`. Legacy modification may use the supplied base snapshot for
compatibility. General chat, dataset discovery, read-only analysis, workflow
generation, validation, and execution-blocked routes remain separate.

## Typed contracts

- `RegenerationRequest`: canonical base workflow, expected identity/revision,
  optional snapshot digest, bounded instruction/feedback, and optional dataset
  identity assertion.
- `RegenerationFeedback`: source (`user`, `validator`, or `execution`), stable
  code and optional node/operator/parameter path with a bounded message.
- `WorkflowBaseReference`: workflow ID, base revision, dataset filename, and
  SHA-256 of the supplied canonical snapshot.
- `RegenerationContext`: bounded canonical snapshot, schema-only dataset
  metadata, sanitized feedback, and user instruction. Its serialized components
  are capped at 48,000 UTF-8 bytes in total.
- `RegenerationResult`: regenerated, clarification-required, invalid-candidate,
  stale-revision, unsupported, or safe-failure status; successful results carry
  candidate, fresh validation binding, and fresh proposal state.

The backend assigns the original workflow ID, base revision plus one, and base
dataset to the candidate. It does not accept LLM-produced identity/revision as
authoritative. Failed requests leave the input workflow untouched. A candidate
gets a new validator result and a new state at `awaiting_approval` with all node
statuses pending and no approval reference or artifacts.

## Feedback and context boundaries

Feedback is normalized into source/code/node/operator/parameter/message fields.
Credential-like tokens, bearer strings, common API-key patterns, filesystem
paths, and complete traceback blocks (including their terminal exception line)
are redacted. Empty normalized feedback is omitted. Instructions and feedback are labeled untrusted data in planner context;
the existing planner system policy and centralized registry/validator remain
authoritative.

The context contains workflow JSON, selected dataset overview/schema metadata,
the explicit user request, and bounded feedback. It excludes raw rows, binary
artifacts, DataFrames, credentials, and conversation history. The planner adds
the existing operator catalog itself. This filtering is defense-in-depth, not a
complete prompt-injection defense; sanitization cannot guarantee removal of all
secrets or malicious intent. Normal user instructions are otherwise retained.

## Revision and dataset guards

Identity and expected revision must match the supplied base snapshot. An
optional expected snapshot SHA-256 can further bind the request. Dataset filename
replacement is rejected. Central validation and fresh execution-context
initialization recheck current dataset identity before the proposal state is
returned. No persistence or cross-request store exists, so the service cannot
prove that a supplied snapshot is the latest revision across separate or
concurrent sessions. It does not claim distributed concurrency protection.

## Safety and status semantics

- A valid regenerated result is a proposal only; `awaiting_approval` is not an
  approval and does not authorize execution.
- Regeneration never calls registered workflow tools, never invokes the
  executor, and never creates chart or processed-dataset outputs.
- Invalid candidates return validator issues without proposal state.
- Ambiguity returns clarification; unsupported requests and planner failures
  return safe typed outcomes.
- User feedback cannot change the registry or authorization boundary. Runtime
  feedback may be supplied as bounded text but is not treated as trusted state.
- The system has no persistent approved workflow store at this phase.

## Testing evidence

Automated, offline validation in the current implementation session:

- Focused regeneration + LangGraph tests: **28 passed**.
- Full backend non-PNG regression: **561 passed, 0 failed, 0 skipped**.
- `pip check`: passed; no broken requirements.
- `compileall app`: passed.
- Live harness syntax compilation: passed; full Live Gemini verification passed **15/15**.
- `git diff --check`: passed.
- Dataset storage SHA-256 snapshot: **41 files unchanged** across regression.

Focused tests cover typed bounds, feedback redaction, schema-only bounded
context, identity/revision/dataset mismatch, base immutability, invalid
candidates, fresh awaiting-approval state, multiple chart identity, named-result
references, LangGraph routing, and legacy modification compatibility.

Run all live scenarios manually from `backend` with the existing virtual
environment and configured Gemini credentials:

```bash
python -m tests.workflows.live_test_workflow_regeneration
```

This harness calls the real Gemini-backed planner and router. It checks requested
operator/parameter semantics, multiple charts, named result references, identity
and revision, centralized validation, proposal state, ambiguity, stale revision,
unsafe request handling, and dataset/output-storage integrity. It is not part of
pytest collection and was not run during implementation.

## Subphase status

| Subphase | Status | Evidence/implementation |
|---|---|---|
| 3.11.1 Architecture & typed contracts | Completed (MVP) | Pydantic request, feedback, base, context, and result contracts. |
| 3.11.2 Feedback normalization & redaction | Completed (MVP) | Bounded structured feedback and safe redaction. |
| 3.11.3 Revision & stale-state guards | Completed (stateless scope) | ID/revision/dataset checks; optional snapshot digest. Cross-session freshness remains unavailable without persistence. |
| 3.11.4 Bounded context | Completed (MVP) | Canonical workflow and schema metadata only; 48 KB total limit. |
| 3.11.5 Candidate generation | Completed (MVP) | Reuses existing bounded `WorkflowPlanner`. |
| 3.11.6 Candidate validation | Completed (MVP) | Central `validate_workflow`; fresh validation binding and proposal state. |
| 3.11.7 LangGraph routing | Completed (MVP) | Dedicated intent and compatibility routing through one regeneration node. |
| 3.11.8 Automated regression | Completed & Live Verified | 561 full non-PNG; 15/15 Live Gemini; dataset storage unchanged. |
| 3.11.9 Documentation & sign-off | Completed & Live Verified | Final targeted and full live evidence is recorded above. |

## Final sign-off evidence

Final local verification completed:

- Targeted live testing: **6/6 passed**.
- Dynamic chart identity regression: **1/1 passed**.
- Full Live Gemini regeneration: **15/15 passed, 0 failed**.
- Final backend offline non-PNG regression: **561/561 passed in 30.94 seconds**.
- PNG export local tests were excluded from the final offline regression.
- No workflow executor or workflow operator was invoked by the live harness.

## Remaining limitations

- Gemini responses remain nondeterministic; passing these scenarios does not
  guarantee every future generation will succeed.
- No persistent authoritative revision store exists, so stale/concurrent
  cross-request updates cannot be detected reliably.
- LLM may omit unaffected operations or misunderstand a change despite bounded
  context; deterministic validation checks contracts, not full semantic intent.
- Redaction and untrusted-data framing reduce exposure but do not eliminate
  prompt-injection or secret-disclosure risk.
- No checkpointer, conversation memory, Supabase persistence, approval issuer,
  public workflow API, or frontend integration is included.
- A fresh `PreprocessingContext` is initialized for the awaiting-approval state;
  this loads the dataset into isolated memory but invokes no workflow operator.
- Production security and runtime success are not claimed.

Phase 3.12 Evaluation & Tracing is the next roadmap milestone.
