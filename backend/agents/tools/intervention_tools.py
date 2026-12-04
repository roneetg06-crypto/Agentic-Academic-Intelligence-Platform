import uuid
from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from agents.schemas import InterventionPlan
from agents.tools.academic_tools import ToolPermissionError, _deny
from api.core.rbac import assert_student_access
from api.models.intervention import Intervention, InterventionStatus
from api.models.user import User, UserRole
from api.services import rules_engine
from api.services.audit import log_action


def evaluate_support_flags(
    db: Session,
    user: User,
    student_id: str | uuid.UUID,
) -> dict[str, Any]:
    """Evaluate deterministic support flags for a student (FACULTY/HOD only)."""
    if user.role == UserRole.STUDENT:
        _deny(db, user, "evaluate_support_flags", "Students cannot evaluate flags")

    sid = uuid.UUID(str(student_id))
    try:
        student = assert_student_access(user, sid, db)
    except HTTPException as exc:
        if exc.status_code == 403:
            _deny(db, user, "evaluate_support_flags", exc.detail)
        raise

    return {
        "student": {
            "id": str(student.id),
            "roll_number": student.roll_number,
            "department": student.department,
            "semester": student.semester,
            "section": student.section,
        },
        "attendance_summary": rules_engine.get_attendance_summary(db, sid),
        "marks_summary": rules_engine.get_marks_summary(db, sid),
        "flags": rules_engine.evaluate_support_flags(db, sid),
    }


def create_draft_intervention(
    db: Session,
    user: User,
    student_id: str | uuid.UUID,
    risk_reason: str,
    plan: InterventionPlan,
    subject_id: str | uuid.UUID | None = None,
) -> str:
    """Create a PENDING_APPROVAL intervention draft (idempotent per student+subject)."""
    if user.role == UserRole.STUDENT:
        _deny(
            db,
            user,
            "create_draft_intervention",
            "Students cannot create interventions",
        )

    sid = uuid.UUID(str(student_id))
    try:
        assert_student_access(user, sid, db)
    except HTTPException as exc:
        if exc.status_code == 403:
            _deny(db, user, "create_draft_intervention", exc.detail)
        raise

    sub_id = uuid.UUID(str(subject_id)) if subject_id is not None else None

    existing = db.scalar(
        select(Intervention).where(
            Intervention.student_id == sid,
            Intervention.subject_id == sub_id,
            Intervention.status == InterventionStatus.PENDING_APPROVAL,
        )
    )
    if existing is not None:
        return str(existing.id)

    entry = Intervention(
        id=uuid.uuid4(),
        student_id=sid,
        created_by=user.id,
        subject_id=sub_id,
        risk_reason=risk_reason,
        plan_json=plan.model_dump(),
        status=InterventionStatus.PENDING_APPROVAL,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)

    log_action(
        db=db,
        user_id=user.id,
        action="intervention_draft_created",
        resource="interventions",
        details={
            "intervention_id": str(entry.id),
            "student_id": str(sid),
            "subject_id": str(sub_id) if sub_id else None,
        },
    )
    return str(entry.id)


def find_students_needing_intervention(
    db: Session,
    user: User,
) -> list[str]:
    """Return student IDs with support flags and no pending/approved intervention."""
    if user.role == UserRole.STUDENT:
        _deny(
            db,
            user,
            "find_students_needing_intervention",
            "Students cannot query at-risk lists",
        )

    faculty_id = user.id if user.role == UserRole.FACULTY else None
    at_risk = rules_engine.get_at_risk_students(db, faculty_id=faculty_id)
    if not at_risk:
        return []

    existing_sids = set(
        str(sid)
        for sid in db.scalars(
            select(Intervention.student_id).where(
                Intervention.status.in_(
                    [InterventionStatus.PENDING_APPROVAL, InterventionStatus.APPROVED]
                )
            )
        ).all()
    )

    return [
        item["student_id"]
        for item in at_risk
        if item["student_id"] not in existing_sids
    ]
