import uuid
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from api.core.database import get_db
from api.core.deps import get_current_user
from api.main import app
from api.models.audit_log import AuditLog
from api.models.user import User, UserRole
from api.routers.chat import _rate_buckets


def _make_user(role: UserRole) -> User:
    return User(
        id=uuid.uuid4(),
        email=f"{role.value.lower()}@rrr.edu",
        password_hash="hashed",
        full_name="Test User",
        role=role,
        is_active=True,
    )


@pytest.fixture(autouse=True)
def clear_rate_limits():
    _rate_buckets.clear()
    yield
    _rate_buckets.clear()


def test_no_token_returns_401_or_403() -> None:
    client = TestClient(app)
    resp = client.post("/api/v1/chat", json={"message": "Hello"})
    assert resp.status_code in (401, 403)


def test_student_rule_returns_policy_with_citations(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user = _make_user(UserRole.STUDENT)
    mock_db = MagicMock()
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: mock_db

    monkeypatch.setattr(
        "api.routers.chat.run_router",
        lambda *args, **kwargs: {
            "agent_used": "policy",
            "answer": "75% attendance is required [Academic Policy Handbook, p.1].",
            "citations": [{"document_name": "Academic Policy Handbook", "page_number": 1}],
            "data": None,
            "intervention_id": None,
            "error": None,
        },
    )

    try:
        client = TestClient(app)
        resp = client.post("/api/v1/chat", json={"message": "What is attendance rule?"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["agent_used"] == "policy"
        assert len(body["citations"]) == 1
        assert "trace_id" in body
    finally:
        app.dependency_overrides.clear()


def test_student_denied_other_student_marks_writes_audit_log(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user = _make_user(UserRole.STUDENT)
    mock_db = MagicMock()
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: mock_db

    monkeypatch.setattr(
        "api.routers.chat.run_router",
        lambda *args, **kwargs: {
            "agent_used": "academic",
            "answer": "You are not allowed to access that data.",
            "citations": [],
            "data": None,
            "intervention_id": None,
            "error": None,
        },
    )

    try:
        client = TestClient(app)
        resp = client.post(
            "/api/v1/chat", json={"message": "Show marks for 22CSE002"}
        )
        assert resp.status_code == 200
        assert "not allowed" in resp.json()["answer"].lower()
        mock_db.add.assert_called_once()
        entry: AuditLog = mock_db.add.call_args[0][0]
        assert entry.action == "CHAT_REQUEST"
    finally:
        app.dependency_overrides.clear()


def test_faculty_scan_creates_drafts(monkeypatch: pytest.MonkeyPatch) -> None:
    user = _make_user(UserRole.FACULTY)
    mock_db = MagicMock()
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: mock_db

    monkeypatch.setattr(
        "api.routers.chat.run_router",
        lambda *args, **kwargs: {
            "agent_used": "early_warning",
            "answer": "Scanned and drafted 2 intervention plan(s).",
            "citations": [],
            "data": {"summaries": [{"student_id": "s1"}, {"student_id": "s2"}]},
            "intervention_id": None,
            "error": None,
        },
    )

    try:
        client = TestClient(app)
        resp = client.post("/api/v1/chat", json={"message": "Scan at-risk students"})
        assert resp.status_code == 200
        assert resp.json()["agent_used"] == "early_warning"
        assert len(resp.json()["data"]["summaries"]) == 2
    finally:
        app.dependency_overrides.clear()


def test_rate_limit_triggers_429_on_21st_call(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user = _make_user(UserRole.STUDENT)
    mock_db = MagicMock()
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: mock_db

    monkeypatch.setattr(
        "api.routers.chat.run_router",
        lambda *args, **kwargs: {
            "agent_used": "out_of_scope",
            "answer": "ok",
            "citations": [],
            "data": None,
            "intervention_id": None,
            "error": None,
        },
    )

    try:
        client = TestClient(app)
        for _ in range(20):
            r = client.post("/api/v1/chat", json={"message": "hi"})
            assert r.status_code == 200
        r21 = client.post("/api/v1/chat", json={"message": "hi"})
        assert r21.status_code == 429
    finally:
        app.dependency_overrides.clear()
