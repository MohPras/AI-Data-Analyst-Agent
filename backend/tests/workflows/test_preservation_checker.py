from app.schemas.workflow import DatasetReference, WorkflowDefinition, WorkflowMetadata, WorkflowNode
from app.workflows.preservation import check_workflow_preservation
from app.workflows.regeneration import WorkflowChangeContract, WorkflowChangeOperation, WorkflowPreservationConstraints


def _wf(nodes, edges=None, *, workflow_id="wf_preserve", revision=3, dataset="sales.csv"):
    return WorkflowDefinition(schema_version="1.0", workflow_id=workflow_id, revision=revision, origin="manual",
        metadata=WorkflowMetadata(name="fixture"), dataset=DatasetReference(filename=dataset), nodes=nodes,
        edges=edges if edges is not None else [{"source": a.id, "target": b.id} for a, b in zip(nodes, nodes[1:])])


def _base():
    load = WorkflowNode(id="load", operator_id="load_dataset", parameters={"filename": "sales.csv"})
    bar = WorkflowNode(id="bar", operator_id="create_bar_chart", parameters={"x_column": "product", "y_column": "quantity"},
        chart_name="bar_artifact", chart_reference={"producer_node_id": "bar", "chart_id": "bar_artifact"})
    return _wf([load, bar], revision=2)


def _contract(*, additions=(), preserve=("load", "bar"), modify=(), remove=(), kind=None, targets=()):
    kind = kind or ("add" if additions else "regenerate")
    operation = WorkflowChangeOperation(kind=kind, target_existing_node_ids=list(targets), requested_operator_additions=list(additions))
    return WorkflowChangeContract(operations=[operation], preservation=WorkflowPreservationConstraints(
        preserve_node_ids=list(preserve), preserve_chart_ids=["bar_artifact"] if "bar" in preserve else [],
        modifiable_node_ids=list(modify), removable_node_ids=list(remove)))


def test_valid_add_second_same_operator_preserves_chart_identity_and_parameters():
    base = _base()
    group = WorkflowNode(id="group", operator_id="group_by_analysis", parameters={"group_columns": ["product"], "aggregations": [{"column": "quantity", "operation": "sum"}]},
        result_name="summary", result_reference={"name": "summary", "producer_node_id": "group"})
    bar2 = WorkflowNode(id="bar2", operator_id="create_bar_chart", parameters={"x_column": "product", "y_column": "quantity_sum", "source_reference": "summary"},
        chart_name="bar2_artifact", chart_reference={"producer_node_id": "bar2", "chart_id": "bar2_artifact"})
    candidate = _wf([*base.nodes, group, bar2])
    contract = _contract(additions=[{"operator_id": "group_by_analysis", "count": 1}, {"operator_id": "create_bar_chart", "count": 1}])
    result = check_workflow_preservation(base, contract, candidate)
    assert result.is_valid


def test_existing_chart_cannot_be_counted_as_requested_addition_or_modified():
    base = _base()
    changed = base.nodes[1].model_copy(update={"parameters": {"x_column": "product", "y_column": "price"}})
    candidate = _wf([base.nodes[0], changed])
    result = check_workflow_preservation(base, _contract(additions=[{"operator_id": "create_bar_chart", "count": 1}]), candidate)
    assert {issue.code for issue in result.errors} >= {"REGEN.MISSING_REQUESTED_ADDITION", "REGEN.UNEXPECTED_NODE_MODIFICATION"}


def test_missing_addition_and_unexpected_operator_are_reported():
    base = _base()
    absent = check_workflow_preservation(base, _contract(additions=[{"operator_id": "create_donut_chart", "count": 1}]), base.model_copy(update={"revision": 3}))
    assert "REGEN.MISSING_REQUESTED_ADDITION" in {i.code for i in absent.errors}
    extra_node = WorkflowNode(id="extra", operator_id="create_line_chart", parameters={"x_column": "date", "y_column": "price"}, chart_name="extra_chart", chart_reference={"producer_node_id": "extra", "chart_id": "extra_chart"})
    extra = check_workflow_preservation(base, _contract(kind="modify", targets=["bar"], modify=("bar",), preserve=("load",)), _wf([*base.nodes, extra_node]))
    assert "REGEN.UNEXPECTED_ADDITION" in {i.code for i in extra.errors}


def test_remove_and_replace_only_allow_declared_targets():
    base = _base()
    removed = _wf([base.nodes[0]], edges=[] , revision=3)
    contract = _contract(kind="remove", targets=["bar"], preserve=("load",), remove=("bar",))
    assert check_workflow_preservation(base, contract, removed).is_valid
    unauthorized = check_workflow_preservation(base, _contract(), removed)
    assert "REGEN.PROTECTED_NODE_REMOVED" in {i.code for i in unauthorized.errors}


def test_modify_target_and_preserve_unrelated_nodes():
    base = _base()
    edited = base.nodes[1].model_copy(update={"parameters": {"x_column": "product", "y_column": "price"}})
    candidate = _wf([base.nodes[0], edited], revision=3)
    contract = WorkflowChangeContract(operations=[WorkflowChangeOperation(kind="modify", target_existing_node_ids=["bar"])],
        preservation=WorkflowPreservationConstraints(preserve_node_ids=["load"], modifiable_node_ids=["bar"]))
    assert check_workflow_preservation(base, contract, candidate).is_valid


def test_identity_revision_dataset_and_named_result_preservation_codes():
    base = _base()
    candidate = _wf([base.nodes[0], base.nodes[1]], workflow_id="other", revision=9, dataset="other.csv")
    result = check_workflow_preservation(base, _contract(), candidate)
    assert {i.code for i in result.errors} >= {"REGEN.WORKFLOW_ID_MISMATCH", "REGEN.REVISION_MISMATCH", "REGEN.DATASET_IDENTITY_MISMATCH"}
    group = WorkflowNode(id="group", operator_id="group_by_analysis", parameters={}, result_name="named", result_reference={"name": "named", "producer_node_id": "group"})
    base_named = _wf([base.nodes[0], group])
    renamed = group.model_copy(update={"result_name": "other", "result_reference": {"name": "other", "producer_node_id": "group"}})
    named_contract = WorkflowChangeContract(operations=[WorkflowChangeOperation(kind="add", requested_operator_additions=[{"operator_id": "create_bar_chart", "count": 1}])],
        preservation=WorkflowPreservationConstraints(preserve_named_result_names=["named"]))
    result = check_workflow_preservation(base_named, named_contract, _wf([base.nodes[0], renamed, base.nodes[1]], revision=3))
    assert "REGEN.NAMED_RESULT_CHANGED" in {i.code for i in result.errors}


def test_protected_node_order_change_is_detected_and_input_is_immutable():
    base = _base()
    before = base.model_dump_json()
    # The load and bar IDs are preserved but reversed in candidate topology.
    reversed_candidate = _wf([base.nodes[1], base.nodes[0]], edges=[{"source": "bar", "target": "load"}], revision=3)
    result = check_workflow_preservation(base, _contract(), reversed_candidate)
    assert "REGEN.PROTECTED_NODE_ORDER_CHANGED" in {i.code for i in result.errors}
    assert base.model_dump_json() == before


def test_new_chart_identity_collision_is_rejected():
    base = _base()
    new = WorkflowNode(id="new", operator_id="create_bar_chart", parameters={}, chart_name="bar_artifact", chart_reference={"producer_node_id": "new", "chart_id": "bar_artifact"})
    result = check_workflow_preservation(base, _contract(additions=[{"operator_id": "create_bar_chart", "count": 1}]), _wf([*base.nodes, new]))
    assert "REGEN.CHART_IDENTITY_CHANGED" in {i.code for i in result.errors}
