from app.core.config import LangSmithSettings, get_langsmith_settings
from app.core.langsmith_client import check_langsmith_connection, get_langsmith_client


def test_disabled_tracing_does_not_initialize_client():
    settings = LangSmithSettings(tracing_enabled=False, api_key="secret")
    assert get_langsmith_client(settings) is None
    result = check_langsmith_connection(settings)
    assert result.connected is False
    assert result.enabled is False


def test_missing_credentials_is_fail_open():
    settings = LangSmithSettings(tracing_enabled=True, api_key=None)
    assert get_langsmith_client(settings) is None
    result = check_langsmith_connection(settings)
    assert result.connected is False
    assert "not configured" in result.message


def test_configuration_defaults_and_valid_values():
    defaults = get_langsmith_settings({})
    assert defaults.tracing_enabled is False
    configured = get_langsmith_settings({
        "LANGSMITH_TRACING": "true",
        "LANGSMITH_API_KEY": "secret-value",
        "LANGSMITH_PROJECT": "test-project",
        "LANGSMITH_ENDPOINT": "https://example.test",
    })
    assert configured.tracing_enabled is True
    assert configured.project == "test-project"
    assert "secret-value" not in repr(configured)
    assert "secret-value" not in str(configured)


def test_client_initialization_failure_is_fail_open(monkeypatch):
    settings = LangSmithSettings(tracing_enabled=True, api_key="secret")
    monkeypatch.setattr("langsmith.Client", lambda **_: (_ for _ in ()).throw(RuntimeError("secret")))
    assert get_langsmith_client(settings) is None


def test_connection_check_uses_mock_and_hides_network_error():
    class Client:
        def list_projects(self, **_):
            raise RuntimeError("api_key=secret-value")

    settings = LangSmithSettings(tracing_enabled=True, api_key="secret")
    result = check_langsmith_connection(settings, client=Client())
    assert result.connected is False
    assert "secret-value" not in result.message
    assert result.category == "sdk_or_client"


def test_connection_check_reports_sanitized_http_category():
    class Response:
        status_code = 403

    class Client:
        def list_projects(self, **_):
            error = RuntimeError("api_key=secret-value")
            error.response = Response()
            raise error

    result = check_langsmith_connection(
        LangSmithSettings(tracing_enabled=True, api_key="secret"), client=Client()
    )
    assert result.category == "authentication_or_authorization"
    assert result.status_code == 403
    assert "secret-value" not in result.message


def test_connection_check_reports_timeout_category():
    class Client:
        def list_projects(self, **_):
            raise TimeoutError("private timeout detail")

    result = check_langsmith_connection(
        LangSmithSettings(tracing_enabled=True, api_key="secret"), client=Client()
    )
    assert result.category == "timeout"
    assert result.status_code is None
    assert "private timeout detail" not in result.message


def test_nested_langsmith_error_category_uses_cause_without_exposing_message():
    class Client:
        def list_projects(self, **_):
            try:
                raise TimeoutError("secret transport detail")
            except TimeoutError as cause:
                raise RuntimeError("LangSmithError wrapper") from cause

    result = check_langsmith_connection(
        LangSmithSettings(tracing_enabled=True, api_key="secret"), client=Client()
    )
    assert result.category == "timeout"
    assert "secret transport detail" not in result.message


def test_connection_check_succeeds_with_mock():
    class Client:
        def list_projects(self, **_):
            return iter(())

    result = check_langsmith_connection(
        LangSmithSettings(tracing_enabled=True, api_key="secret"), client=Client()
    )
    assert result.connected is True
