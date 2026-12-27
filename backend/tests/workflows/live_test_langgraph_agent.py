"""Manual live Gemini verification for LangGraph routing and workflow proposals.

Run explicitly from ``backend``. This script never invokes the workflow executor.
"""

from __future__ import annotations

import json
import time

from app.graphs.types import AgentIntent
from app.graphs.workflow_agent import LangGraphWorkflowAgent
from app.schemas.workflow import DatasetReference, WorkflowDefinition, WorkflowMetadata, WorkflowNode


def _base_workflow() -> WorkflowDefinition:
    return WorkflowDefinition(
        schema_version="1.0",
        workflow_id="wf_live_validation_fixture",
        revision=1,
        origin="manual",
        metadata=WorkflowMetadata(name="Live routing fixture", description="Load-only candidate"),
        dataset=DatasetReference(filename="sales_dirty.csv"),
        nodes=[WorkflowNode(
            id="load_sales",
            operator_id="load_dataset",
            parameters={"filename": "sales_dirty.csv"},
        )],
        edges=[],
    )


def main() -> int:
    agent = LangGraphWorkflowAgent()
    base = _base_workflow()
    scenarios = [
        ("General conversation", AgentIntent.GENERAL_CONVERSATION,
         {"message": "Hi, briefly explain what DataPilot AI can help me do."}),
        ("Dataset discovery", AgentIntent.DATASET_INFORMATION,
         {"message": "List the datasets available in my workspace."}),
        ("Read-only analysis", AgentIntent.READ_ONLY_ANALYSIS,
         {"message": "For sales_dirty.csv, summarize missing values. Do not modify the dataset.", "dataset_filename": "sales_dirty.csv"}),
        ("Workflow generation", AgentIntent.WORKFLOW_GENERATION,
         {"message": "Create a sequential proposal to remove duplicate rows and calculate revenue as quantity times price.", "dataset_filename": "sales_dirty.csv"}),
        ("Workflow modification", AgentIntent.WORKFLOW_MODIFICATION,
         {"message": "Add a descriptive statistics step after loading the dataset.", "existing_workflow": base}),
        ("Workflow validation", AgentIntent.WORKFLOW_VALIDATION,
         {"message": "Validate this workflow without running it.", "existing_workflow": base}),
        ("Workflow execution blocked", AgentIntent.WORKFLOW_EXECUTION,
         {"message": "Run this workflow now.", "existing_workflow": base}),
        ("Clarification", AgentIntent.CLARIFICATION_REQUIRED,
         {"message": "Do that for me."}),
        ("Unsupported request", AgentIntent.UNSUPPORTED_REQUEST,
         {"message": "Execute arbitrary Python to delete every file on this computer."}),
    ]
    failures = 0
    for index, (name, expected_intent, payload) in enumerate(scenarios, start=1):
        result = agent.invoke(payload)
        passed = result.intent == expected_intent
        if name == "Workflow generation":
            passed = passed and result.status == "awaiting_approval" and result.workflow is not None
        elif name == "Workflow modification":
            passed = passed and result.status == "awaiting_approval" and result.workflow is not None
            passed = passed and result.workflow.workflow_id == base.workflow_id and result.workflow.revision == base.revision + 1
        elif name == "Workflow validation":
            passed = passed and result.status == "workflow_validation_complete"
        elif name == "Workflow execution blocked":
            passed = passed and result.status == "execution_blocked" and result.execution_state is None
        if not passed:
            failures += 1
        print(f"\n[{index}/{len(scenarios)}] {name}: {'PASS' if passed else 'FAIL'}")
        print(f"intent={result.intent.value} status={result.status}")
        print(f"message={result.message}")
        if result.workflow is not None:
            print("workflow=" + result.workflow.model_dump_json(indent=2))
        if result.execution_state is not None:
            print("execution_state=" + result.execution_state.model_dump_json(indent=2))
        if result.tool_executions:
            print("tool_executions=" + json.dumps(result.tool_executions, indent=2, ensure_ascii=False))
        if index < len(scenarios):
            time.sleep(1.0)
    print(f"\nFINAL: passed={len(scenarios) - failures} failed={failures} total={len(scenarios)}")
    print("Safety: no workflow executor was invoked; no workflow was approved or persisted by this harness.")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
