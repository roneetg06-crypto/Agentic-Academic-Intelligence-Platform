import json
import uuid
from datetime import date

import pytest
from fastmcp import Client
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from api.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
)
from api.models.attendance_record import AttendanceRecord, AttendanceStatus
from api.models.audit_log import AuditLog
from api.models.internal_mark import InternalMark
from api.models.student import Student
from api.models.subject import Subject
from api.models.user import User, UserRole
from mcp_server.server import mcp


@pytest.fixture()
def mcp_db(monkeypatch: pytest.MonkeyPatch):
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
    s2_user = User(
        id=uuid.uuid4(),
        email="s2@rrr.edu",
        password_hash=pw,
        full_name="Student 2",
        role=UserRole.STUDENT,
    )
    db.add_all([fac, s1_user, s2_user])

    s1 = Student(
        id=uuid.uuid4(),
        user_id=s1_user.id,
        roll_number="22CSE001",
        department="CSE",
        semester=5,
        section="A",
    )
    s2 = Student(
        id=uuid.uuid4(),
        user_id=s2_user.id,
        roll_number="22CSE002",
        department="CSE",
        semester=5,
        section="A",
    )
    db.add_all([s1, s2])

    sub = Subject(
        id=uuid.uuid4(),
        code="CS301",
        name="DBMS",
        department="CSE",
        semester=5,
        faculty_id=fac.id,
    )
    db.add(sub)

    db.add_all(
        [
            AttendanceRecord(
                student_id=s1.id,
                subject_id=sub.id,
                date=date(2026, 1, 1),
                status=AttendanceStatus.PRESENT,
            ),
            AttendanceRecord(
                student_id=s2.id,
                subject_id=sub.id,
                date=date(2026, 1, 1),
                status=AttendanceStatus.ABSENT,
            ),
        ]
    )
    s1_user_id = str(s1_user.id)
    s2_id = str(s2.id)
    db.commit()
    db.close()

    monkeypatch.setattr("mcp_server.server.SessionLocal", TestingSession)
    return {"s1_user_id": s1_user_id, "s2_id": s2_id}


@pytest.mark.anyio
async def test_mcp_list_tools() -> None:
    async with Client(mcp) as client:
        tools = await client.list_tools()
        names = {t.name for t in tools}
        assert names == {
            "get_student_attendance",
            "get_student_marks",
            "retrieve_policy_documents",
        }


@pytest.mark.anyio
async def test_mcp_student_own_and_cross_id_forced(mcp_db) -> None:
    token = create_access_token(mcp_db["s1_user_id"], "STUDENT")
    async with Client(mcp) as client:
        res1 = await client.call_tool(
            "get_student_attendance", {"access_token": token}
        )
        data1 = json.loads(res1.content[0].text)
        assert data1["overall_percentage"] == 100.0

        # Passing s2's id still returns s1's own 100% attendance
        res2 = await client.call_tool(
            "get_student_attendance",
            {"access_token": token, "student_id": mcp_db["s2_id"]},
        )
        data2 = json.loads(res2.content[0].text)
        assert data2["overall_percentage"] == 100.0


@pytest.mark.anyio
async def test_mcp_garbage_and_refresh_tokens_rejected(mcp_db) -> None:
    refresh_tok = create_refresh_token(mcp_db["s1_user_id"], "STUDENT")
    async with Client(mcp) as client:
        with pytest.raises(Exception):
            await client.call_tool(
                "get_student_attendance", {"access_token": "not.a.jwt"}
            )
        with pytest.raises(Exception):
            await client.call_tool(
                "get_student_attendance", {"access_token": refresh_tok}
            )
