import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from agents.early_warning_agent import EarlyWarningAgent
from agents.tools.academic_tools import ToolPermissionError
from api.core.database import get_db
from api.core.rbac import assert_student_access, require_roles
from api.models.attendance_record import AttendanceRecord
from api.models.internal_mark import InternalMark
from api.models.intervention import Intervention, InterventionStatus
from api.models.subject import Subject
from api.models.user import User, UserRole
from api.schemas.interventions import (
    InterventionOut,
    InterventionRejectRequest,
    InterventionUpdateRequest,
)
from api.services.audit import get_client_ip, log_action

router = APIRouter(prefix="/interventions", tags=["interventions"])


@router.post("/draft/{student_id}", status_code=status.HTTP_201_CREATED)
def draft_intervention(
    student_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_roles(UserRole.FACULTY, UserRole.HOD)),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Generate and save a PENDING_APPROVAL intervention draft for a student."""
    agent = EarlyWarningAgent()
    try:
        result = agent.draft_for_student(db, current_user, student_id)
    except ToolPermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))

    log_action(
        db=db,
        user_id=current_user.id,
        action="INTERVENTION_DRAFT_ENDPOINT",
        resource=f"interventions/draft/{student_id}",
        details={"intervention_id": result.get("intervention_id")},
        ip_address=get_client_ip(request),
    )
    return result


@router.post("/scan")
def scan_and_draft_interventions(
    request: Request,
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(require_roles(UserRole.FACULTY, UserRole.HOD)),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    """Scan for at-risk students without interventions and draft plans."""
    agent = EarlyWarningAgent()
    results = agent.scan_and_draft(db, current_user, limit=limit)
    log_action(
        db=db,
        user_id=current_user.id,
        action="INTERVENTION_SCAN",
        resource="interventions/scan",
        details={"drafted_count": len(results)},
        ip_address=get_client_ip(request),
    )
    return results


def _get_intervention_with_access(
    intervention_id: uuid.UUID, user: User, db: Session
) -> Intervention:
    entry = db.get(Intervention, intervention_id)
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Intervention not found",
        )
    assert_student_access(user, entry.student_id, db)
    return entry


@router.get("", response_model=list[InterventionOut])
def list_interventions(
    request: Request,
    status_filter: InterventionStatus | None = Query(None, alias="status"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(require_roles(UserRole.FACULTY, UserRole.HOD)),
    db: Session = Depends(get_db),
) -> list[Intervention]:
    """List interventions (FACULTY: own students, HOD: all)."""
    stmt = select(Intervention)
    if status_filter is not None:
        stmt = stmt.where(Intervention.status == status_filter)

    if current_user.role == UserRole.FACULTY:
        fac_sub_ids = select(Subject.id).where(Subject.faculty_id == current_user.id)
        stu_ids = (
            select(AttendanceRecord.student_id)
            .where(AttendanceRecord.subject_id.in_(fac_sub_ids))
            .union(
                select(InternalMark.student_id).where(
                    InternalMark.subject_id.in_(fac_sub_ids)
                )
            )
        )
        stmt = stmt.where(Intervention.student_id.in_(stu_ids))

    rows = list(
        db.scalars(
            stmt.order_by(Intervention.created_at.desc()).limit(limit).offset(offset)
        ).all()
    )
    log_action(
        db=db,
        user_id=current_user.id,
        action="LIST_INTERVENTIONS",
        resource="interventions",
        ip_address=get_client_ip(request),
    )
    return rows


@router.get("/{intervention_id}", response_model=InterventionOut)
def get_intervention(
    intervention_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_roles(UserRole.FACULTY, UserRole.HOD)),
    db: Session = Depends(get_db),
) -> Intervention:
    entry = _get_intervention_with_access(intervention_id, current_user, db)
    log_action(
        db=db,
        user_id=current_user.id,
        action="VIEW_INTERVENTION",
        resource=f"interventions/{intervention_id}",
        ip_address=get_client_ip(request),
    )
    return entry


@router.patch("/{intervention_id}", response_model=InterventionOut)
def update_intervention_plan(
    intervention_id: uuid.UUID,
    payload: InterventionUpdateRequest,
    request: Request,
    current_user: User = Depends(require_roles(UserRole.FACULTY, UserRole.HOD)),
    db: Session = Depends(get_db),
) -> Intervention:
    entry = _get_intervention_with_access(intervention_id, current_user, db)
    if entry.status != InterventionStatus.PENDING_APPROVAL:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only PENDING_APPROVAL interventions can be edited",
        )
    entry.plan_json = payload.plan.model_dump()
    db.commit()
    db.refresh(entry)
    log_action(
        db=db,
        user_id=current_user.id,
        action="UPDATE_INTERVENTION",
        resource=f"interventions/{intervention_id}",
        ip_address=get_client_ip(request),
    )
    return entry


@router.post("/{intervention_id}/approve", response_model=InterventionOut)
def approve_intervention(
    intervention_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_roles(UserRole.FACULTY, UserRole.HOD)),
    db: Session = Depends(get_db),
) -> Intervention:
    entry = _get_intervention_with_access(intervention_id, current_user, db)
    if entry.status != InterventionStatus.PENDING_APPROVAL:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Intervention is not in PENDING_APPROVAL state",
        )
    entry.status = InterventionStatus.APPROVED
    entry.reviewed_by = current_user.id
    entry.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(entry)
    log_action(
        db=db,
        user_id=current_user.id,
        action="APPROVE_INTERVENTION",
        resource=f"interventions/{intervention_id}/approve",
        ip_address=get_client_ip(request),
    )
    return entry


@router.post("/{intervention_id}/reject", response_model=InterventionOut)
def reject_intervention(
    intervention_id: uuid.UUID,
    payload: InterventionRejectRequest,
    request: Request,
    current_user: User = Depends(require_roles(UserRole.FACULTY, UserRole.HOD)),
    db: Session = Depends(get_db),
) -> Intervention:
    entry = _get_intervention_with_access(intervention_id, current_user, db)
    if entry.status != InterventionStatus.PENDING_APPROVAL:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Intervention is not in PENDING_APPROVAL state",
        )
    updated_plan = dict(entry.plan_json or {})
    updated_plan["review_note"] = payload.reason
    entry.plan_json = updated_plan
    entry.status = InterventionStatus.REJECTED
    entry.reviewed_by = current_user.id
    entry.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(entry)
    log_action(
        db=db,
        user_id=current_user.id,
        action="REJECT_INTERVENTION",
        resource=f"interventions/{intervention_id}/reject",
        ip_address=get_client_ip(request),
    )
    return entry
