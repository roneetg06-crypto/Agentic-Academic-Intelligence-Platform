import uuid
from datetime import date, timedelta

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from api.core.security import hash_password
from api.models.attendance_record import AttendanceRecord, AttendanceStatus
from api.models.internal_mark import InternalMark
from api.models.student import Student
from api.models.subject import Subject
from api.models.user import User, UserRole
from api.services.rules_engine import (
    evaluate_support_flags,
    get_at_risk_students,
    get_attendance_summary,
    get_class_below_threshold,
    get_marks_summary,
)


@pytest.fixture()
def db_session() -> Session:
    engine = create_engine("sqlite:///:memory:")
    # Create only the tables needed for rules_engine (avoids PG-specific Vector/JSONB)
    for model in (User, Student, Subject, AttendanceRecord, InternalMark):
        model.__table__.create(bind=engine)

    TestingSession = sessionmaker(bind=engine)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()


def _seed_fixture(db: Session) -> dict[str, uuid.UUID]:
    pw = hash_password("Demo@1234")
    faculty = User(
        id=uuid.uuid4(),
        email="fac@rrr.edu",
        password_hash=pw,
        full_name="Prof. X",
        role=UserRole.FACULTY,
    )
    u1 = User(
        id=uuid.uuid4(),
        email="s1@rrr.edu",
        password_hash=pw,
        full_name="Student One",
        role=UserRole.STUDENT,
    )
    u2 = User(
        id=uuid.uuid4(),
        email="s2@rrr.edu",
        password_hash=pw,
        full_name="Student Two",
        role=UserRole.STUDENT,
    )
    u3 = User(
        id=uuid.uuid4(),
        email="s3@rrr.edu",
        password_hash=pw,
        full_name="Student Three",
        role=UserRole.STUDENT,
    )
    db.add_all([faculty, u1, u2, u3])

    s1 = Student(
        id=uuid.uuid4(),
        user_id=u1.id,
        roll_number="22CSE001",
        department="CSE",
        semester=5,
        section="A",
    )
    s2 = Student(
        id=uuid.uuid4(),
        user_id=u2.id,
        roll_number="22CSE002",
        department="CSE",
        semester=5,
        section="A",
    )
    s3 = Student(
        id=uuid.uuid4(),
        user_id=u3.id,
        roll_number="22CSE003",
        department="CSE",
        semester=5,
        section="A",
    )
    db.add_all([s1, s2, s3])

    sub = Subject(
        id=uuid.uuid4(),
        code="CS301",
        name="DBMS",
        department="CSE",
        semester=5,
        faculty_id=faculty.id,
    )
    db.add(sub)

    base_date = date(2026, 1, 1)
    # s1: exactly 75% (3/4 present) -> NOT flagged
    for i in range(4):
        db.add(
            AttendanceRecord(
                student_id=s1.id,
                subject_id=sub.id,
                date=base_date + timedelta(days=i),
                status=AttendanceStatus.PRESENT if i < 3 else AttendanceStatus.ABSENT,
            )
        )
    db.add(
        InternalMark(
            student_id=s1.id,
            subject_id=sub.id,
            assessment_name="Mid1",
            marks_obtained=20.0,
            max_marks=30.0,
        )
    )

    # s2: 50% attendance (2/4) -> CRITICAL; 25% marks (10/40) -> CRITICAL
    for i in range(4):
        db.add(
            AttendanceRecord(
                student_id=s2.id,
                subject_id=sub.id,
                date=base_date + timedelta(days=i),
                status=AttendanceStatus.PRESENT if i < 2 else AttendanceStatus.ABSENT,
            )
        )
    db.add(
        InternalMark(
            student_id=s2.id,
            subject_id=sub.id,
            assessment_name="Mid1",
            marks_obtained=10.0,
            max_marks=40.0,
        )
    )

    # s3: zero records
    db.commit()
    return {"s1": s1.id, "s2": s2.id, "s3": s3.id, "sub": sub.id, "fac": faculty.id}


def test_boundary_75_not_flagged(db_session: Session) -> None:
    ids = _seed_fixture(db_session)
    att = get_attendance_summary(db_session, ids["s1"])
    assert att["overall_percentage"] == 75.0
    assert att["subjects"][0]["percentage"] == 75.0

    flags = evaluate_support_flags(db_session, ids["s1"])
    assert flags == []


def test_critical_severity_flags(db_session: Session) -> None:
    ids = _seed_fixture(db_session)
    marks = get_marks_summary(db_session, ids["s2"])
    assert marks["overall_average"] == 25.0

    flags = evaluate_support_flags(db_session, ids["s2"])
    assert len(flags) == 2
    assert all(f["severity"] == "CRITICAL" for f in flags)
    types = {f["type"] for f in flags}
    assert types == {"LOW_ATTENDANCE", "LOW_MARKS"}


def test_zero_records_handled(db_session: Session) -> None:
    ids = _seed_fixture(db_session)
    att = get_attendance_summary(db_session, ids["s3"])
    marks = get_marks_summary(db_session, ids["s3"])
    flags = evaluate_support_flags(db_session, ids["s3"])

    assert att == {"subjects": [], "overall_percentage": 0.0}
    assert marks == {"subjects": [], "overall_average": 0.0}
    assert flags == []


def test_at_risk_and_class_below_threshold(db_session: Session) -> None:
    ids = _seed_fixture(db_session)
    at_risk = get_at_risk_students(db_session, subject_id=ids["sub"])
    assert len(at_risk) == 1
    assert at_risk[0]["roll_number"] == "22CSE002"

    below_75 = get_class_below_threshold(db_session, ids["sub"], 75.0)
    assert len(below_75) == 1
    assert below_75[0]["roll_number"] == "22CSE002"
    assert below_75[0]["percentage"] == 50.0
