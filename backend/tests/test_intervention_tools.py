import uuid
from datetime import date

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from agents.schemas import InterventionPlan
from agents.tools.academic_tools import ToolPermissionError
from agents.tools.intervention_tools import (
    create_draft_intervention,
    evaluate_support_flags,
    find_students_needing_intervention,
)
from api.core.security import hash_password
from api.models.attendance_record import AttendanceRecord, AttendanceStatus
from api.models.audit_log import AuditLog
from api.models.internal_mark import InternalMark
from api.models.intervention import Intervention, InterventionStatus
from api.models.student import Student
from api.models.subject import Subject
from api.models.user import User, UserRole


@pytest.fixture()
def int_env():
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
    hod = User(
        id=uuid.uuid4(),
        email="hod@rrr.edu",
        password_hash=pw,
        full_name="HOD",
        role=UserRole.HOD,
    )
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
    db.add_all([hod, fac1, fac2, s1_user])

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
    db.commit()

    plan = InterventionPlan(
        summary="Low attendance in CS301",
        risk_factors=["Attendance 0%"],
        weekly_actions=["Attend all classes"],
        target_attendance=75.0,
        target_marks=40.0,
        faculty_note="Monitor weekly",
    )

    try:
        yield {
            "db": db,
            "hod": hod,
            "fac1": fac1,
            "fac2": fac2,
            "s1_user": s1_user,
            "s1": s1,
            "sub1": sub1,
            "plan": plan,
        }
    finally:
        db.close()


def test_draft_is_always_pending_approval(int_env) -> None:
    db = int_env["db"]
    iid = create_draft_intervention(
        db,
        int_env["fac1"],
        int_env["s1"].id,
        "Low attendance",
        int_env["plan"],
        subject_id=int_env["sub1"].id,
    )
    row = db.get(Intervention, uuid.UUID(iid))
    assert row is not None
    assert row.status == InterventionStatus.PENDING_APPROVAL


def test_duplicate_guard_returns_existing_id(int_env) -> None:
    db = int_env["db"]
    first_id = create_draft_intervention(
        db,
        int_env["fac1"],
        int_env["s1"].id,
        "Low attendance",
        int_env["plan"],
        subject_id=int_env["sub1"].id,
    )
    second_id = create_draft_intervention(
        db,
        int_env["fac1"],
        int_env["s1"].id,
        "Low attendance again",
        int_env["plan"],
        subject_id=int_env["sub1"].id,
    )
    assert first_id == second_id


def test_student_role_denied(int_env) -> None:
    db = int_env["db"]
    with pytest.raises(ToolPermissionError):
        evaluate_support_flags(db, int_env["s1_user"], int_env["s1"].id)
    with pytest.raises(ToolPermissionError):
        create_draft_intervention(
            db, int_env["s1_user"], int_env["s1"].id, "reason", int_env["plan"]
        )
    with pytest.raises(ToolPermissionError):
        find_students_needing_intervention(db, int_env["s1_user"])


def test_faculty_cannot_draft_outside_subjects(int_env) -> None:
    db = int_env["db"]
    with pytest.raises(ToolPermissionError):
        create_draft_intervention(
            db,
            int_env["fac2"],
            int_env["s1"].id,
            "Low attendance",
            int_env["plan"],
            subject_id=int_env["sub1"].id,
        )
