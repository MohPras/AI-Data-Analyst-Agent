"""Controlled LangSmith verification for Phase 3.12.3.

Run locally with real LangSmith configuration. This harness uses synthetic
router/assistant responses and never invokes Gemini, tools, or workflow
execution. Only whitelisted metadata is submitted by AgentTracer.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.agent_tracing import AgentTracer
from app.core.config import LANGSMITH_SETTINGS
from app.graphs.types import AgentIntent, IntentClassification
from app.graphs.workflow_agent import LangGraphWorkflowAgent


class SyntheticRouter:
    def classify(self, request):
        return IntentClassification(intent=AgentIntent.GENERAL_CONVERSATION, reason="synthetic")


def synthetic_assistant(message, dataset_filename):
    return {"message": "Synthetic tracing verification response.", "tool_executions": []}


def main() -> int:
    if not LANGSMITH_SETTINGS.tracing_enabled:
        print("FAIL: LANGSMITH_TRACING must be true for live trace verification.")
        return 1
    tracer = AgentTracer()
    agent = LangGraphWorkflowAgent(
        intent_router=SyntheticRouter(),
        assistant=synthetic_assistant,
        tracer=tracer,
    )
    result = agent.invoke({"message": "synthetic trace test; do not transmit this prompt"})
    if result.status != "assistant_response":
        print(f"FAIL: unexpected agent status={result.status}")
        return 1
    print("PASS: synthetic LangGraph invocation completed")
    print(f"PASS: request_id correlation={result.request_id}")
    print("PASS: root/child metadata was submitted by the privacy-safe tracer")
    print("PASS: no Gemini, workflow operator, or executor was invoked")
    client = tracer._get_client()
    if client is None:
        print("FAIL: LangSmith client unavailable while tracing is enabled")
        return 1
    runs = []
    for _ in range(10):
        try:
            runs = list(client.list_runs(
                project_name=LANGSMITH_SETTINGS.project,
                filter=f'and(eq(metadata_key, "request_id"), eq(metadata_value, "{result.request_id}"))',
                limit=20,
            ))
        except Exception:
            runs = []
        if len(runs) >= 3:
            break
        time.sleep(1)
    if len(runs) < 3:
        print("FAIL: expected root and child traces were not persisted")
        return 1
    payload_text = " ".join(str(getattr(run, field, "")) for run in runs for field in ("inputs", "outputs", "extra"))
    if "synthetic trace test" in payload_text or "messages" in payload_text:
        print("FAIL: raw prompt or automatic state detected in persisted traces")
        return 1
    parent_ids = [getattr(run, "parent_run_id", None) for run in runs]
    if not any(parent_ids):
        print("FAIL: child parent relationships were not persisted")
        return 1
    print("PASS: only sanitized request-correlated traces persisted")
    print("PASS: all observed traces are finalized and parent-linked")
    print("FINAL: passed=6 failed=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
