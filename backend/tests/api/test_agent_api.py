from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.services import agent_service


client = TestClient(app)


class FakeMessage:
    def __init__(self, content, tool_calls=None):
        self.content = content
        self.tool_calls = tool_calls or []


class FakeAgent:
    def invoke(self, payload):
        assert payload["messages"][0]["role"] == "user"
        return {"messages": [FakeMessage("Saya adalah DataPilot AI.")]}


def test_chat_offline_contract_without_gemini(monkeypatch):
    monkeypatch.setattr(agent_service, "create_data_analyst_agent", lambda: FakeAgent())
    response = client.post("/api/v1/agent/chat", json={"message": "Jelaskan kemampuanmu."})
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["message"] == "Saya adalah DataPilot AI."
    assert data["tool_execution_count"] == 0
    assert data["request_id"]


def test_chat_with_dataset_context_and_tool_metadata(monkeypatch):
    class ToolAgent(FakeAgent):
        def invoke(self, payload):
            assert "sales.csv" in payload["messages"][0]["content"]
            return {"messages": [FakeMessage("Rata-rata adalah 30.", [{"name": "calculate_mean", "args": {"numbers": [10, 20, 30, 40, 50]}}]) ]}

    monkeypatch.setattr(agent_service, "create_data_analyst_agent", lambda: ToolAgent())
    response = client.post("/api/v1/agent/chat", json={"message": "Hitung rata-rata.", "dataset_filename": "sales.csv"})
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["dataset_filename"] == "sales.csv"
    assert data["tool_executions"][0]["tool_name"] == "calculate_mean"


def test_chat_rejects_invalid_messages_and_dataset():
    assert client.post("/api/v1/agent/chat", json={"message": "   "}).status_code == 422
    assert client.post("/api/v1/agent/chat", json={"message": "hello", "dataset_filename": "missing.csv"}).status_code == 404
    assert client.post("/api/v1/agent/chat", json={"message": "hello", "dataset_filename": "../secret.csv"}).status_code == 400


def test_chat_missing_key_is_controlled(monkeypatch):
    def fail():
        raise ValueError("GOOGLE_API_KEY belum dikonfigurasi.")
    monkeypatch.setattr(agent_service, "create_data_analyst_agent", fail)
    response = client.post("/api/v1/agent/chat", json={"message": "hello"})
    assert response.status_code == 503
    assert "API_KEY" not in response.text
    assert "/" not in response.text


def test_agent_openapi_and_startup_without_provider_call():
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert "/api/v1/agent/chat" in response.json()["paths"]
    assert client.get("/health").status_code == 200
