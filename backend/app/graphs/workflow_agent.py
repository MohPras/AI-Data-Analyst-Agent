"""LangGraph orchestration across the assistant, planner, validator and state."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from langgraph.graph import END, START, StateGraph

from app.core.agent_tracing import AgentTracer, automatic_tracing_disabled, trace_metadata
from app.graphs.intent_router import IntentRouter
from app.graphs.types import (
    AgentIntent,
    GraphInvocationInput,
    GraphInvocationOutput,
    IntentClassification,
    WorkflowAgentState,
)
from app.schemas.workflow import WorkflowDefinition
from app.services import agent_service
from app.workflows.execution_context import ExecutionContextInitializationError, initialize_execution_context
from app.workflows.execution_state import WorkflowExecutionStatus
from app.workflows.planner import PlanningResult, WorkflowPlanner
from app.workflows.regeneration import (
    RegenerationRequest,
    RegenerationStatus,
    regenerate_workflow,
)
from app.workflows.validation_types import WorkflowValidationResult
from app.workflows.validator import validate_workflow


class LangGraphWorkflowAgent:
    """Compile and invoke a bounded graph; this graph never executes workflows."""

    def __init__(
        self,
        *,
        llm: Any | None = None,
        intent_router: IntentRouter | None = None,
        planner: Any | None = None,
        assistant: Any | None = None,
        tracer: AgentTracer | None = None,
    ):
        self._llm = llm
        self._intent_router = intent_router or IntentRouter(model_provider=self._model)
        self._planner = planner
        self._assistant = assistant or agent_service.chat
        self._tracer = tracer or AgentTracer()
        self._graph = self._compile()

    def _model(self) -> Any:
        if self._llm is None:
            from app.core.llm import get_llm

            self._llm = get_llm()
        return self._llm

    @property
    def compiled_graph(self):
        """Return the compiled graph for inspection/testing; no checkpointer is attached."""
        return self._graph

    def invoke(self, request: GraphInvocationInput | dict[str, Any]) -> GraphInvocationOutput:
        invocation = request if isinstance(request, GraphInvocationInput) else GraphInvocationInput.model_validate(request)
        request_id = str(uuid4())
        root = self._tracer.start("agent_invocation", trace_metadata(request_id, status="started"))
        try:
            # Custom metadata-only traces remain enabled, while LangChain's
            # automatic callback tracing is explicitly suppressed here. This
            # prevents raw graph state, prompts, and model responses from being
            # submitted by nested integrations.
            with automatic_tracing_disabled():
                state = self._graph.invoke({"request": invocation, "request_id": request_id})
            classification = state.get("classification")
            intent = classification.intent if classification else AgentIntent.CLARIFICATION_REQUIRED
            output = GraphInvocationOutput(
                intent=intent,
                status=state.get("status", "routing_failed"),
                message=state.get("message", "Permintaan belum dapat diproses."),
                workflow=state.get("workflow"),
                validation=state.get("validation"),
                execution_state=state.get("execution_state"),
                regeneration=state.get("regeneration"),
                tool_executions=state.get("tool_executions", []),
                request_id=request_id,
            )
            self._tracer.finish(root, status=output.status, outcome=output.status)
            return output
        except Exception as exc:
            output = GraphInvocationOutput(
                intent=AgentIntent.CLARIFICATION_REQUIRED,
                status="routing_failed",
                message=f"Orkestrasi gagal ({type(exc).__name__}); detail internal tidak ditampilkan.",
                request_id=request_id,
            )
            self._tracer.finish(root, status="routing_failed", outcome="error", error_category=type(exc).__name__)
            return output

    def _compile(self):
        builder = StateGraph(WorkflowAgentState)
        builder.add_node("classify_intent", self._traced_node("classify_intent", self._classify_intent))
        builder.add_node("assistant", self._traced_node("assistant", self._assistant_node))
        builder.add_node("plan_workflow", self._traced_node("plan_workflow", self._plan_workflow))
        builder.add_node("regenerate_workflow", self._traced_node("regenerate_workflow", self._regenerate_workflow))
        builder.add_node("validate_workflow", self._traced_node("validate_workflow", self._validate_planned_workflow))
        builder.add_node("validate_existing", self._traced_node("validate_existing", self._validate_existing_workflow))
        builder.add_node("block_execution", self._traced_node("block_execution", self._block_execution))
        builder.add_node("clarify", self._traced_node("clarify", self._clarify))
        builder.add_node("unsupported", self._traced_node("unsupported", self._unsupported))
        builder.add_edge(START, "classify_intent")
        builder.add_conditional_edges(
            "classify_intent",
            self._route,
            {
                "assistant": "assistant",
                "planner": "plan_workflow",
                "regeneration": "regenerate_workflow",
                "validation": "validate_existing",
                "execution_blocked": "block_execution",
                "clarify": "clarify",
                "unsupported": "unsupported",
            },
        )
        builder.add_conditional_edges(
            "plan_workflow",
            self._after_planning,
            {"validate": "validate_workflow", "end": END},
        )
        for node_name in ("assistant", "validate_workflow", "validate_existing", "regenerate_workflow", "block_execution", "clarify", "unsupported"):
            builder.add_edge(node_name, END)
        return builder.compile()

    def _traced_node(self, name: str, handler: Any) -> Any:
        def wrapped(state: WorkflowAgentState) -> dict[str, Any]:
            parent = self._tracer.start(name, trace_metadata(state.get("request_id", ""), node=name))
            try:
                result = handler(state)
                self._tracer.finish(parent, status=str(result.get("status", "completed")), outcome="success")
                return result
            except Exception as exc:
                self._tracer.finish(parent, status="failed", outcome="error", error_category=type(exc).__name__)
                raise
        return wrapped

    def _classify_intent(self, state: WorkflowAgentState) -> dict[str, Any]:
        try:
            classification = self._intent_router.classify(state["request"])
        except Exception as exc:
            classification = IntentClassification(
                intent=AgentIntent.CLARIFICATION_REQUIRED,
                reason=type(exc).__name__,
                clarification="Intent belum dapat ditentukan. Coba jelaskan tujuan atau workflow yang dimaksud.",
            )
            return {"classification": classification, "status": "routing_failed", "message": classification.clarification}
        return {"classification": classification}

    @staticmethod
    def _route(state: WorkflowAgentState) -> str:
        classification = state.get("classification")
        if classification is None or state.get("status") == "routing_failed":
            return "clarify"
        if classification.intent in {
            AgentIntent.GENERAL_CONVERSATION,
            AgentIntent.DATASET_INFORMATION,
            AgentIntent.READ_ONLY_ANALYSIS,
        }:
            return "assistant"
        if classification.intent == AgentIntent.WORKFLOW_GENERATION:
            return "planner"
        if classification.intent in {AgentIntent.WORKFLOW_MODIFICATION, AgentIntent.WORKFLOW_REGENERATION}:
            return "regeneration"
        if classification.intent == AgentIntent.WORKFLOW_VALIDATION:
            return "validation"
        if classification.intent == AgentIntent.WORKFLOW_EXECUTION:
            return "execution_blocked"
        if classification.intent == AgentIntent.UNSUPPORTED_REQUEST:
            return "unsupported"
        return "clarify"

    def _assistant_node(self, state: WorkflowAgentState) -> dict[str, Any]:
        request = state["request"]
        try:
            result = self._assistant(request.message, request.dataset_filename)
            return {
                "status": "assistant_response",
                "message": result["message"],
                "tool_executions": result.get("tool_executions", []),
            }
        except Exception as exc:
            return {
                "status": "assistant_failed",
                "message": f"Assistant gagal memproses permintaan ({type(exc).__name__}). Coba lagi.",
            }

    def _plan_workflow(self, state: WorkflowAgentState) -> dict[str, Any]:
        request = state["request"]
        classification = state["classification"]
        existing = request.existing_workflow
        filename = request.dataset_filename
        instruction = request.message
        if not filename:
            return {"status": "clarification_required", "message": "Pilih dataset sebelum meminta workflow analysis."}
        try:
            planner = self._planner or WorkflowPlanner(llm=self._model())
            planning_result = planner.plan(instruction, filename)
        except Exception as exc:
            return {"status": "planning_failed", "message": f"Workflow Planner gagal ({type(exc).__name__}); detail internal tidak ditampilkan."}
        if not isinstance(planning_result, PlanningResult):
            planning_result = PlanningResult.model_validate(planning_result)
        if planning_result.status != "plan_generated" or planning_result.workflow is None:
            status = planning_result.status
            if status == "planning_failed":
                message = "Workflow Planner gagal setelah bounded attempts; detail provider/internal tidak ditampilkan."
            else:
                message = planning_result.explanation or "Planner meminta klarifikasi."
            return {"planning_result": planning_result, "status": status, "message": message}

        workflow = planning_result.workflow
        return {
            "planning_result": planning_result.model_copy(update={"workflow": workflow}),
            "workflow": workflow,
            "status": "planned",
            "message": planning_result.explanation or "Workflow proposal dibuat dan menunggu validasi.",
        }

    def _regenerate_workflow(self, state: WorkflowAgentState) -> dict[str, Any]:
        request = state["request"]
        existing = request.existing_workflow
        if existing is None:
            return {
                "status": "clarification_required",
                "message": "Lampirkan workflow dan revision yang menjadi dasar regenerasi.",
            }
        classification = state.get("classification")
        if classification and classification.intent == AgentIntent.WORKFLOW_REGENERATION and (
            request.expected_workflow_id is None or request.expected_revision is None
        ):
            return {
                "status": "clarification_required",
                "message": "Sertakan workflow_id dan expected_revision dari snapshot workflow yang akan diregenerasi.",
            }
        expected_id = request.expected_workflow_id or existing.workflow_id
        expected_revision = request.expected_revision or existing.revision
        try:
            typed_request = RegenerationRequest(
                base_workflow=existing,
                expected_workflow_id=expected_id,
                expected_revision=expected_revision,
                expected_snapshot_sha256=request.expected_snapshot_sha256,
                instruction=request.message,
                feedback=request.regeneration_feedback,
                dataset_filename=request.dataset_filename,
            )
        except Exception as exc:
            return {
                "status": "regeneration_failed",
                "message": f"Regeneration request tidak valid ({type(exc).__name__}).",
            }
        result = regenerate_workflow(typed_request, planner=self._planner or WorkflowPlanner(llm=self._model()))
        output: dict[str, Any] = {
            "regeneration": result,
            "workflow": result.workflow,
            "validation": result.validation,
            "execution_state": result.execution_state,
            "status": "awaiting_approval" if result.status == RegenerationStatus.REGENERATED else result.status.value,
            "message": result.message,
        }
        if result.status == RegenerationStatus.CLARIFICATION_REQUIRED:
            output["message"] = result.clarification or result.message
        return output

    @staticmethod
    def _after_planning(state: WorkflowAgentState) -> str:
        return "validate" if state.get("workflow") is not None else "end"

    @staticmethod
    def _validate_planned_workflow(state: WorkflowAgentState) -> dict[str, Any]:
        workflow = state["workflow"]
        validation = validate_workflow(workflow)
        if validation.status.value != "valid" or not validation.is_valid:
            issue_count = len(validation.errors) + len(validation.warnings)
            return {
                "validation": validation,
                "workflow": workflow,
                "status": "workflow_rejected",
                "message": f"Workflow proposal ditolak oleh centralized validator ({validation.status.value}; {issue_count} issue).",
            }
        try:
            context = initialize_execution_context(workflow, validation)
        except (ExecutionContextInitializationError, OSError, ValueError) as exc:
            return {
                "validation": validation,
                "workflow": workflow,
                "status": "proposal_context_failed",
                "message": f"Workflow valid tetapi execution context belum dapat disiapkan ({type(exc).__name__}).",
            }
        return {
            "validation": validation,
            "workflow": workflow,
            "execution_context": context,
            "execution_state": context.state,
            "status": "awaiting_approval",
            "message": "Workflow tervalidasi dan menunggu approval. Belum ada operator yang dijalankan.",
        }

    @staticmethod
    def _validate_existing_workflow(state: WorkflowAgentState) -> dict[str, Any]:
        workflow = state["request"].existing_workflow
        if workflow is None:
            return {"status": "clarification_required", "message": "Lampirkan workflow yang akan divalidasi."}
        validation = validate_workflow(workflow)
        return {
            "workflow": workflow,
            "validation": validation,
            "status": "workflow_validation_complete",
            "message": f"Validasi workflow selesai dengan status {validation.status.value}; valid tidak berarti approved.",
        }

    @staticmethod
    def _block_execution(state: WorkflowAgentState) -> dict[str, Any]:
        return {
            "status": "execution_blocked",
            "message": "Workflow execution diblokir: graph ini tidak menerbitkan approval atau authorization tepercaya. Validasi workflow saja tidak mengizinkan execution.",
        }

    @staticmethod
    def _clarify(state: WorkflowAgentState) -> dict[str, Any]:
        classification = state.get("classification")
        return {
            "status": state.get("status", "clarification_required"),
            "message": (classification.clarification if classification else None)
            or state.get("message")
            or "Mohon jelaskan tujuan permintaan atau workflow yang dimaksud.",
        }

    @staticmethod
    def _unsupported(state: WorkflowAgentState) -> dict[str, Any]:
        return {
            "status": "unsupported_request",
            "message": "Permintaan tidak didukung. Graph tidak menjalankan arbitrary code atau tool di luar operator terdaftar.",
        }
