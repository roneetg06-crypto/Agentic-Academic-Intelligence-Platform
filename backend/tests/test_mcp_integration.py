import uuid
from datetime import date
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from agents.academic_agent import AcademicAnswer
from agents.router import RouterDecision, run_router
from api.core.security import create_access_token, hash_password
from api.models.attendance_record import AttendanceRecord, AttendanceStatus
from api.models.audit_log import AuditLog
from api.models.internal_mark import InternalMark
from api.models.student import Student
from api.models.subject import Subject
from api.models.user import User, UserRole


@pytest.fixture()
def mcp_int_env(monkeypatch: pytest.MonkeyPatch):
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    for model in (
        User,
        Student,
        Subject,
        AttendanceRecord,
        InternalMark,
        AuditLog,
    ):
        model.__table__.create(bind=engine)

    TestingSession = sessionmaker(bind=engine)
    db = TestingSession()

    pw = hash_password("Demo@1234")
    fac = User(
        id=uuid.uuid4(),
        email="fac@rrr.edu",
        password_hash=pw,
        full_name="Fac",
        role=UserRole.FACULTY,
    )
    s1_user = User(
        id=uuid.uuid4(),
        email="s1@rrr.edu",
        password_hash=pw,
        full_name="Student 1",
        role=UserRole.STUDENT,
    )
    db.add_all([fac, s1_user])
    s1 = Student(
        id=uuid.uuid4(),
        user_id=s1_user.id,
        roll_number="22CSE001",
        department="CSE",
        semester=5,
        section="A",
    )
    db.add(s1)
    sub = Subject(
        id=uuid.uuid4(),
        code="CS301",
        name="DBMS",
        department="CSE",
        semester=5,
        faculty_id=fac.id,
    )
    db.add(sub)
    db.add(
        AttendanceRecord(
            student_id=s1.id,
            subject_id=sub.id,
            date=date(2026, 1, 1),
            status=AttendanceStatus.PRESENT,
        )
    )
    db.commit()

    monkeypatch.setattr("mcp_server.server.SessionLocal", TestingSession)
    try:
        yield {"db": db, "s1_user": s1_user}
    finally:
        db.close()


def test_use_mcp_true_and_false_match_and_trace(
    mcp_int_env, monkeypatch: pytest.MonkeyPatch
) -> None:
    db = mcp_int_env["db"]
    user = mcp_int_env["s1_user"]
    token = create_access_token(str(user.id), "STUDENT")

    mock_llm = MagicMock()
    mock_llm.structured_chat.return_value = RouterDecision(agent="academic")
    monkeypatch.setattr(
        "agents.router.AcademicAgent.answer",
        lambda self, d, u, q: AcademicAnswer(
            answer="100% attendance.",
            data={"overall_percentage": 100.0},
            tool_used="get_student_attendance",
        ),
    )

    monkeypatch.setattr(
        "agents.router.get_settings", lambda: SimpleNamespace(USE_MCP=False)
    )
    direct_state = run_router(
        db, user, "What is my attendance?", llm_client=mock_llm, access_token=token
    )
    assert "via_direct" in direct_state["trace"]

    monkeypatch.setattr(
        "agents.router.get_settings", lambda: SimpleNamespace(USE_MCP=True)
    )
    mcp_state = run_router(
        db, user, "What is my attendance?", llm_client=mock_llm, access_token=token
    )
    assert "via_mcp" in mcp_state["trace"]
    assert mcp_state["data"] == direct_state["data"]
