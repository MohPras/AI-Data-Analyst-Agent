from unittest.mock import Mock
import pandas as pd
import pytest

import json
from langchain_core.exceptions import OutputParserException
from pydantic import ValidationError
from app.workflows.planner import PlannerDraft, WorkflowPlanner, ProviderPlannerResponse, ProviderRegenerationResponse, ProviderChangePlan, PlannerDraftValidationError
from app.workflows.regeneration import WorkflowChangeContract, WorkflowChangeOperation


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
    response = {"clarification": "Chart mana yang ingin diubah?"}
    result = WorkflowPlanner(make_llm(response)).plan("analyze it", "sales.csv")
    assert result.status == "clarification_required"
    assert result.workflow is None
    assert result.change_contract is None


def test_malformed_clarification_is_recovered_by_actual_planner_retry(monkeypatch):
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: PROFILE)
    structured = Mock()
    structured.invoke.side_effect = [
        {"clarification": "Which chart?", "workflow_name": "invalid mixed response", "nodes": []},
        {"clarification": "Which chart do you want to change?"},
    ]
    llm = Mock()
    llm.with_structured_output.return_value = structured

    result = WorkflowPlanner(llm, max_attempts=2).plan("Change the chart", "sales.csv", require_change_contract=True)

    assert result.status == "clarification_required"
    assert result.workflow is None
    assert result.change_contract is None
    assert result.patches == []
    assert structured.invoke.call_count == 2


def test_persistent_malformed_clarification_fails_without_candidate(monkeypatch):
    structured = Mock()
    structured.invoke.side_effect = [
        {"clarification": "Which chart?", "workflow_name": "invalid", "nodes": []},
        {"clarification": "Which chart?", "workflow_name": "still invalid", "nodes": []},
    ]
    llm = Mock()
    llm.with_structured_output.return_value = structured

    result = WorkflowPlanner(llm, max_attempts=2).plan("Change the chart", "sales.csv", require_change_contract=True)

    assert result.status == "planning_failed"
    assert result.workflow is None
    assert result.change_contract is None
    assert result.patches == []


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


def test_planner_preserves_provider_chart_identity_and_reference():
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: PROFILE)
    try:
        response = draft(
            {"id": "load", "operator_id": "load_dataset"},
            {"id": "bar", "operator_id": "create_bar_chart",
             "parameters": {"x_column": "date", "y_column": "quantity"},
             "chart_name": "existing_bar_chart",
             "chart_reference": {"producer_node_id": "bar", "chart_id": "existing_bar_chart"}},
        )
        result = WorkflowPlanner(make_llm(response)).plan("keep chart", "sales.csv")
        assert result.status == "plan_generated"
        assert result.workflow.nodes[1].chart_name == "existing_bar_chart"
        assert result.workflow.nodes[1].chart_reference.chart_id == "existing_bar_chart"
        assert result.workflow.nodes[1].chart_reference.producer_node_id == "bar"
    finally:
        monkeypatch.undo()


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


def test_provider_schema_excludes_redundant_producer_references():
    schema = ProviderPlannerResponse.model_json_schema()
    node_properties = schema["$defs"]["ProviderNode"]["properties"]
    assert "result_reference" not in node_properties
    assert "chart_reference" not in node_properties


def test_provider_nested_producer_references_are_rejected():
    with pytest.raises(ValidationError, match="Extra inputs"):
        ProviderPlannerResponse.model_validate({
            "nodes": [{"id": "n", "operator_id": "create_bar_chart",
                       "result_name": "result", "result_reference": {"name": "a", "producer_node_id": "p"}}]
        })


def test_regeneration_provider_envelope_does_not_report_patches_as_plannerdraft_extra():
    payload = {
        "change_contract": {"operations": [{"kind": "add", "requested_operator_additions": [{"operator_id": "create_bar_chart", "count": 1}]}]},
        "patches": [{"kind": "add", "nodes": [{"id": "chart", "operator_id": "create_bar_chart", "parameters": {}}]}],
    }
    diagnostic = WorkflowPlanner._safe_diagnostic(
        OutputParserException("provider parse", llm_output=json.dumps(payload))
    )
    assert "patches (extra_forbidden)" not in diagnostic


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


def test_provider_contract_is_normalized_strictly_after_lightweight_provider_parse():
    operation = {"kind": "add", "requested_operator_additions": [
        "group_by_analysis", "create_bar_chart",
    ]}
    payload = {
        "workflow_name": "Grouped chart",
        "nodes": [{"id": "load", "operator_id": "load_dataset"}],
        "change_contract": {"operations": [operation]},
    }
    with pytest.raises(ValidationError, match="requested_operator_additions"):
        ProviderChangePlan.model_validate({"operations": [operation]})
    additions = [{"operator_id": op, "count": 1} for op in operation["requested_operator_additions"]]
    operation["requested_operator_additions"] = additions
    normalized = WorkflowPlanner._normalize_change_contract(payload["change_contract"])
    assert normalized["operations"][0]["requested_operator_additions"] == additions
    additions[0]["count"] = 0
    with pytest.raises((ValidationError, ValueError)):
        WorkflowPlanner._normalize_provider_response(
            ProviderRegenerationResponse.model_validate(payload), regeneration=True
        )


def test_invalid_operation_diagnostic_contains_rule_and_received_fields():
    raw = _chart_payload()
    raw["change_contract"]["operations"] = [{
        "kind": "add",
        "target_existing_node_ids": ["existing_bar"],
        "requested_operator_additions": [{"operator_id": "create_bar_chart", "count": 1}],
    }]
    with pytest.raises(ValueError) as caught:
        WorkflowPlanner._normalize_change_contract(raw["change_contract"])
    message = str(caught.value)
    assert "change_contract.operations.0" in message
    assert "Add operations require operator additions and cannot target existing nodes" in message
    assert '"kind":"add"' in message
    assert '"target_existing_node_ids"' in message
    assert "expected operation shape" in message


def test_invalid_operation_parser_diagnostic_exposes_safe_contract_reason(monkeypatch):
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: PROFILE)
    raw = _chart_payload()
    raw["change_contract"]["operations"] = [{
        "kind": "add",
        "target_existing_node_ids": ["existing_bar"],
        "requested_operator_additions": [{"operator_id": "create_bar_chart", "count": 1}],
    }]
    parser_error = OutputParserException("provider response failed", llm_output=json.dumps(raw))
    diagnostic = WorkflowPlanner._safe_diagnostic(parser_error)
    assert "Add operations require operator additions" in diagnostic
    assert '"kind":"add"' in diagnostic
    assert '"target_existing_node_ids"' in diagnostic


def test_invalid_contract_operation_gets_planner_retry_with_specific_feedback(monkeypatch):
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: PROFILE)
    invalid = _chart_payload()
    invalid["change_contract"]["operations"] = [{
        "kind": "add",
        "target_existing_node_ids": ["existing_bar"],
        "requested_operator_additions": [{"operator_id": "create_bar_chart", "count": 1}],
    }]
    valid = _chart_payload()
    structured = Mock()
    structured.invoke.side_effect = [invalid, valid]
    llm = Mock()
    llm.with_structured_output.return_value = structured
    result = WorkflowPlanner(llm, max_attempts=2).plan("add chart", "sales.csv", require_change_contract=True)
    assert result.status == "plan_generated"
    assert structured.invoke.call_count == 2
    prompt = structured.invoke.call_args_list[1].args[0]
    assert "Add operations require operator additions and cannot target existing nodes" in prompt
    assert "target_existing_node_ids" in prompt
    assert "Preserve" in prompt


def test_planner_draft_validation_error_is_recoverable_classification():
    assert issubclass(PlannerDraftValidationError, ValueError)


def test_branching_candidate_gets_recoverable_correction_feedback(monkeypatch):
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: PROFILE)
    invalid = _chart_payload()
    invalid["nodes"] = [
        {"id": "load", "operator_id": "load_dataset"},
        {"id": "group", "operator_id": "group_by_analysis"},
        {"id": "existing_bar", "operator_id": "create_bar_chart"},
        {"id": "new_bar", "operator_id": "create_bar_chart"},
    ]
    invalid["edges"] = [
        {"source": "load", "target": "group"},
        {"source": "group", "target": "new_bar"},
        {"source": "load", "target": "existing_bar"},
    ]
    valid = _chart_payload()
    structured = Mock()
    structured.invoke.side_effect = [invalid, valid]
    llm = Mock()
    llm.with_structured_output.return_value = structured
    result = WorkflowPlanner(llm, max_attempts=2).plan("add chart", "sales.csv", require_change_contract=True)
    assert result.status == "plan_generated"
    assert structured.invoke.call_count == 2
    assert "Branching and parallel workflow edges are not supported" in structured.invoke.call_args_list[1].args[0]


def test_incremental_provider_schema_has_no_edges_and_initial_schema_keeps_edges():
    initial = ProviderPlannerResponse.model_json_schema()
    incremental = ProviderRegenerationResponse.model_json_schema()
    assert "edges" in initial["properties"]
    assert "edges" not in incremental["properties"]


def test_provider_schema_is_lightweight_and_selected_by_planning_mode():
    llm = Mock()
    planner = WorkflowPlanner(llm)
    for mode, model in [(False, ProviderPlannerResponse), (True, ProviderPlannerResponse)]:
        planner._model(regeneration=mode)
        llm.with_structured_output.assert_called_with(model)
        schema = model.model_json_schema()
        assert "change_plan" not in schema["properties"]
        raw = json.dumps(schema, separators=(",", ":"))
        assert len(raw.encode()) < len(json.dumps(PlannerDraft.model_json_schema(), separators=(",", ":")).encode())
        assert "WorkflowChangeOperation" not in raw and "WorkflowPreservationConstraints" not in raw
        assert schema["$defs"]["ProviderNode"]["properties"]["parameters"]["type"] == "object"


def _chart_payload():
    return {
        "workflow_name": "Add grouped chart",
        "nodes": [{"id": "load", "operator_id": "load_dataset"}],
        "edges": [],
        "change_contract": {
            "operations": [{"kind": "add", "target_existing_node_ids": [],
                            "requested_operator_additions": [{"operator_id": "create_bar_chart", "count": 1}]}],
            "preservation": {"preserve_node_ids": ["load"]},
        },
    }


def test_light_provider_response_normalizes_to_strict_additive_contract():
    normalized = WorkflowPlanner._normalize_provider_response(_chart_payload(), regeneration=True)
    assert normalized.change_contract.operations[0].kind.value == "add"
    assert normalized.change_contract.operations[0].requested_operator_additions[0].count == 1
    assert normalized.change_contract.preservation.preserve_node_ids == ["load"]


def test_invalid_internal_contract_is_rejected_during_normalization():
    raw = _chart_payload()
    raw["change_contract"]["operations"] = []
    with pytest.raises((ValidationError, ValueError)):
        WorkflowPlanner._normalize_provider_response(raw, regeneration=True)


def test_malformed_candidate_is_rejected_and_nested_edges_become_typed():
    raw = {
        "workflow_name": "Sequential",
        "nodes": [{"id": "load", "operator_id": "load_dataset"}, {"id": "stats", "operator_id": "descriptive_statistics"}],
        "edges": [{"source": "load", "target": "stats"}],
    }
    normalized = WorkflowPlanner._normalize_provider_response(raw, regeneration=False)
    assert normalized.edges[0].source == "load"
    assert type(normalized.edges[0]).__name__ == "WorkflowEdge"
    with pytest.raises(ValidationError):
        WorkflowPlanner._normalize_provider_response({**raw, "edges": [{"source": "load"}]}, regeneration=False)


def test_regeneration_clarification_normalizes_without_candidate_or_contract():
    raw = {"clarification": "Which chart should change?", "nodes": [], "edges": [], "change_contract": None}
    normalized = WorkflowPlanner._normalize_provider_response(raw, regeneration=True)
    assert normalized.clarification == "Which chart should change?"
    assert normalized.nodes == []
    assert normalized.change_contract is None


def test_regeneration_clarification_rejects_mixed_candidate_instead_of_dropping_it():
    raw = {"clarification": "Which chart?", "workflow_name": "Unexpected candidate",
           "nodes": [{"id": "load", "operator_id": "load_dataset"}]}
    with pytest.raises(ValueError, match="cannot include a workflow candidate"):
        WorkflowPlanner._normalize_provider_response(raw, regeneration=True)


def test_regeneration_prompt_names_exact_internal_contract_keys():
    prompt = WorkflowPlanner()._prompt("Add a chart", {"filename": "sales.csv"}, regeneration=True)
    assert "complete new workflow revision" in prompt
    assert "do not return a separate change_contract" in prompt
    assert "Preserve" in prompt


def _legacy_payload():
    return {**_chart_payload(), "change_contract": {
        "operation": "add", "target_base_node_ids": ["existing_bar"],
        "added_nodes": [{"operator_id": "create_bar_chart", "count": 1}],
        "preservation_constraints": {"preserve_node_ids": ["existing_bar"]},
    }}


def test_legacy_shaped_provider_contract_is_rejected_not_silently_normalized():
    with pytest.raises((ValidationError, ValueError)):
        WorkflowPlanner._normalize_provider_response(_legacy_payload(), regeneration=True)


def test_invalid_contract_shape_gets_canonical_correction_feedback(monkeypatch):
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: PROFILE)
    parser_error = OutputParserException("provider structured response failed", llm_output=json.dumps(_legacy_payload()))
    llm = Mock()
    structured = llm.with_structured_output.return_value
    structured.invoke.side_effect = [parser_error, _chart_payload()]
    result = WorkflowPlanner(llm, max_attempts=2).plan("add chart", "sales.csv", require_change_contract=True)
    assert result.status == "plan_generated"
    retry_prompt = structured.invoke.call_args_list[1].args[0]
    assert "complete new workflow revision" in retry_prompt
    assert "complete new workflow" in retry_prompt


def test_structured_parser_failure_reports_safe_field_path_and_retries(monkeypatch):
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: PROFILE)
    malformed = {"workflow_name": "Sales plan", "nodes": [{"id": "load", "operator_id": "load_dataset",
                 "parameters": {}, "result_name": None, "unexpected_private_value": "do-not-echo-this"}], "edges": []}
    parser_error = OutputParserException("parse failed", llm_output=json.dumps(malformed))
    llm = Mock()
    structured = llm.with_structured_output.return_value
    structured.invoke.side_effect = [parser_error, draft({"id": "load", "operator_id": "load_dataset"})]
    result = WorkflowPlanner(llm, max_attempts=2).plan("load dataset", "sales.csv")
    assert result.status == "plan_generated"
    assert structured.invoke.call_count == 2
    retry_prompt = structured.invoke.call_args_list[1].args[0]
    assert "nodes.0.unexpected_private_value (extra_forbidden)" in retry_prompt
    assert "do-not-echo-this" not in retry_prompt


def test_structured_parser_failure_returns_safe_field_diagnostic(monkeypatch):
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: PROFILE)
    malformed = {"workflow_name": "Sales plan", "nodes": [{"id": "load", "operator_id": "load_dataset", "unsafe": "private"}]}
    llm = Mock()
    llm.with_structured_output.return_value.invoke.side_effect = OutputParserException("parse failed", llm_output=json.dumps(malformed))
    result = WorkflowPlanner(llm, max_attempts=1).plan("load dataset", "sales.csv")
    assert result.status == "planning_failed"
    assert result.error_code == "PLANNER_DRAFT_INVALID"
    assert "nodes.0.unsafe (extra_forbidden)" in result.error
    assert "private" not in result.error


def test_regeneration_correction_pins_original_contract(monkeypatch):
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: PROFILE)
    contract = WorkflowChangeContract(operations=[WorkflowChangeOperation(kind="regenerate")])
    weaker = WorkflowChangeContract(operations=[WorkflowChangeOperation(
        kind="add", requested_operator_additions=[{"operator_id": "descriptive_statistics", "count": 1}],
    )])
    response = PlannerDraft.model_validate({
        "workflow_name": "must be rejected",
        "nodes": [{"id": "load", "operator_id": "load_dataset"}],
        "change_contract": weaker.model_dump(mode="json"),
    })
    llm = make_llm(response)
    result = WorkflowPlanner(llm, max_attempts=2).plan(
        "regenerate", "sales.csv", require_change_contract=True,
        max_attempts_override=1, correction_feedback='{"violations":[{"code":"REGEN.TEST"}]}',
        pinned_change_contract=contract,
    )
    assert result.status == "planning_failed"
    assert result.error_code == "REGENERATION_CHANGE_CONTRACT_MUTATED"
    prompt = llm.with_structured_output.return_value.invoke.call_args.args[0]
    assert contract.model_dump_json() in prompt
    assert "REGEN.TEST" in prompt


def test_full_regeneration_without_provider_contract_reuses_pinned_contract(monkeypatch):
    monkeypatch.setattr("app.workflows.planner.dataset_profiling_service.get_dataset_profile", lambda _: PROFILE)
    contract = WorkflowChangeContract(operations=[WorkflowChangeOperation(kind="regenerate")])
    response = PlannerDraft.model_validate({
        "workflow_name": "full revision",
        "nodes": [{"id": "load", "operator_id": "load_dataset", "parameters": {"filename": "sales.csv"}}],
        "edges": [],
    })
    result = WorkflowPlanner(make_llm(response), max_attempts=1).plan(
        "regenerate", "sales.csv", require_change_contract=True,
        pinned_change_contract=contract,
    )
    assert result.status == "plan_generated"
    assert result.change_contract is None
    assert result.workflow is not None
