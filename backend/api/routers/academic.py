import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from api.core.database import get_db
from api.core.deps import get_current_user
from api.core.rbac import (
    assert_student_access,
    assert_subject_access,
    require_hod,
    require_roles,
    require_student,
)
from api.models.attendance_record import AttendanceRecord, AttendanceStatus
from api.models.internal_mark import InternalMark
from api.models.intervention import Intervention, InterventionStatus
from api.models.student import Student
from api.models.subject import Subject
from api.models.user import User, UserRole
from api.schemas.academic import (
    AtRiskStudentOut,
    AttendanceSummaryOut,
    HodOverviewOut,
    MarksSummaryOut,
    StudentOut,
    SubjectAverageAttendanceOut,
    SubjectOut,
    SubjectStudentSummaryOut,
    SupportFlagOut,
)
from api.schemas.interventions import InterventionOut
from api.services.audit import get_client_ip, log_action
from api.services.rules_engine import (
    evaluate_support_flags,
    get_at_risk_students,
    get_attendance_summary,
    get_marks_summary,
)

router = APIRouter(tags=["academic"])


@router.get("/students/me", response_model=StudentOut)
def get_my_student_profile(
    request: Request,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> Student:
    student = db.scalar(select(Student).where(Student.user_id == current_user.id))
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile not found",
        )
    log_action(
        db=db,
        user_id=current_user.id,
        action="VIEW_OWN_PROFILE",
        resource="students/me",
        ip_address=get_client_ip(request),
    )
    return student


@router.get("/students/me/interventions", response_model=list[InterventionOut])
def get_my_approved_interventions(
    request: Request,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[Intervention]:
    """Return ONLY APPROVED interventions for the authenticated student."""
    student = db.scalar(select(Student).where(Student.user_id == current_user.id))
    if not student:
        return []
    rows = list(
        db.scalars(
            select(Intervention)
            .where(
                Intervention.student_id == student.id,
                Intervention.status == InterventionStatus.APPROVED,
            )
            .order_by(Intervention.created_at.desc())
        ).all()
    )
    log_action(
        db=db,
        user_id=current_user.id,
        action="VIEW_OWN_INTERVENTIONS",
        resource="students/me/interventions",
        ip_address=get_client_ip(request),
    )
    return rows


@router.get("/students/{student_id}/attendance", response_model=AttendanceSummaryOut)
def get_student_attendance(
    student_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    assert_student_access(current_user, student_id, db)
    summary = get_attendance_summary(db, student_id)
    log_action(
        db=db,
        user_id=current_user.id,
        action="VIEW_STUDENT_ATTENDANCE",
        resource=f"students/{student_id}/attendance",
        ip_address=get_client_ip(request),
    )
    return summary


@router.get("/students/{student_id}/marks", response_model=MarksSummaryOut)
def get_student_marks(
    student_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    assert_student_access(current_user, student_id, db)
    summary = get_marks_summary(db, student_id)
    log_action(
        db=db,
        user_id=current_user.id,
        action="VIEW_STUDENT_MARKS",
        resource=f"students/{student_id}/marks",
        ip_address=get_client_ip(request),
    )
    return summary


@router.get("/students/{student_id}/flags", response_model=list[SupportFlagOut])
def get_student_flags(
    student_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_roles(UserRole.FACULTY, UserRole.HOD)),
    db: Session = Depends(get_db),
) -> list[dict]:
    assert_student_access(current_user, student_id, db)
    flags = evaluate_support_flags(db, student_id)
    log_action(
        db=db,
        user_id=current_user.id,
        action="VIEW_STUDENT_FLAGS",
        resource=f"students/{student_id}/flags",
        ip_address=get_client_ip(request),
    )
    return flags


@router.get("/subjects", response_model=list[SubjectOut])
def list_subjects(
    request: Request,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Subject]:
    if current_user.role == UserRole.HOD:
        stmt = select(Subject)
    elif current_user.role == UserRole.FACULTY:
        stmt = select(Subject).where(Subject.faculty_id == current_user.id)
    else:
        student = db.scalar(select(Student).where(Student.user_id == current_user.id))
        if not student:
            return []
        enrolled_ids = (
            select(AttendanceRecord.subject_id)
            .where(AttendanceRecord.student_id == student.id)
            .union(
                select(InternalMark.subject_id).where(
                    InternalMark.student_id == student.id
                )
            )
        )
        stmt = select(Subject).where(Subject.id.in_(enrolled_ids))

    subjects = list(
        db.scalars(stmt.order_by(Subject.code).limit(limit).offset(offset)).all()
    )
    log_action(
        db=db,
        user_id=current_user.id,
        action="LIST_SUBJECTS",
        resource="subjects",
        ip_address=get_client_ip(request),
    )
    return subjects


@router.get("/subjects/{subject_id}/students", response_model=list[SubjectStudentSummaryOut])
def list_subject_students(
    subject_id: uuid.UUID,
    request: Request,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SubjectStudentSummaryOut]:
    assert_subject_access(current_user, subject_id, db)

    att_subq = (
        select(
            AttendanceRecord.student_id.label("student_id"),
            (
                func.sum(
                    case(
                        (AttendanceRecord.status == AttendanceStatus.PRESENT, 1),
                        else_=0,
                    )
                )
                * 100.0
                / func.count(AttendanceRecord.id)
            ).label("att_pct"),
        )
        .where(AttendanceRecord.subject_id == subject_id)
        .group_by(AttendanceRecord.student_id)
        .subquery()
    )

    marks_subq = (
        select(
            InternalMark.student_id.label("student_id"),
            (
                func.sum(InternalMark.marks_obtained)
                * 100.0
                / func.nullif(func.sum(InternalMark.max_marks), 0)
            ).label("marks_pct"),
        )
        .where(InternalMark.subject_id == subject_id)
        .group_by(InternalMark.student_id)
        .subquery()
    )

    stmt = (
        select(
            Student.id.label("student_id"),
            Student.roll_number.label("roll_number"),
            User.full_name.label("full_name"),
            func.coalesce(att_subq.c.att_pct, 0.0).label("att_pct"),
            func.coalesce(marks_subq.c.marks_pct, 0.0).label("marks_pct"),
        )
        .join(User, Student.user_id == User.id)
        .outerjoin(att_subq, att_subq.c.student_id == Student.id)
        .outerjoin(marks_subq, marks_subq.c.student_id == Student.id)
        .where((att_subq.c.student_id.isnot(None)) | (marks_subq.c.student_id.isnot(None)))
        .order_by(Student.roll_number)
        .limit(limit)
        .offset(offset)
    )

    rows = db.execute(stmt).all()
    log_action(
        db=db,
        user_id=current_user.id,
        action="LIST_SUBJECT_STUDENTS",
        resource=f"subjects/{subject_id}/students",
        ip_address=get_client_ip(request),
    )
    return [
        SubjectStudentSummaryOut(
            student_id=r.student_id,
            roll_number=r.roll_number,
            full_name=r.full_name,
            attendance_percentage=round(float(r.att_pct or 0.0), 2),
            marks_percentage=round(float(r.marks_pct or 0.0), 2),
        )
        for r in rows
    ]


@router.get("/subjects/{subject_id}/at-risk", response_model=list[AtRiskStudentOut])
def list_subject_at_risk(
    subject_id: uuid.UUID,
    request: Request,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(require_roles(UserRole.FACULTY, UserRole.HOD)),
    db: Session = Depends(get_db),
) -> list[dict]:
    assert_subject_access(current_user, subject_id, db)
    students = get_at_risk_students(db, subject_id=subject_id)
    log_action(
        db=db,
        user_id=current_user.id,
        action="LIST_SUBJECT_AT_RISK",
        resource=f"subjects/{subject_id}/at-risk",
        ip_address=get_client_ip(request),
    )
    return students[offset : offset + limit]


@router.get("/dashboard/hod-overview", response_model=HodOverviewOut)
def get_hod_overview(
    request: Request,
    current_user: User = Depends(require_hod),
    db: Session = Depends(get_db),
) -> HodOverviewOut:
    total_students = int(db.scalar(select(func.count(Student.id))) or 0)
    at_risk_count = len(get_at_risk_students(db))

    present_expr = func.sum(
        case((AttendanceRecord.status == AttendanceStatus.PRESENT, 1), else_=0)
    )
    total_expr = func.count(AttendanceRecord.id)
    avg_stmt = (
        select(
            Subject.id.label("subject_id"),
            Subject.code.label("subject_code"),
            Subject.name.label("name"),
            (present_expr * 100.0 / func.nullif(total_expr, 0)).label("avg_att"),
        )
        .outerjoin(AttendanceRecord, AttendanceRecord.subject_id == Subject.id)
        .group_by(Subject.id, Subject.code, Subject.name)
        .order_by(Subject.code)
    )
    avg_rows = db.execute(avg_stmt).all()
    subject_averages = [
        SubjectAverageAttendanceOut(
            subject_id=r.subject_id,
            subject_code=r.subject_code,
            name=r.name,
            average_attendance=round(float(r.avg_att or 0.0), 2),
        )
        for r in avg_rows
    ]

    log_action(
        db=db,
        user_id=current_user.id,
        action="VIEW_HOD_OVERVIEW",
        resource="dashboard/hod-overview",
        ip_address=get_client_ip(request),
    )
    return HodOverviewOut(
        total_students=total_students,
        at_risk_count=at_risk_count,
        subject_averages=subject_averages,
    )
