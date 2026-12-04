import os
import uuid
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from api.core.config import get_settings
from api.core.database import get_db
from api.core.security import create_access_token, hash_password
from api.main import app
from api.models.attendance_record import AttendanceRecord, AttendanceStatus
from api.models.audit_log import AuditLog
from api.models.internal_mark import InternalMark
from api.models.intervention import Intervention
from api.models.student import Student
from api.models.subject import Subject
from api.models.user import User, UserRole


def pytest_configure(config: pytest.Config) -> None:
    test_db_url = os.environ.get("TEST_DATABASE_URL", "")
    main_db_url = get_settings().DATABASE_URL
    if test_db_url and test_db_url == main_db_url:
        raise pytest.UsageError(
            "ABORT: TEST_DATABASE_URL must NEVER equal DATABASE_URL!"
        )


@pytest.fixture(autouse=True)
def mock_groq_unless_live(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> None:
    if request.node.get_closest_marker("live") or "test_llm_client" in request.node.nodeid:
        return
    monkeypatch.setattr(
        "agents.llm_client.GroqClient.chat",
        lambda self, messages, temperature=0.2: "Mocked LLM response.",
    )


@pytest.fixture()
def db() -> Session:
    test_db_url = os.environ.get("TEST_DATABASE_URL")
    if test_db_url:
        engine = create_engine(test_db_url)
    else:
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
            model.__table__.create(bind=engine, checkfirst=True)

    connection = engine.connect()
    transaction = connection.begin()
    TestingSession = sessionmaker(bind=connection)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture()
def client(db: Session) -> TestClient:
    app.dependency_overrides[get_db] = lambda: db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


@pytest.fixture()
def seeded_data(db: Session) -> dict:
    pw = hash_password("Demo@1234")
    hod = User(
        id=uuid.uuid4(),
        email="hod_test@rrr.edu",
        password_hash=pw,
        full_name="HOD Test",
        role=UserRole.HOD,
        is_active=True,
    )
    fac1 = User(
        id=uuid.uuid4(),
        email="fac1_test@rrr.edu",
        password_hash=pw,
        full_name="Faculty 1",
        role=UserRole.FACULTY,
        is_active=True,
    )
    fac2 = User(
        id=uuid.uuid4(),
        email="fac2_test@rrr.edu",
        password_hash=pw,
        full_name="Faculty 2",
        role=UserRole.FACULTY,
        is_active=True,
    )
    db.add_all([hod, fac1, fac2])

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

    students = []
    student_users = []
    base = date(2026, 1, 1)
    for i in range(1, 7):
        su = User(
            id=uuid.uuid4(),
            email=f"stu{i}_test@rrr.edu",
            password_hash=pw,
            full_name=f"Student {i}",
            role=UserRole.STUDENT,
            is_active=True,
        )
        st = Student(
            id=uuid.uuid4(),
            user_id=su.id,
            roll_number=f"22CSE00{i}",
            department="CSE",
            semester=5,
            section="A",
        )
        student_users.append(su)
        students.append(st)
    db.add_all(student_users + students)

    for idx, st in enumerate(students):
        # First 2 students are at-risk in sub1 (50%), others 100%
        for d_idx in range(4):
            status = (
                AttendanceStatus.PRESENT
                if (idx >= 2 or d_idx < 2)
                else AttendanceStatus.ABSENT
            )
            db.add(
                AttendanceRecord(
                    student_id=st.id,
                    subject_id=sub1.id,
                    date=base + timedelta(days=d_idx),
                    status=status,
                )
            )
        db.add(
            InternalMark(
                student_id=st.id,
                subject_id=sub1.id,
                assessment_name="Mid1",
                marks_obtained=10.0 if idx < 2 else 25.0,
                max_marks=30.0,
            )
        )

    db.commit()
    return {
        "hod": hod,
        "fac1": fac1,
        "fac2": fac2,
        "sub1": sub1,
        "sub2": sub2,
        "students": students,
        "student_users": student_users,
    }


@pytest.fixture()
def student_token(seeded_data: dict) -> str:
    u = seeded_data["student_users"][0]
    return create_access_token(str(u.id), u.role.value)


@pytest.fixture()
def faculty_token(seeded_data: dict) -> str:
    u = seeded_data["fac1"]
    return create_access_token(str(u.id), u.role.value)


@pytest.fixture()
def hod_token(seeded_data: dict) -> str:
    u = seeded_data["hod"]
    return create_access_token(str(u.id), u.role.value)
