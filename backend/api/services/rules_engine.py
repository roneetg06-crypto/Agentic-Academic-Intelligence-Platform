import uuid
from typing import Any

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from api.core.config import get_settings
from api.models.attendance_record import AttendanceRecord, AttendanceStatus
from api.models.internal_mark import InternalMark
from api.models.student import Student
from api.models.subject import Subject


def get_attendance_summary(db: Session, student_id: uuid.UUID) -> dict[str, Any]:
    """Return per-subject attendance counts/percentages and overall percentage."""
    present_expr = func.sum(
        case((AttendanceRecord.status == AttendanceStatus.PRESENT, 1), else_=0)
    )
    total_expr = func.count(AttendanceRecord.id)

    stmt = (
        select(
            Subject.id.label("subject_id"),
            Subject.code.label("subject_code"),
            Subject.name.label("name"),
            present_expr.label("present"),
            total_expr.label("total"),
        )
        .join(Subject, AttendanceRecord.subject_id == Subject.id)
        .where(AttendanceRecord.student_id == student_id)
        .group_by(Subject.id, Subject.code, Subject.name)
        .order_by(Subject.code)
    )

    rows = db.execute(stmt).all()
    subjects: list[dict[str, Any]] = []
    overall_present = 0
    overall_total = 0

    for row in rows:
        present = int(row.present or 0)
        total = int(row.total or 0)
        pct = round((present / total) * 100, 2) if total > 0 else 0.0
        overall_present += present
        overall_total += total
        subjects.append(
            {
                "subject_id": str(row.subject_id),
                "subject_code": row.subject_code,
                "name": row.name,
                "present": present,
                "total": total,
                "percentage": pct,
            }
        )

    overall_pct = (
        round((overall_present / overall_total) * 100, 2)
        if overall_total > 0
        else 0.0
    )
    return {"subjects": subjects, "overall_percentage": overall_pct}


def get_marks_summary(db: Session, student_id: uuid.UUID) -> dict[str, Any]:
    """Return per-subject internal marks summary and overall average percentage."""
    stmt = (
        select(
            Subject.id.label("subject_id"),
            Subject.code.label("subject_code"),
            Subject.name.label("name"),
            func.count(InternalMark.id).label("assessments"),
            func.sum(InternalMark.marks_obtained).label("obtained"),
            func.sum(InternalMark.max_marks).label("max_marks"),
        )
        .join(Subject, InternalMark.subject_id == Subject.id)
        .where(InternalMark.student_id == student_id)
        .group_by(Subject.id, Subject.code, Subject.name)
        .order_by(Subject.code)
    )

    rows = db.execute(stmt).all()
    subjects: list[dict[str, Any]] = []

    for row in rows:
        assessments = int(row.assessments or 0)
        obtained = float(row.obtained or 0.0)
        max_marks = float(row.max_marks or 0.0)
        pct = round((obtained / max_marks) * 100, 2) if max_marks > 0 else 0.0
        subjects.append(
            {
                "subject_id": str(row.subject_id),
                "subject_code": row.subject_code,
                "name": row.name,
                "assessments": assessments,
                "obtained": round(obtained, 2),
                "max": round(max_marks, 2),
                "percentage": pct,
            }
        )

    overall_avg = (
        round(sum(s["percentage"] for s in subjects) / len(subjects), 2)
        if subjects
        else 0.0
    )
    return {"subjects": subjects, "overall_average": overall_avg}


def evaluate_support_flags(
    db: Session, student_id: uuid.UUID
) -> list[dict[str, Any]]:
    """Evaluate deterministic LOW_ATTENDANCE and LOW_MARKS flags for a student."""
    settings = get_settings()
    att_threshold = float(settings.ATTENDANCE_THRESHOLD)
    marks_threshold = float(settings.MARKS_THRESHOLD)

    flags: list[dict[str, Any]] = []

    att_summary = get_attendance_summary(db, student_id)
    for sub in att_summary["subjects"]:
        if sub["total"] > 0 and sub["percentage"] < att_threshold:
            diff = att_threshold - sub["percentage"]
            flags.append(
                {
                    "type": "LOW_ATTENDANCE",
                    "subject_code": sub["subject_code"],
                    "value": sub["percentage"],
                    "threshold": att_threshold,
                    "severity": "CRITICAL" if diff >= 10 else "WARNING",
                }
            )

    marks_summary = get_marks_summary(db, student_id)
    for sub in marks_summary["subjects"]:
        if sub["max"] > 0 and sub["percentage"] < marks_threshold:
            diff = marks_threshold - sub["percentage"]
            flags.append(
                {
                    "type": "LOW_MARKS",
                    "subject_code": sub["subject_code"],
                    "value": sub["percentage"],
                    "threshold": marks_threshold,
                    "severity": "CRITICAL" if diff >= 10 else "WARNING",
                }
            )

    return flags


def get_at_risk_students(
    db: Session,
    subject_id: uuid.UUID | None = None,
    faculty_id: uuid.UUID | None = None,
) -> list[dict[str, Any]]:
    """Return students with at least one support flag, optionally filtered."""
    settings = get_settings()
    att_threshold = float(settings.ATTENDANCE_THRESHOLD)
    marks_threshold = float(settings.MARKS_THRESHOLD)

    present_expr = func.sum(
        case((AttendanceRecord.status == AttendanceStatus.PRESENT, 1), else_=0)
    )
    total_expr = func.count(AttendanceRecord.id)
    att_pct_expr = (present_expr * 100.0) / total_expr

    att_stmt = (
        select(Student.id, Student.roll_number)
        .join(AttendanceRecord, AttendanceRecord.student_id == Student.id)
        .join(Subject, AttendanceRecord.subject_id == Subject.id)
    )
    if subject_id is not None:
        att_stmt = att_stmt.where(Subject.id == subject_id)
    if faculty_id is not None:
        att_stmt = att_stmt.where(Subject.faculty_id == faculty_id)
    att_stmt = att_stmt.group_by(Student.id, Student.roll_number, Subject.id).having(
        att_pct_expr < att_threshold
    )

    marks_pct_expr = (func.sum(InternalMark.marks_obtained) * 100.0) / func.nullif(
        func.sum(InternalMark.max_marks), 0
    )
    marks_stmt = (
        select(Student.id, Student.roll_number)
        .join(InternalMark, InternalMark.student_id == Student.id)
        .join(Subject, InternalMark.subject_id == Subject.id)
    )
    if subject_id is not None:
        marks_stmt = marks_stmt.where(Subject.id == subject_id)
    if faculty_id is not None:
        marks_stmt = marks_stmt.where(Subject.faculty_id == faculty_id)
    marks_stmt = marks_stmt.group_by(
        Student.id, Student.roll_number, Subject.id
    ).having(marks_pct_expr < marks_threshold)

    flagged: dict[uuid.UUID, str] = {}
    for sid, roll in db.execute(att_stmt).all():
        flagged[sid] = roll
    for sid, roll in db.execute(marks_stmt).all():
        flagged[sid] = roll

    results: list[dict[str, Any]] = []
    for sid, roll in sorted(flagged.items(), key=lambda x: x[1]):
        results.append(
            {
                "student_id": str(sid),
                "roll_number": roll,
                "flags": evaluate_support_flags(db, sid),
            }
        )
    return results


def get_class_below_threshold(
    db: Session,
    subject_id: uuid.UUID,
    threshold: float,
) -> list[dict[str, Any]]:
    """Return students in a subject whose attendance % is strictly below `threshold`."""
    present_expr = func.sum(
        case((AttendanceRecord.status == AttendanceStatus.PRESENT, 1), else_=0)
    )
    total_expr = func.count(AttendanceRecord.id)
    pct_expr = (present_expr * 100.0) / total_expr

    stmt = (
        select(
            Student.id.label("student_id"),
            Student.roll_number.label("roll_number"),
            present_expr.label("present"),
            total_expr.label("total"),
            pct_expr.label("percentage"),
        )
        .join(AttendanceRecord, AttendanceRecord.student_id == Student.id)
        .where(AttendanceRecord.subject_id == subject_id)
        .group_by(Student.id, Student.roll_number)
        .having(pct_expr < threshold)
        .order_by(Student.roll_number)
    )

    rows = db.execute(stmt).all()
    return [
        {
            "student_id": str(row.student_id),
            "roll_number": row.roll_number,
            "present": int(row.present or 0),
            "total": int(row.total or 0),
            "percentage": round(float(row.percentage or 0.0), 2),
        }
        for row in rows
    ]
