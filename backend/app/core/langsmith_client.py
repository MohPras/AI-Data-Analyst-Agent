"""Optional, fail-open LangSmith client boundary.

This module never initializes a client during import. Network access occurs only
when ``check_langsmith_connection`` is called explicitly by a caller.
"""

from __future__ import annotations

from contextlib import redirect_stderr
from dataclasses import dataclass
from io import StringIO
import logging
from typing import Any

from app.core.config import LANGSMITH_SETTINGS, LangSmithSettings


@dataclass(frozen=True)
class LangSmithConnectionResult:
    connected: bool
    enabled: bool
    message: str
    category: str = "none"
    status_code: int | None = None


class _QuietSDK:
    def __enter__(self):
        self.previous = logging.root.manager.disable
        logging.disable(logging.CRITICAL)
        self.stderr = redirect_stderr(StringIO())
        self.stderr.__enter__()
        return self

    def __exit__(self, exc_type, exc, tb):
        self.stderr.__exit__(exc_type, exc, tb)
        logging.disable(self.previous)


def _status_code(exc: Exception) -> int | None:
    for source in (exc, getattr(exc, "response", None), getattr(exc, "__cause__", None), getattr(exc, "__context__", None)):
        value = getattr(source, "status_code", None)
        if isinstance(value, int):
            return value
    return None


def _diagnostic_category(exc: Exception, status_code: int | None) -> str:
    chain: list[Exception] = []
    current: Exception | None = exc
    while current is not None and len(chain) < 4:
        chain.append(current)
        current = getattr(current, "__cause__", None) or getattr(current, "__context__", None)
    names = " ".join(type(item).__name__.lower() for item in chain)
    messages = " ".join(str(item).lower() for item in chain)
    name = type(exc).__name__.lower()
    if status_code in {401, 403} or "auth" in name:
        return "authentication_or_authorization"
    if status_code == 401 or "unauthorized" in messages or "invalid api key" in messages:
        return "authentication_or_authorization"
    if status_code == 404 or "url" in names or "endpoint" in names:
        return "endpoint"
    if status_code is not None and status_code >= 500:
        return "service_unavailable"
    if "timeout" in names or "timeout" in messages:
        return "timeout"
    if any(token in names or token in messages for token in ("connection", "network", "connecterror", "dns")):
        return "network"
    if "langsmitherror" in names or "http" in names:
        return "sdk_or_client_http"
    return "sdk_or_client"


def get_langsmith_client(settings: LangSmithSettings = LANGSMITH_SETTINGS) -> Any | None:
    """Return a client only for explicitly enabled, credentialed tracing."""
    if not settings.tracing_enabled or not settings.api_key:
        return None
    try:
        from langsmith import Client

        # SDK initialization can print provider diagnostics containing masked
        # credential material. Keep that output inside this boundary.
        with _QuietSDK():
            return Client(api_key=settings.api_key, api_url=settings.endpoint)
    except Exception:
        # Tracing must never prevent normal agent operation and the exception
        # is intentionally not returned because it may contain secret material.
        return None


def check_langsmith_connection(
    settings: LangSmithSettings = LANGSMITH_SETTINGS,
    *,
    client: Any | None = None,
) -> LangSmithConnectionResult:
    """Explicitly check connectivity without invoking Gemini or workflows."""
    if not settings.tracing_enabled:
        return LangSmithConnectionResult(False, False, "LangSmith tracing is disabled.")
    if not settings.api_key:
        return LangSmithConnectionResult(False, True, "LangSmith API key is not configured.")
    active_client = client or get_langsmith_client(settings)
    if active_client is None:
        return LangSmithConnectionResult(False, True, "LangSmith client initialization failed.", "sdk_or_client")
    try:
        with _QuietSDK():
            list(active_client.list_projects(limit=1))
        return LangSmithConnectionResult(True, True, "LangSmith connection succeeded.", "none")
    except Exception as exc:
        code = _status_code(exc)
        category = _diagnostic_category(exc, code)
        suffix = f" HTTP status {code}." if code is not None else "."
        return LangSmithConnectionResult(
            False, True, f"LangSmith connection failed ({category}){suffix}", category, code
        )
