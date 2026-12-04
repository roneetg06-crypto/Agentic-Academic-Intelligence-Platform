import uuid
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from api.core.database import get_db
from api.core.deps import get_current_user
from api.core.security import hash_password
from api.main import app
from api.models.attendance_record import AttendanceRecord, AttendanceStatus
from api.models.audit_log import AuditLog
from api.models.internal_mark import InternalMark
from api.models.intervention import Intervention, InterventionStatus
from api.models.student import Student
from api.models.subject import Subject
from api.models.user import User, UserRole


@pytest.fixture()
def int_api_env():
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
        Intervention,
        AuditLog,
    ):
        model.__table__.create(bind=engine)

    TestingSession = sessionmaker(bind=engine)
    db = TestingSession()

    pw = hash_password("Demo@1234")
    fac1 = User(
        id=uuid.uuid4(),
        email="fac1@rrr.edu",
        password_hash=pw,
        full_name="Fac 1",
        role=UserRole.FACULTY,
    )
    fac2 = User(
        id=uuid.uuid4(),
        email="fac2@rrr.edu",
        password_hash=pw,
        full_name="Fac 2",
        role=UserRole.FACULTY,
    )
    s1_user = User(
        id=uuid.uuid4(),
        email="s1@rrr.edu",
        password_hash=pw,
        full_name="Student 1",
        role=UserRole.STUDENT,
    )
    db.add_all([fac1, fac2, s1_user])

    s1 = Student(
        id=uuid.uuid4(),
        user_id=s1_user.id,
        roll_number="22CSE001",
        department="CSE",
        semester=5,
        section="A",
    )
    db.add(s1)

    sub1 = Subject(
        id=uuid.uuid4(),
        code="CS301",
        name="DBMS",
        department="CSE",
        semester=5,
        faculty_id=fac1.id,
    )
    db.add(sub1)

    db.add(
        AttendanceRecord(
            student_id=s1.id,
            subject_id=sub1.id,
            date=date(2026, 1, 1),
            status=AttendanceStatus.ABSENT,
        )
    )

    plan_dict = {
        "summary": "Low attendance",
        "risk_factors": ["Attendance 0%"],
        "weekly_actions": ["Attend classes"],
        "target_attendance": 75.0,
        "target_marks": 40.0,
        "faculty_note": "Monitor",
    }
    pending_int = Intervention(
        id=uuid.uuid4(),
        student_id=s1.id,
        created_by=fac1.id,
        subject_id=sub1.id,
        risk_reason="Low attendance",
        plan_json=plan_dict,
        status=InterventionStatus.PENDING_APPROVAL,
    )
    rejected_int = Intervention(
        id=uuid.uuid4(),
        student_id=s1.id,
        created_by=fac1.id,
        subject_id=sub1.id,
        risk_reason="Old",
        plan_json=plan_dict,
        status=InterventionStatus.REJECTED,
    )
    db.add_all([pending_int, rejected_int])
    db.commit()

    app.dependency_overrides[get_db] = lambda: db
    try:
        yield {
            "fac1": fac1,
            "fac2": fac2,
            "s1_user": s1_user,
            "pending_id": pending_int.id,
            "plan_dict": plan_dict,
        }
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_student_never_sees_pending_or_rejected(int_api_env) -> None:
    app.dependency_overrides[get_current_user] = lambda: int_api_env["s1_user"]
    client = TestClient(app)

    resp = client.get("/api/v1/students/me/interventions")
    assert resp.status_code == 200
    assert resp.json() == []


def test_student_cannot_approve(int_api_env) -> None:
    app.dependency_overrides[get_current_user] = lambda: int_api_env["s1_user"]
    client = TestClient(app)

    resp = client.post(f"/api/v1/interventions/{int_api_env['pending_id']}/approve")
    assert resp.status_code == 403


def test_faculty_cannot_approve_other_faculty_student(int_api_env) -> None:
    app.dependency_overrides[get_current_user] = lambda: int_api_env["fac2"]
    client = TestClient(app)

    resp = client.post(f"/api/v1/interventions/{int_api_env['pending_id']}/approve")
    assert resp.status_code == 403


def test_double_approve_and_edit_after_approval_return_409(int_api_env) -> None:
    app.dependency_overrides[get_current_user] = lambda: int_api_env["fac1"]
    client = TestClient(app)

    pid = int_api_env["pending_id"]
    assert client.post(f"/api/v1/interventions/{pid}/approve").status_code == 200
    assert client.post(f"/api/v1/interventions/{pid}/approve").status_code == 409
    assert (
        client.patch(
            f"/api/v1/interventions/{pid}",
            json={"plan": int_api_env["plan_dict"]},
        ).status_code
        == 409
    )
