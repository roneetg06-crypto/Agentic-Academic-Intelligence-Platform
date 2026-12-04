import uuid
from datetime import date

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from agents.tools.academic_tools import (
    ToolPermissionError,
    get_class_below_threshold,
    get_student_attendance,
)
from api.core.security import hash_password
from api.models.attendance_record import AttendanceRecord, AttendanceStatus
from api.models.audit_log import AuditLog
from api.models.internal_mark import InternalMark
from api.models.student import Student
from api.models.subject import Subject
from api.models.user import User, UserRole


@pytest.fixture()
def tools_env():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    for model in (User, Student, Subject, AttendanceRecord, InternalMark):
        model.__table__.create(bind=engine)
    # Create audit_logs without JSONB issues on SQLite by skipping or using mock if needed;
    # SQLite supports JSONB via SQLAlchemy's dialect compiler in SA 2.0
    AuditLog.__table__.create(bind=engine)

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
    s2_user = User(
        id=uuid.uuid4(),
        email="s2@rrr.edu",
        password_hash=pw,
        full_name="Student 2",
        role=UserRole.STUDENT,
    )
    db.add_all([hod, fac1, fac2, s1_user, s2_user])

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

    sub1 = Subject(
        id=uuid.uuid4(),
        code="CS301",
        name="DBMS",
        department="CSE",
        semester=5,
        faculty_id=fac1.id,
    )
    sub2 = Subject(
        id=uuid.uuid4(),
        code="CS302",
        name="OS",
        department="CSE",
        semester=5,
        faculty_id=fac2.id,
    )
    db.add_all([sub1, sub2])

    db.add_all(
        [
            AttendanceRecord(
                student_id=s1.id,
                subject_id=sub1.id,
                date=date(2026, 1, 1),
                status=AttendanceStatus.PRESENT,
            ),
            AttendanceRecord(
                student_id=s2.id,
                subject_id=sub2.id,
                date=date(2026, 1, 1),
                status=AttendanceStatus.ABSENT,
            ),
        ]
    )
    db.commit()

    try:
        yield {
            "db": db,
            "hod": hod,
            "fac1": fac1,
            "fac2": fac2,
            "s1_user": s1_user,
            "s1": s1,
            "s2": s2,
        }
    finally:
        db.close()


def test_student_forced_to_own_data(tools_env) -> None:
    db = tools_env["db"]
    # Student 1 passes Student 2's ID, but still gets Student 1's 100% CS301 attendance
    res = get_student_attendance(
        db, tools_env["s1_user"], student_id=tools_env["s2"].id
    )
    assert res["overall_percentage"] == 100.0
    assert res["subjects"][0]["subject_code"] == "CS301"


def test_faculty_cross_subject_denied(tools_env) -> None:
    db = tools_env["db"]
    with pytest.raises(ToolPermissionError):
        get_class_below_threshold(db, tools_env["fac1"], "CS302")


def test_hod_can_query_all(tools_env) -> None:
    db = tools_env["db"]
    below = get_class_below_threshold(db, tools_env["hod"], "CS302", threshold=75.0)
    assert len(below) == 1
    assert below[0]["roll_number"] == "22CSE002"


def test_student_class_below_threshold_denied(tools_env) -> None:
    db = tools_env["db"]
    with pytest.raises(ToolPermissionError):
        get_class_below_threshold(db, tools_env["s1_user"], "CS301")
