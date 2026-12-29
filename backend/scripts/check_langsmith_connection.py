"""Explicit, sanitized LangSmith connectivity diagnostic.

Run from ``backend``. This script does not invoke Gemini or workflow code.
"""

from app.core.config import LANGSMITH_SETTINGS
from app.core.langsmith_client import check_langsmith_connection


def main() -> int:
    result = check_langsmith_connection()
    print(f"enabled={result.enabled}")
    print(f"connected={result.connected}")
    print(f"category={result.category}")
    print(f"status_code={result.status_code if result.status_code is not None else 'none'}")
    print(f"project={LANGSMITH_SETTINGS.project}")
    print(f"endpoint={LANGSMITH_SETTINGS.endpoint}")
    print(f"message={result.message}")
    return 0 if result.connected else 1


if __name__ == "__main__":
    raise SystemExit(main())
