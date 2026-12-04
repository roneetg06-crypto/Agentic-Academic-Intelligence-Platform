import uuid
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from api.core.database import get_db
from api.core.deps import get_current_user
from api.core.security import hash_password
from api.main import app
from api.models.audit_log import AuditLog
from api.models.user import User, UserRole
from api.services.audit import log_action


def test_redaction_works() -> None:
    mock_db = MagicMock()
    log_action(
        db=mock_db,
        user_id=uuid.uuid4(),
        action="TEST_ACTION",
        resource="test",
        details={
            "email": "user@rrr.edu",
            "password": "secret",
            "token": "jwt-123",
            "api_key": "gsk_123",
            "Authorization": "Bearer xyz",
            "nested": {"password": "inner"},
        },
        ip_address="127.0.0.1",
    )
    mock_db.add.assert_called_once()
    entry: AuditLog = mock_db.add.call_args[0][0]
    assert entry.details["email"] == "user@rrr.edu"
    assert entry.details["password"] == "[REDACTED]"
    assert entry.details["token"] == "[REDACTED]"
    assert entry.details["api_key"] == "[REDACTED]"
    assert entry.details["Authorization"] == "[REDACTED]"
    assert entry.details["nested"]["password"] == "[REDACTED]"


def test_login_creates_audit_log() -> None:
    user = User(
        id=uuid.uuid4(),
        email="student1@rrr.edu",
        password_hash=hash_password("Demo@1234"),
        full_name="Test Student",
        role=UserRole.STUDENT,
        is_active=True,
    )
    mock_db = MagicMock()
    mock_db.scalar.return_value = user

    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        client = TestClient(app)
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "student1@rrr.edu", "password": "Demo@1234"},
            headers={"X-Forwarded-For": "203.0.113.5"},
        )
        assert resp.status_code == 200
        mock_db.add.assert_called_once()
        entry: AuditLog = mock_db.add.call_args[0][0]
        assert entry.action == "LOGIN_SUCCESS"
        assert entry.user_id == user.id
        assert entry.ip_address == "203.0.113.5"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize("role", [UserRole.STUDENT, UserRole.FACULTY])
def test_non_hod_gets_403_on_audit_logs(role: UserRole) -> None:
    user = User(
        id=uuid.uuid4(),
        email=f"{role.value.lower()}@rrr.edu",
        password_hash="hashed",
        full_name="Test User",
        role=role,
        is_active=True,
    )
    mock_db = MagicMock()
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        client = TestClient(app)
        resp = client.get("/api/v1/audit-logs")
        assert resp.status_code == 403
    finally:
        app.dependency_overrides.clear()
