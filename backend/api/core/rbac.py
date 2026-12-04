import uuid
from collections.abc import Callable

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.core.database import get_db
from api.core.deps import get_current_user
from api.models.attendance_record import AttendanceRecord
from api.models.internal_mark import InternalMark
from api.models.student import Student
from api.models.subject import Subject
from api.models.user import User, UserRole
from api.services.audit import get_client_ip, log_action


def require_roles(*roles: UserRole) -> Callable[[User], User]:
    """Dependency factory that enforces the current user has one of the allowed roles."""

    def _role_checker(
        request: Request,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        if current_user.role not in roles:
            log_action(
                db=db,
                user_id=current_user.id,
                action="ACCESS_DENIED",
                resource=request.url.path,
                details={
                    "required_roles": [r.value for r in roles],
                    "actual_role": current_user.role.value,
                },
                ip_address=get_client_ip(request),
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return current_user

    return _role_checker


require_student = require_roles(UserRole.STUDENT)
require_faculty = require_roles(UserRole.FACULTY)
require_hod = require_roles(UserRole.HOD)


def assert_student_access(
    user: User, student_id: uuid.UUID, db: Session
) -> Student:
    """Ensure `user` is authorized to access `student_id`, returning the Student."""
    student = db.get(Student, student_id)
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found",
        )

    if user.role == UserRole.HOD:
        return student

    if user.role == UserRole.STUDENT:
        if student.user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access this student record",
            )
        return student

    if user.role == UserRole.FACULTY:
        faculty_subject_ids = select(Subject.id).where(Subject.faculty_id == user.id)
        has_attendance = db.scalar(
            select(AttendanceRecord.id)
            .where(
                AttendanceRecord.student_id == student_id,
                AttendanceRecord.subject_id.in_(faculty_subject_ids),
            )
            .limit(1)
        )
        if has_attendance is not None:
            return student

        has_marks = db.scalar(
            select(InternalMark.id)
            .where(
                InternalMark.student_id == student_id,
                InternalMark.subject_id.in_(faculty_subject_ids),
            )
            .limit(1)
        )
        if has_marks is not None:
            return student

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this student record",
        )

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Insufficient permissions",
    )


def assert_subject_access(
    user: User, subject_id: uuid.UUID, db: Session
) -> Subject:
    """Ensure `user` is authorized to access `subject_id`, returning the Subject."""
    if user.role == UserRole.STUDENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Students cannot access subject management",
        )

    subject = db.get(Subject, subject_id)
    if not subject:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subject not found",
        )

    if user.role == UserRole.HOD:
        return subject

    if user.role == UserRole.FACULTY:
        if subject.faculty_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access this subject",
            )
        return subject

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Insufficient permissions",
    )
