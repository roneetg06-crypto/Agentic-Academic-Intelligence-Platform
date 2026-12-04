import importlib

import pytest
from fastapi.testclient import TestClient

from api.core.config import Settings


def _base_kwargs(**overrides) -> dict:
    data = {
        "ENVIRONMENT": "production",
        "DATABASE_URL": "postgresql+psycopg://user:pass@host:5432/db",
        "GROQ_API_KEY": "gsk_test_1234567890",
        "GROQ_MODEL": "openai/gpt-oss-120b",
        "JWT_SECRET": "a" * 40,
        "FRONTEND_URL": "https://rrr-ai.vercel.app",
    }
    data.update(overrides)
    return data


def test_production_rejects_short_or_placeholder_jwt_secret() -> None:
    short_secret = "too-short-secret"
    with pytest.raises(ValueError) as exc_info:
        Settings(**_base_kwargs(JWT_SECRET=short_secret))
    assert short_secret not in str(exc_info.value)

    with pytest.raises(ValueError):
        Settings(**_base_kwargs(JWT_SECRET="changeme"))


def test_production_rejects_non_https_frontend_url() -> None:
    with pytest.raises(ValueError, match="https://"):
        Settings(**_base_kwargs(FRONTEND_URL="http://localhost:5173"))


def test_docs_disabled_in_production(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("JWT_SECRET", "x" * 48)
    monkeypatch.setenv("FRONTEND_URL", "https://rrr-ai.vercel.app")
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_1234567890")
    monkeypatch.setenv("GROQ_MODEL", "openai/gpt-oss-120b")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")

    import api.core.config as config_mod
    import api.main as main_mod

    config_mod.get_settings.cache_clear()
    importlib.reload(main_mod)
    try:
        client = TestClient(main_mod.app)
        assert client.get("/docs").status_code == 404
        assert client.get("/redoc").status_code == 404
        assert client.get("/openapi.json").status_code == 404
    finally:
        config_mod.get_settings.cache_clear()
        monkeypatch.delenv("ENVIRONMENT", raising=False)
        importlib.reload(main_mod)
