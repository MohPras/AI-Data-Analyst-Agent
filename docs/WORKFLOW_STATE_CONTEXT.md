# Phase 3.6 — Workflow State & Execution Context

Status: **Completed untuk fondasi MVP (3.6.1–3.6.8)**. Implementasi menyediakan
serializable workflow/node state, deterministic metadata transitions, dan runtime
context isolation per execution. Ini belum menjalankan workflow operator.

## Module ownership

| Module | Responsibility |
|---|---|
| `backend/app/workflows/execution_state.py` | Pydantic lifecycle, identity, validation/approval references, node states, progress, safe errors, result/artifact references. |
| `backend/app/workflows/state_transitions.py` | Pure state transitions; enforces validation, sequential node order, terminal state, and progress rules without dispatching tools. |
| `backend/app/workflows/execution_context.py` | Explicit context initialization, workflow/dataset binding, per-execution runtime `PreprocessingContext`, and bounded reference registration. |
| `backend/app/services/preprocessing_context.py` | Existing working DataFrame copy, history, named result registry, and chart registry; reused without a duplicate dataframe context. |
| `backend/app/workflows/validation_rules.py` | Existing graph-derived order plus dataset identity fingerprint helper, shared with the validator. |

Canonical `WorkflowDefinition` remains the definition contract. Execution state
stores its JSON snapshot and SHA-256 fingerprint; it does not redefine workflow
nodes, parameters, edges, or presentation.

## State contracts

`WorkflowExecutionState` binds `execution_id`, workflow ID/revision, exact JSON
snapshot, dataset identity, validation reference, lifecycle and approval status,
graph-derived order, node states, progress, timestamps/duration, structured error,
and runtime references. Dataset identity uses stored filename, format, byte size,
and UTC modified timestamp. The matching fingerprint is included in the
`WorkflowValidationResult`, so initialization rejects validation made against a
different observable file identity.

Lifecycle values are `draft`, `validated`, `awaiting_approval`, `approved`,
`running`, `completed`, `failed`, and `cancelled`. Approval is a separate field
(`not_approved`, `required`, `approved`, `rejected`, `invalidated`). Node states
are `pending`, `running`, `completed`, `failed`, and `skipped`. Pydantic
cross-field checks reject stale identity/revision, contradictory validation and
approval fields, inconsistent timestamps, mismatched topology, and inconsistent
progress counts.

`ExecutionProgress.percent` is the percentage of nodes that have reached a
terminal state (completed, failed, or skipped). A failed run can therefore be
100% concluded while still having failed status.

## Initialization and runtime ownership

`initialize_execution_context(workflow, validation)` requires a valid result for
the exact workflow identity and revision, a matching current dataset fingerprint,
and a supported single sequential topology. It uses existing dataset metadata
and `PreprocessingContext` once for the runtime working copy, then checks file
metadata again for a change during initialization. It creates a fresh context
and an `awaiting_approval` state with `approval_status=required` every time.
Initialization does not bind tools, call a workflow operator, modify the source
file, create result/artifact data, or start execution.

Runtime `PreprocessingContext` is held only on the Python context wrapper and is
not part of the Pydantic state or JSON serialization. Existing result and chart
registries remain execution-local. State stores only typed ownership references
and small JSON summaries (maximum 32 top-level keys and 8 KiB each), never a
DataFrame, full analysis object, Plotly figure, or binary artifact. References
must match the workflow producer and execution ID; registration requires the
producer node to be running. Processed dataset reference schema exists, but no
method writes or registers a processed file in this phase.

## Transition and approval boundary

- Draft can become validated only with a current `valid` validation result.
- Validated can become awaiting approval; this changes approval status to
  `required`, never `approved`.
- `transition_workflow()` deliberately has no transition to `approved`.
- A running state requires a matching externally supplied approval reference;
  no approval endpoint, verifier, or issuance function exists in Phase 3.6.
- Node transitions require workflow state `running`, enforce one node at a time
  and completed upstream nodes, and never call the node's operator.
- Node failure records a safe structured error and marks later sequential nodes
  skipped. Completed/failed/cancelled states cannot be restarted.
- Cancellation invalidates any approval reference carried by the state.

`ApprovalReference` is only a typed contract for a future trusted authority. It
is not cryptographic proof, authorization, or a security boundary. Callers must
not accept state JSON from an untrusted client as an approved state. This phase
contains no public API or persistence boundary that issues approval.

## Result/artifact contracts

Runtime result references include execution ID, logical name, producer node,
result kind (`dataframe` or `structured`), and bounded summary. Chart references
include execution ID, artifact ID, producer, media type, and bounded metadata.
Processed dataset references identify the execution, save node, filename, and
format. These are references only; Phase 3.6 does not run analysis, create chart
artifacts, save processed files, or export files.

## Test evidence

Using the existing project virtualenv:

- Focused state/context + validator/planner/registry/schema tests: **175 passed**.
- Full backend non-PNG regression: **412 passed, 0 failed, 0 skipped**.
- `pip check`: passed (no broken requirements; pip emitted a cache permission
  warning and disabled its cache).
- `compileall app`: passed.
- SHA-256 comparison: **41 dataset files unchanged** before/after tests.
- No Gemini API or PNG/Kaleido test was run.

Commands:

```bash
python -m pytest tests/workflows/test_execution_state.py tests/workflows/test_state_transitions.py tests/workflows/test_execution_context.py tests/workflows/test_validation_types.py tests/workflows/test_workflow_validator.py tests/workflows/test_workflow_planner.py tests/workflows/test_operator_registry.py tests/workflows/test_workflow_schema.py -q
python -m pytest tests --ignore=tests/visualization/test_png_export_local.py -q
python -m pip check
python -m compileall -q app
```

## Remaining limitations

- Dataset stale detection uses file metadata, not a content digest. A file
  rewritten while preserving filename, size, and modification timestamp could
  evade this identity check; original dataset APIs do not overwrite files.
- Existing Pandas loading limits are checked after parsing; parsing timeout and
  granular memory quota remain deferred security work.
- No process-wide execution manager, persistence, API endpoint, production
  approval mechanism, automatic retry, resume, LangGraph, or cross-process
  recovery exists. The sequential executor was implemented separately in Phase
  3.7; it is documented in [WORKFLOW_EXECUTOR.md](WORKFLOW_EXECUTOR.md).
- State-transition helpers maintain metadata only; the Phase 3.7 executor
  orchestrates real operators separately. In-memory state is not persisted and
  cannot recover after process loss.
- No production security claim is made.

This document describes the Phase 3.6 foundation. Phase 3.7 now consumes this
context and is completed for MVP; see [WORKFLOW_EXECUTOR.md](WORKFLOW_EXECUTOR.md).
