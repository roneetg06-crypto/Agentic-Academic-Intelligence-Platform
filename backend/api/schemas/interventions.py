import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from agents.schemas import InterventionPlan
from api.models.intervention import InterventionStatus


class InterventionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    student_id: uuid.UUID
    created_by: uuid.UUID
    subject_id: uuid.UUID | None
    risk_reason: str
    plan_json: dict[str, Any]
    status: InterventionStatus
    reviewed_by: uuid.UUID | None
    reviewed_at: datetime | None
    created_at: datetime


class InterventionUpdateRequest(BaseModel):
    plan: InterventionPlan


class InterventionRejectRequest(BaseModel):
    reason: str = Field(..., min_length=1, max_length=500)
