import uuid
from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.core.config import get_settings
from api.core.rbac import assert_student_access, assert_subject_access
from api.models.student import Student
from api.models.subject import Subject
from api.models.user import User, UserRole
from api.services import rules_engine
from api.services.audit import log_action


class ToolPermissionError(PermissionError):
    """Raised when an authenticated user is not authorized to run an academic tool."""


def _deny(db: Session, user: User, action: str, detail: str) -> None:
    log_action(
        db=db,
        user_id=user.id,
        action="TOOL_ACCESS_DENIED",
        resource=action,
        details={"role": user.role.value, "reason": detail},
    )
    raise ToolPermissionError(detail)


def _resolve_target_student_id(
    db: Session, user: User, student_id: str | uuid.UUID | None
) -> uuid.UUID:
    if user.role == UserRole.STUDENT:
        own_student = db.scalar(select(Student).where(Student.user_id == user.id))
        if not own_student:
            _deny(db, user, "resolve_target_student", "Student profile not found")
        return own_student.id

    if student_id is None:
        raise ValueError("student_id is required for FACULTY/HOD")

    sid = uuid.UUID(str(student_id))
    try:
        assert_student_access(user, sid, db)
    except HTTPException as exc:
        if exc.status_code == 403:
            _deny(db, user, "assert_student_access", exc.detail)
        raise
    return sid


def get_student_attendance(
    db: Session,
    user: User,
    student_id: str | uuid.UUID | None = None,
    subject_code: str | None = None,
) -> dict[str, Any]:
    """Return attendance summary for a student (forced to own record for STUDENT)."""
    sid = _resolve_target_student_id(db, user, student_id)
    summary = rules_engine.get_attendance_summary(db, sid)
    if subject_code:
        code_upper = subject_code.strip().upper()
        summary["subjects"] = [
            s for s in summary["subjects"] if s["subject_code"].upper() == code_upper
        ]
    return summary


def get_student_marks(
    db: Session,
    user: User,
    student_id: str | uuid.UUID | None = None,
    subject_code: str | None = None,
) -> dict[str, Any]:
    """Return internal marks summary for a student (forced to own record for STUDENT)."""
    sid = _resolve_target_student_id(db, user, student_id)
    summary = rules_engine.get_marks_summary(db, sid)
    if subject_code:
        code_upper = subject_code.strip().upper()
        summary["subjects"] = [
            s for s in summary["subjects"] if s["subject_code"].upper() == code_upper
        ]
    return summary


def get_class_below_threshold(
    db: Session,
    user: User,
    subject_code: str,
    threshold: float | None = None,
) -> list[dict[str, Any]]:
    """Return students below attendance threshold for a subject (FACULTY own / HOD)."""
    if user.role == UserRole.STUDENT:
        _deny(db, user, "get_class_below_threshold", "Students cannot list class data")

    subject = db.scalar(
        select(Subject).where(Subject.code == subject_code.strip().upper())
    )
    if not subject:
        return []

    try:
        assert_subject_access(user, subject.id, db)
    except HTTPException as exc:
        if exc.status_code == 403:
            _deny(db, user, "get_class_below_threshold", exc.detail)
        raise

    eff_threshold = (
        float(threshold)
        if threshold is not None
        else float(get_settings().ATTENDANCE_THRESHOLD)
    )
    return rules_engine.get_class_below_threshold(db, subject.id, eff_threshold)


def resolve_student(
    db: Session,
    user: User,
    roll_number: str,
) -> dict[str, str]:
    """Resolve a roll_number to student_id (FACULTY/HOD only, access-checked)."""
    if user.role == UserRole.STUDENT:
        _deny(db, user, "resolve_student", "Students cannot resolve other students")

    student = db.scalar(
        select(Student).where(Student.roll_number == roll_number.strip().upper())
    )
    if not student:
        raise ValueError(f"Student not found: {roll_number}")

    try:
        assert_student_access(user, student.id, db)
    except HTTPException as exc:
        if exc.status_code == 403:
            _deny(db, user, "resolve_student", exc.detail)
        raise

    return {"student_id": str(student.id), "roll_number": student.roll_number}


TOOLS: dict[str, dict[str, Any]] = {
    "get_student_attendance": {
        "function": get_student_attendance,
        "description": "Get per-subject and overall attendance summary for a student.",
        "parameters": {
            "type": "object",
            "properties": {
                "student_id": {"type": "string", "description": "Optional student UUID"},
                "subject_code": {"type": "string", "description": "Optional subject code"},
            },
        },
    },
    "get_student_marks": {
        "function": get_student_marks,
        "description": "Get per-subject internal marks summary for a student.",
        "parameters": {
            "type": "object",
            "properties": {
                "student_id": {"type": "string", "description": "Optional student UUID"},
                "subject_code": {"type": "string", "description": "Optional subject code"},
            },
        },
    },
    "get_class_below_threshold": {
        "function": get_class_below_threshold,
        "description": "List students below an attendance threshold for a subject.",
        "parameters": {
            "type": "object",
            "properties": {
                "subject_code": {"type": "string", "description": "Subject code e.g. CS301"},
                "threshold": {"type": "number", "description": "Attendance % threshold"},
            },
            "required": ["subject_code"],
        },
    },
    "resolve_student": {
        "function": resolve_student,
        "description": "Resolve a student roll number to their student_id.",
        "parameters": {
            "type": "object",
            "properties": {
                "roll_number": {"type": "string", "description": "Roll number e.g. 22CSE001"},
            },
            "required": ["roll_number"],
        },
    },
}
