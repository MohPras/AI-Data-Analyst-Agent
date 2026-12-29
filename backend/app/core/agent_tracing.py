"""Optional, privacy-safe tracing adapter for one LangGraph invocation."""

from __future__ import annotations

from dataclasses import dataclass
from contextvars import ContextVar
from contextlib import nullcontext
from time import perf_counter
from typing import Any, Callable
from uuid import uuid4

from app.core.config import LANGSMITH_SETTINGS, LangSmithSettings
from app.core.langsmith_client import get_langsmith_client


def automatic_tracing_disabled():
    """Return the LangSmith SDK context that suppresses auto LangChain runs."""
    try:
        try:
            from langsmith import tracing_context
        except ImportError:
            from langsmith.run_helpers import tracing_context
        return tracing_context(enabled=False)
    except Exception:
        return nullcontext()


_SAFE_KEYS = {"request_id", "node", "intent", "status", "outcome", "error_category", "duration_ms"}


def _metadata(values: dict[str, Any]) -> dict[str, str | int | bool]:
    """Keep only bounded, scalar observability metadata."""
    result: dict[str, str | int | bool] = {}
    for key, value in values.items():
        if key not in _SAFE_KEYS or isinstance(value, (dict, list, tuple, bytes)):
            continue
        if value is not None:
            result[key] = value if isinstance(value, (str, int, bool)) else str(value)
    return result


@dataclass
class TraceHandle:
    client: Any | None
    run_id: str | None
    started: float
    metadata: dict[str, Any]


class AgentTracer:
    """Fail-open LangSmith run adapter; it never receives prompts or state."""

    def __init__(self, settings: LangSmithSettings = LANGSMITH_SETTINGS, client: Any | None = None):
        self.settings = settings
        self._client = client
        self._initialized = client is not None
        self._root: ContextVar[TraceHandle | None] = ContextVar("datapilot_trace_root", default=None)

    def _get_client(self) -> Any | None:
        if not self.settings.tracing_enabled:
            return None
        if not self._initialized:
            self._client = get_langsmith_client(self.settings)
            self._initialized = True
        return self._client

    def start(self, name: str, metadata: dict[str, Any], *, parent: TraceHandle | None = None) -> TraceHandle:
        parent = parent or self._root.get()
        client = self._get_client()
        safe = _metadata(metadata)
        run_id = str(uuid4()) if client is not None else None
        if client is not None:
            try:
                kwargs: dict[str, Any] = {
                    "name": name,
                    "run_type": "chain",
                    "inputs": {},
                    "extra": {"metadata": safe},
                    "id": run_id,
                }
                if parent and parent.run_id:
                    kwargs["parent_run_id"] = parent.run_id
                client.create_run(**kwargs)
            except Exception:
                run_id = None
        handle = TraceHandle(client, run_id, perf_counter(), safe)
        if parent is None and run_id is not None:
            self._root.set(handle)
        return handle

    def finish(self, handle: TraceHandle, *, status: str, outcome: str | None = None, error_category: str | None = None) -> None:
        if handle.client is None or handle.run_id is None:
            return
        try:
            metadata = _metadata({
                **handle.metadata,
                "status": status,
                "outcome": outcome,
                "error_category": error_category,
                "duration_ms": int((perf_counter() - handle.started) * 1000),
            })
            handle.client.update_run(handle.run_id, outputs={}, extra={"metadata": metadata})
        except Exception:
            return
        if self._root.get() is handle:
            self._root.set(None)


def trace_metadata(request_id: str, **values: Any) -> dict[str, Any]:
    return {"request_id": request_id, **values}
