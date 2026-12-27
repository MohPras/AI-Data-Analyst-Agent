# Workflow Architecture

Target flow: Dataset Source → Structured Workflow Draft → Validator → User
Approval → Executor → Existing Services/Tools → Results. Workflow execution,
backend approval, persistence, LangGraph, dan memory adalah planned Phase 3/4.

AI-generated dan manual draft menggunakan shared state yang mencakup dataset
reference, nodes, edges, parameters, revision, validation, dan approval status.
Frontend state bukan authorization dan tidak boleh mengaktifkan execution.
# Hybrid frontend audit note

The current frontend provides an AI Workflow/Manual Builder shell, shared draft
state, a five-category operator library, node configuration popup, dataset
selection, and a read-only AI Assistant context. It deliberately stops before
planner, validator, approval, executor, persistence, memory, and real execution.

The current canvas allows node connections for draft visualization. Sequential
ordering and tool authorization remain planned Phase 3 backend responsibilities;
they must not be inferred from the frontend canvas.
