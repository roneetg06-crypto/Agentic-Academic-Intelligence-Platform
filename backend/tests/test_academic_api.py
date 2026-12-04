import uuid
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from api.core.database import get_db
from api.core.deps import get_current_user
from api.core.security import hash_password
from api.main import app
from api.models.attendance_record import AttendanceRecord, AttendanceStatus
from api.models.internal_mark import InternalMark
from api.models.student import Student
from api.models.subject import Subject
from api.models.user import User, UserRole


@pytest.fixture()
def academic_env():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    for model in (User, Student, Subject, AttendanceRecord, InternalMark):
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
        full_name="Faculty 1",
        role=UserRole.FACULTY,
    )
    fac2 = User(
        id=uuid.uuid4(),
        email="fac2@rrr.edu",
        password_hash=pw,
        full_name="Faculty 2",
        role=UserRole.FACULTY,
    )
    stu1_user = User(
        id=uuid.uuid4(),
        email="s1@rrr.edu",
        password_hash=pw,
        full_name="Student 1",
        role=UserRole.STUDENT,
    )
    stu2_user = User(
        id=uuid.uuid4(),
        email="s2@rrr.edu",
        password_hash=pw,
        full_name="Student 2",
        role=UserRole.STUDENT,
    )
    db.add_all([hod, fac1, fac2, stu1_user, stu2_user])

    stu1 = Student(
        id=uuid.uuid4(),
        user_id=stu1_user.id,
        roll_number="22CSE001",
        department="CSE",
        semester=5,
        section="A",
    )
    stu2 = Student(
        id=uuid.uuid4(),
        user_id=stu2_user.id,
        roll_number="22CSE002",
        department="CSE",
        semester=5,
        section="A",
    )
    db.add_all([stu1, stu2])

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

    db.add(
        AttendanceRecord(
            student_id=stu1.id,
            subject_id=sub1.id,
            date=date(2026, 1, 1),
            status=AttendanceStatus.ABSENT,
        )
    )
    db.add(
        InternalMark(
            student_id=stu1.id,
            subject_id=sub1.id,
            assessment_name="Mid1",
            marks_obtained=10.0,
            max_marks=30.0,
        )
    )
    db.commit()

    app.dependency_overrides[get_db] = lambda: db
    try:
        yield {
            "hod": hod,
            "fac1": fac1,
            "fac2": fac2,
            "stu1_user": stu1_user,
            "stu1": stu1,
            "stu2": stu2,
            "sub1": sub1,
            "sub2": sub2,
        }
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_student_cannot_read_other_student_data(academic_env) -> None:
    app.dependency_overrides[get_current_user] = lambda: academic_env["stu1_user"]
    client = TestClient(app)

    # Own profile works
    assert client.get("/api/v1/students/me").status_code == 200
    # Own attendance works
    assert (
        client.get(f"/api/v1/students/{academic_env['stu1'].id}/attendance").status_code
        == 200
    )
    # Other student's attendance & marks denied
    assert (
        client.get(f"/api/v1/students/{academic_env['stu2'].id}/attendance").status_code
        == 403
    )
    assert (
        client.get(f"/api/v1/students/{academic_env['stu2'].id}/marks").status_code
        == 403
    )


def test_faculty_cannot_read_other_faculty_subject(academic_env) -> None:
    app.dependency_overrides[get_current_user] = lambda: academic_env["fac1"]
    client = TestClient(app)

    # Own subject works
    assert (
        client.get(f"/api/v1/subjects/{academic_env['sub1'].id}/students").status_code
        == 200
    )
    # Other faculty's subject denied
    assert (
        client.get(f"/api/v1/subjects/{academic_env['sub2'].id}/students").status_code
        == 403
    )
    assert (
        client.get(f"/api/v1/subjects/{academic_env['sub2'].id}/at-risk").status_code
        == 403
    )


def test_hod_can_read_all(academic_env) -> None:
    app.dependency_overrides[get_current_user] = lambda: academic_env["hod"]
    client = TestClient(app)

    assert (
        client.get(f"/api/v1/students/{academic_env['stu1'].id}/attendance").status_code
        == 200
    )
    assert (
        client.get(f"/api/v1/students/{academic_env['stu1'].id}/flags").status_code
        == 200
    )
    assert (
        client.get(f"/api/v1/subjects/{academic_env['sub2'].id}/students").status_code
        == 200
    )
    overview = client.get("/api/v1/dashboard/hod-overview")
    assert overview.status_code == 200
    assert overview.json()["total_students"] == 2
