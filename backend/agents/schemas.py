from pydantic import BaseModel, Field


class InterventionPlan(BaseModel):
    """Structured academic intervention plan generated for an at-risk student."""

    summary: str = Field(..., description="Brief overview of the student's academic risk.")
    risk_factors: list[str] = Field(
        ..., description="Key attendance or marks risk factors identified."
    )
    weekly_actions: list[str] = Field(
        ..., description="Actionable weekly steps for the student."
    )
    target_attendance: float = Field(
        ..., description="Target attendance percentage to achieve."
    )
    target_marks: float = Field(
        ..., description="Target internal marks percentage to achieve."
    )
    faculty_note: str = Field(
        ..., description="Guidance note for the reviewing faculty or HOD."
    )
