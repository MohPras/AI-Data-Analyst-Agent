
import os
from pathlib import Path
from dataclasses import dataclass
from dotenv import load_dotenv

# Root project
BASE_DIR = Path(__file__).resolve().parents[3]

# Load environment variables
load_dotenv(BASE_DIR / ".env")

APP_NAME = os.getenv("APP_NAME", "DataPilot AI")
APP_VERSION = os.getenv("APP_VERSION", "0.1.0")
APP_ENV = os.getenv("APP_ENV", "development")

BACKEND_HOST = os.getenv("BACKEND_HOST", "127.0.0.1")
BACKEND_PORT = int(os.getenv("BACKEND_PORT", "8000"))

FRONTEND_URL = os.getenv(
    "FRONTEND_URL",
    "http://localhost:3000"
)

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)


def _env_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True, repr=False)
class LangSmithSettings:
    """Privacy-safe optional LangSmith configuration."""

    tracing_enabled: bool = False
    api_key: str | None = None
    project: str = "datapilot-ai-dev"
    endpoint: str = "https://api.smith.langchain.com"

    def __repr__(self) -> str:
        return (
            "LangSmithSettings(tracing_enabled="
            f"{self.tracing_enabled!r}, api_key=<redacted>, "
            f"project={self.project!r}, endpoint={self.endpoint!r})"
        )


def get_langsmith_settings(environ: dict[str, str] | None = None) -> LangSmithSettings:
    values = os.environ if environ is None else environ
    return LangSmithSettings(
        tracing_enabled=_env_bool(values.get("LANGSMITH_TRACING"), False),
        api_key=values.get("LANGSMITH_API_KEY") or None,
        project=values.get("LANGSMITH_PROJECT", "datapilot-ai-dev"),
        endpoint=values.get("LANGSMITH_ENDPOINT", "https://api.smith.langchain.com"),
    )


LANGSMITH_SETTINGS = get_langsmith_settings()

# File ini berfungsi sebagai pusat konfigurasi backend agar kita tidak perlu menuliskan konfigurasi secara berulang di setiap file Python.
