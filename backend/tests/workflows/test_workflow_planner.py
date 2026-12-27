from unittest.mock import Mock
import pandas as pd
import pytest

from app.workflows.planner import PlannerDraft, WorkflowPlanner


PROFILE = {"overview": {"filename": "sales.csv", "column_names": ["date", "quantity", "price"]}, "quality": {"total_rows": 3}, "column_profiles": []}


@pytest.fixture(autouse=True)
def isolated_dataset(monkeypatch, tmp_path):
    path = tmp_path / "sales.csv"
    path.write_text("quantity,price,date\n1,2,2025-01-01\n", encoding="utf-8")
    monkeypatch.setattr("app.services.dataset_service.get_dataset_path", lambda _: path)
    monkeypatch.setattr("app.services.dataset_service.get_dataset_metadata", lambda _: {"format": "csv"})
    monkeypatch.setattr("app.services.dataset_service.load_dataset", lambda _: pd.DataFrame({"quantity": [1], "price": [2], "date": ["2025-01-01"]}))


def draft(*nodes):
    return PlannerDraft.model_validate({"workflow_name": "Sales plan", "nodes": list(nodes), "edges": [{"source": nodes[i]["id"], "target": nodes[i + 1]["id"]} for i in range(len(nodes) - 1)], "explanation": "Demo plan"})


def make_llm(response):
    structured = Mock()
    structured.invoke.return_value = response
    llm = Mock()
    llm.with_structured_output.return_value = structured
    return llm


def test_planner_converts_structured_response(monkeypatch):
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: PROFILE)
    response = draft({"id": "load", "operator_id": "load_dataset", "parameters": {"filename": "sales.csv"}}, {"id": "stats", "operator_id": "descriptive_statistics", "parameters": {"columns": ["quantity"]}})
    result = WorkflowPlanner(make_llm(response)).plan("summarize quantity", "sales.csv")
    assert result.status == "plan_generated"
    assert [node.operator_id for node in result.workflow.nodes] == ["load_dataset", "descriptive_statistics"]


def test_unknown_operator_is_rejected(monkeypatch):
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: PROFILE)
    response = draft({"id": "load", "operator_id": "load_dataset"}, {"id": "bad", "operator_id": "not_registered"})
    result = WorkflowPlanner(make_llm(response)).plan("do something", "sales.csv")
    assert result.status == "planning_failed"
    assert "Unknown workflow operator" in result.error


def test_missing_dataset_returns_typed_failure(monkeypatch):
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: (_ for _ in ()).throw(FileNotFoundError("missing")))
    result = WorkflowPlanner(make_llm(None)).plan("summarize", "missing.csv")
    assert result.status == "planning_failed"
    assert result.workflow is None


def test_clarification_state(monkeypatch):
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: PROFILE)
    response = PlannerDraft.model_validate({"workflow_name": "clarify", "nodes": [{"id": "load", "operator_id": "load_dataset"}], "clarification": "Kolom mana yang dianalisis?"})
    result = WorkflowPlanner(make_llm(response)).plan("analyze it", "sales.csv")
    assert result.status == "clarification_required"


def test_planner_never_resolves_or_executes_tools(monkeypatch):
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: PROFILE)
    monkeypatch.setattr("app.workflows.planner.resolve_tool_binding", lambda *_: (_ for _ in ()).throw(AssertionError("tool execution binding requested")), raising=False)
    response = draft({"id": "load", "operator_id": "load_dataset"})
    llm = make_llm(response)
    result = WorkflowPlanner(llm).plan("load dataset", "sales.csv")
    assert result.status == "plan_generated"
    llm.with_structured_output.return_value.invoke.assert_called_once()


def test_calculated_operands_and_named_references_are_canonicalized(monkeypatch):
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: PROFILE)
    response = draft(
        {"id": "load", "operator_id": "load_dataset"},
        {"id": "calc", "operator_id": "create_calculated_column", "parameters": {"left": "quantity", "right": "price", "new_column": "revenue", "operation": "multiply"}},
        {"id": "group", "operator_id": "group_by_analysis", "parameters": {"group_columns": ["date"], "aggregations": [{"column": "price", "agg": "sum"}]}},
        {"id": "chart", "operator_id": "create_bar_chart", "parameters": {"x_column": "date", "y_column": "price"}},
    )
    result = WorkflowPlanner(make_llm(response)).plan("buat analisis", "sales.csv")
    assert result.status == "plan_generated"
    assert result.workflow.nodes[1].parameters["left"] == {"type": "column", "value": "quantity"}
    assert result.workflow.nodes[2].result_reference.producer_node_id == "group"
    assert result.workflow.nodes[3].chart_reference.producer_node_id == "chart"


def test_branching_and_disconnected_nodes_are_rejected(monkeypatch):
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: PROFILE)
    response = PlannerDraft.model_validate({"workflow_name": "bad", "nodes": [{"id": "load", "operator_id": "load_dataset"}, {"id": "a", "operator_id": "descriptive_statistics"}, {"id": "b", "operator_id": "frequency_analysis"}], "edges": [{"source": "load", "target": "a"}, {"source": "load", "target": "b"}]})
    result = WorkflowPlanner(make_llm(response)).plan("analisis", "sales.csv")
    assert result.status == "planning_failed"
    assert "sequential" in result.error.lower() or "branch" in result.error.lower()


def test_unsupported_request_has_typed_status(monkeypatch):
    result = WorkflowPlanner().plan("buat kode python arbitrary", "sales.csv")
    assert result.status == "unsupported_request"


def test_retry_uses_feedback_and_accepts_corrected_plan(monkeypatch):
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: PROFILE)
    bad = draft({"id": "load", "operator_id": "load_dataset"}, {"id": "bad", "operator_id": "not_registered"})
    good = draft({"id": "load", "operator_id": "load_dataset"})
    structured = Mock()
    structured.invoke.side_effect = [bad, good]
    llm = Mock()
    llm.with_structured_output.return_value = structured
    result = WorkflowPlanner(llm, max_attempts=2).plan("ringkas dataset", "sales.csv")
    assert result.status == "plan_generated"
    assert structured.invoke.call_count == 2
    assert "Previous plan was rejected" in structured.invoke.call_args_list[1].args[0]


def test_named_result_schema_accepts_alias_for_downstream_chart(monkeypatch):
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: PROFILE)
    response = draft(
        {"id": "load", "operator_id": "load_dataset"},
        {"id": "group", "operator_id": "group_by_analysis", "result_name": "product_revenue_result", "parameters": {"group_columns": ["date"], "aggregations": [{"column": "price", "operation": "sum", "alias": "total_revenue"}]}},
        {"id": "chart", "operator_id": "create_bar_chart", "parameters": {"x_column": "date", "y_column": "total_revenue", "source_reference": "product_revenue_result"}},
    )
    result = WorkflowPlanner(make_llm(response)).plan("buat bar chart revenue", "sales.csv")
    assert result.status == "plan_generated"
    assert result.workflow.nodes[-1].parameters["source_reference"] == "product_revenue_result"


def test_aggregation_alias_is_normalized_to_canonical_operation(monkeypatch):
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: PROFILE)
    response = draft({"id": "load", "operator_id": "load_dataset"}, {"id": "group", "operator_id": "group_by_analysis", "parameters": {"group_columns": ["date"], "aggregations": [{"column": "price", "agg": "sum"}]}})
    result = WorkflowPlanner(make_llm(response)).plan("group", "sales.csv")
    assert result.status == "plan_generated"
    assert result.workflow.nodes[1].parameters["aggregations"][0]["operation"] == "sum"
    assert "agg" not in result.workflow.nodes[1].parameters["aggregations"][0]


def test_ambiguous_aggregation_alias_is_rejected(monkeypatch):
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: PROFILE)
    response = draft({"id": "load", "operator_id": "load_dataset"}, {"id": "group", "operator_id": "group_by_analysis", "parameters": {"group_columns": ["date"], "aggregations": [{"column": "price", "operation": "sum", "agg": "mean"}]}})
    result = WorkflowPlanner(make_llm(response)).plan("group", "sales.csv")
    assert result.status == "planning_failed"
    assert "ambiguous" in result.error.lower()


def test_missing_aggregation_operation_reports_precise_contract_path(monkeypatch):
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: PROFILE)
    response = draft({"id": "load", "operator_id": "load_dataset"}, {"id": "group", "operator_id": "group_by_analysis", "parameters": {"group_columns": ["date"], "aggregations": [{"column": "price"}]}})
    result = WorkflowPlanner(make_llm(response), max_attempts=1).plan("group", "sales.csv")
    assert result.status == "planning_failed"
    assert "node group" in result.error
    assert "aggregations[0].operation" in result.error
    assert "expected" in result.error


def test_ordered_nodes_build_deterministic_sequential_edges(monkeypatch):
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: PROFILE)
    response = PlannerDraft.model_validate({"workflow_name": "ordered", "nodes": [
        {"id": "load", "operator_id": "load_dataset"},
        {"id": "calc", "operator_id": "create_calculated_column", "parameters": {
            "new_column": "revenue", "operation": "multiply",
            "left": {"type": "column", "value": "quantity"},
            "right": {"type": "column", "value": "price"},
        }},
        {"id": "save", "operator_id": "save_processed_dataset", "parameters": {"filename": "sales_processed.csv"}},
    ], "edges": []})
    result = WorkflowPlanner(make_llm(response)).plan("buat workflow", "sales.csv")
    assert [(edge.source, edge.target) for edge in result.workflow.edges] == [("load", "calc"), ("calc", "save")]


def test_explicit_branching_is_not_silently_sequentialized(monkeypatch):
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: PROFILE)
    response = PlannerDraft.model_validate({"workflow_name": "branch", "nodes": [{"id": "load", "operator_id": "load_dataset"}, {"id": "a", "operator_id": "descriptive_statistics"}, {"id": "b", "operator_id": "frequency_analysis"}], "edges": [{"source": "load", "target": "a"}, {"source": "load", "target": "b"}]})
    result = WorkflowPlanner(make_llm(response), max_attempts=1).plan("parallel", "sales.csv")
    assert result.status == "planning_failed"
    assert "branch" in result.error.lower() or "parallel" in result.error.lower()
