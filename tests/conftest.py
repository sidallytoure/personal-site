import pytest


@pytest.fixture(autouse=True)
def no_key(monkeypatch):
    """No test may reach the real API."""
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
