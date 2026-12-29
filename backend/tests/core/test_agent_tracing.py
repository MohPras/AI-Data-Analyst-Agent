from app.core.agent_tracing import AgentTracer, automatic_tracing_disabled
from app.core.config import LangSmithSettings


class FakeClient:
    def __init__(self):
        self.created = []
        self.updated = []

    def create_run(self, **kwargs):
        self.created.append(kwargs)

    def update_run(self, run_id, **kwargs):
        self.updated.append((run_id, kwargs))


def test_disabled_tracing_does_not_initialize_or_submit():
    client = FakeClient()
    tracer = AgentTracer(LangSmithSettings(tracing_enabled=False), client=client)
    handle = tracer.start("agent", {"request_id": "r", "prompt": "secret"})
    tracer.finish(handle, status="ok")
    assert client.created == []
    assert client.updated == []


def test_enabled_tracing_sends_only_safe_metadata_and_child_parent():
    client = FakeClient()
    tracer = AgentTracer(LangSmithSettings(tracing_enabled=True, api_key="x"), client=client)
    root = tracer.start("agent", {"request_id": "r", "prompt": "do not send", "status": "started"})
    child = tracer.start("classify", {"request_id": "r", "node": "classify", "workflow": {"secret": 1}}, parent=root)
    tracer.finish(child, status="ok", outcome="success")
    tracer.finish(root, status="ok", outcome="success")
    assert len(client.created) == 2
    assert client.created[0]["inputs"] == {}
    assert "prompt" not in client.created[0]["extra"]["metadata"]
    assert "workflow" not in client.created[1]["extra"]["metadata"]
    assert client.created[1]["parent_run_id"] == root.run_id
    assert client.updated[0][1]["extra"]["metadata"]["duration_ms"] >= 0


def test_tracing_transport_failure_is_fail_open():
    class Broken:
        def create_run(self, **kwargs):
            raise RuntimeError("network")
        def update_run(self, *args, **kwargs):
            raise RuntimeError("network")
    tracer = AgentTracer(LangSmithSettings(tracing_enabled=True, api_key="x"), client=Broken())
    handle = tracer.start("agent", {"request_id": "r"})
    tracer.finish(handle, status="ok")


def test_automatic_tracing_suppression_uses_sdk_context(monkeypatch):
    calls = []

    class FakeContext:
        def __enter__(self):
            calls.append("enter")
        def __exit__(self, *args):
            calls.append("exit")

    import langsmith
    monkeypatch.setattr(langsmith, "tracing_context", lambda **kwargs: (calls.append(kwargs) or FakeContext()))
    with automatic_tracing_disabled():
        pass
    assert calls == [{"enabled": False}, "enter", "exit"]
