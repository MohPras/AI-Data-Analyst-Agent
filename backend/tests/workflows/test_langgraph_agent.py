from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from app.graphs.intent_router import IntentRouter
from app.graphs.types import AgentIntent, GraphInvocationInput, IntentClassification
from app.graphs.workflow_agent import LangGraphWorkflowAgent
from app.schemas.workflow import (
    DatasetReference,
    WorkflowDefinition,
    WorkflowMetadata,
    WorkflowNode,
)
from app.services import dataset_service
from app.workflows.execution_state import WorkflowExecutionStatus
from app.workflows.planner import PlanningResult
from app.workflows.regeneration import WorkflowChangeContract, WorkflowChangeOperation


SALES_DIRTY = Path(__file__).resolve().parents[2] / "storage" / "datasets" / "original" / "sales_dirty.csv"


class _Router:
    def __init__(self, intent: AgentIntent, clarification: str | None = None):
        self.intent = intent
        self.clarification = clarification
        self.calls = 0

    def classify(self, request):
        self.calls += 1
        return IntentClassification(intent=self.intent, clarification=self.clarification)


class _Assistant:
    def __init__(self):
        self.calls = []

    def __call__(self, message, dataset_filename):
        self.calls.append((message, dataset_filename))
        return {"message": "deterministic assistant response", "tool_executions": [{"tool_name": "list_datasets", "status": "completed", "arguments": {}}]}


class _Planner:
    def __init__(self, result):
        self.result = result
        self.calls = []

    def plan(self, instruction, filename, **kwargs):
        self.calls.append((instruction, filename))
        return self.result


def _workflow(filename="sales_dirty.csv", workflow_id="wf_graph_existing", revision=4):
    return WorkflowDefinition(
        schema_version="1.0",
        workflow_id=workflow_id,
        revision=revision,
        origin="manual",
        metadata=WorkflowMetadata(name="Graph fixture", description="Single source workflow"),
        dataset=DatasetReference(filename=filename),
        nodes=[WorkflowNode(id="load", operator_id="load_dataset", parameters={"filename": filename})],
        edges=[],
    )


def _planned(workflow):
    return PlanningResult(status="plan_generated", workflow=workflow, explanation="mocked planner proposal",
        change_contract=WorkflowChangeContract(operations=[WorkflowChangeOperation(kind="regenerate")]))


def _isolated_dataset(monkeypatch, tmp_path):
    storage = tmp_path / "original"
    storage.mkdir()
    target = storage / "sales_dirty.csv"
    target.write_bytes(SALES_DIRTY.read_bytes())
    monkeypatch.setattr(dataset_service, "DATASET_DIR", storage)
    return target


def test_graph_compiles_with_typed_state_and_bounded_routing():
    router = _Router(AgentIntent.GENERAL_CONVERSATION)
    assistant = _Assistant()
    graph = LangGraphWorkflowAgent(intent_router=router, assistant=assistant)
    assert graph.compiled_graph is not None
    result = graph.invoke(GraphInvocationInput(message="Hello"))
    assert result.intent == AgentIntent.GENERAL_CONVERSATION
    assert result.status == "assistant_response"
    assert result.message == "deterministic assistant response"
    assert result.tool_executions[0]["tool_name"] == "list_datasets"
    assert router.calls == 1
    assert len(assistant.calls) == 1


@pytest.mark.parametrize("intent", [
    AgentIntent.GENERAL_CONVERSATION,
    AgentIntent.DATASET_INFORMATION,
    AgentIntent.READ_ONLY_ANALYSIS,
])
def test_general_dataset_and_read_only_intents_preserve_existing_assistant(intent):
    assistant = _Assistant()
    graph = LangGraphWorkflowAgent(intent_router=_Router(intent), assistant=assistant)
    result = graph.invoke({"message": "Tell me about the data", "dataset_filename": "sales_dirty.csv"})
    assert result.intent == intent
    assert result.status == "assistant_response"
    assert assistant.calls == [("Tell me about the data", "sales_dirty.csv")]


def test_workflow_generation_validates_and_returns_awaiting_approval_without_execution(monkeypatch, tmp_path):
    original = _isolated_dataset(monkeypatch, tmp_path)
    original_hash = hashlib.sha256(original.read_bytes()).hexdigest()
    workflow = _workflow()
    planner = _Planner(_planned(workflow))
    graph = LangGraphWorkflowAgent(intent_router=_Router(AgentIntent.WORKFLOW_GENERATION), planner=planner)
    result = graph.invoke({"message": "Load the selected dataset", "dataset_filename": "sales_dirty.csv"})

    assert result.status == "awaiting_approval"
    assert result.workflow == workflow
    assert result.validation is not None and result.validation.is_valid
    assert result.execution_state is not None
    assert result.execution_state.status == WorkflowExecutionStatus.AWAITING_APPROVAL
    assert result.execution_state.approval_status.value == "required"
    assert all(node.status.value == "pending" for node in result.execution_state.node_states)
    assert planner.calls == [("Load the selected dataset", "sales_dirty.csv")]
    assert hashlib.sha256(original.read_bytes()).hexdigest() == original_hash
    assert sorted(item.name for item in tmp_path.iterdir()) == ["original"]


def test_workflow_modification_is_a_new_revision_and_preserves_identity(monkeypatch, tmp_path):
    _isolated_dataset(monkeypatch, tmp_path)
    existing = _workflow(workflow_id="wf_to_modify", revision=9)
    planner = _Planner(_planned(_workflow(workflow_id="planner_generated_id", revision=1)))
    graph = LangGraphWorkflowAgent(intent_router=_Router(AgentIntent.WORKFLOW_MODIFICATION), planner=planner)
    result = graph.invoke({"message": "Add a summary step", "existing_workflow": existing})

    assert result.status == "awaiting_approval"
    assert result.workflow.workflow_id == existing.workflow_id
    assert result.workflow.revision == existing.revision + 1
    assert result.execution_state.workflow_revision == existing.revision + 1
    assert "Current workflow JSON" in planner.calls[0][0]
    assert planner.calls[0][1] == existing.dataset.filename


def test_workflow_modification_without_existing_workflow_requests_clarification():
    planner = _Planner(_planned(_workflow()))
    graph = LangGraphWorkflowAgent(intent_router=_Router(AgentIntent.WORKFLOW_MODIFICATION), planner=planner)
    result = graph.invoke({"message": "Change the chart"})
    assert result.status == "clarification_required"
    assert not planner.calls


def test_workflow_validation_uses_central_validator_and_does_not_approve(monkeypatch, tmp_path):
    _isolated_dataset(monkeypatch, tmp_path)
    graph = LangGraphWorkflowAgent(intent_router=_Router(AgentIntent.WORKFLOW_VALIDATION))
    result = graph.invoke({"message": "Validate this", "existing_workflow": _workflow()})
    assert result.status == "workflow_validation_complete"
    assert result.validation.is_valid
    assert result.execution_state is None


def test_invalid_generated_workflow_is_rejected_by_central_validator(monkeypatch, tmp_path):
    _isolated_dataset(monkeypatch, tmp_path)
    invalid = WorkflowDefinition(
        schema_version="1.0", workflow_id="wf_invalid_proposal", revision=1, origin="ai",
        metadata=WorkflowMetadata(name="Invalid proposal"),
        dataset=DatasetReference(filename="sales_dirty.csv"),
        nodes=[
            WorkflowNode(id="load", operator_id="load_dataset", parameters={"filename": "sales_dirty.csv"}),
            WorkflowNode(id="drop", operator_id="drop_columns", parameters={"columns": ["missing_col"]}),
        ],
        edges=[{"source": "load", "target": "drop"}],
    )
    graph = LangGraphWorkflowAgent(
        intent_router=_Router(AgentIntent.WORKFLOW_GENERATION),
        planner=_Planner(_planned(invalid)),
    )
    result = graph.invoke({"message": "Remove a column", "dataset_filename": "sales_dirty.csv"})
    assert result.status == "workflow_rejected"
    assert result.validation is not None and not result.validation.is_valid
    assert result.execution_state is None


def test_ambiguous_and_unsupported_intents_are_safe_terminal_paths():
    clarify = LangGraphWorkflowAgent(
        intent_router=_Router(AgentIntent.CLARIFICATION_REQUIRED, "Which dataset do you mean?")
    ).invoke({"message": "Analyze it"})
    unsupported = LangGraphWorkflowAgent(
        intent_router=_Router(AgentIntent.UNSUPPORTED_REQUEST)
    ).invoke({"message": "Run arbitrary code"})
    assert clarify.status == "clarification_required"
    assert clarify.message == "Which dataset do you mean?"
    assert unsupported.status == "unsupported_request"
    assert "arbitrary code" in unsupported.message


def test_execution_intent_is_blocked_and_never_calls_executor():
    assistant = _Assistant()
    planner = _Planner(_planned(_workflow()))
    result = LangGraphWorkflowAgent(
        intent_router=_Router(AgentIntent.WORKFLOW_EXECUTION),
        assistant=assistant,
        planner=planner,
    ).invoke({"message": "Run this workflow"})
    assert result.status == "execution_blocked"
    assert result.execution_state is None
    assert not assistant.calls
    assert not planner.calls


def test_intent_router_uses_structured_llm_output():
    class _Structured:
        def invoke(self, prompt):
            assert "not isolated keyword matches" in prompt
            return {"intent": "workflow_validation", "reason": "explicit workflow validation"}

    class _LLM:
        def with_structured_output(self, schema):
            assert schema is IntentClassification
            return _Structured()

    result = IntentRouter(llm=_LLM()).classify(GraphInvocationInput(message="Please validate my workflow"))
    assert result.intent == AgentIntent.WORKFLOW_VALIDATION


def test_graph_has_no_automatic_planner_retry_loop_or_persistence():
    graph = LangGraphWorkflowAgent(intent_router=_Router(AgentIntent.UNSUPPORTED_REQUEST))
    graph_nodes = set(graph.compiled_graph.get_graph().nodes)
    assert {"classify_intent", "assistant", "plan_workflow", "validate_workflow", "validate_existing", "block_execution"} <= graph_nodes
    assert not hasattr(graph.compiled_graph, "checkpointer") or graph.compiled_graph.checkpointer is None
