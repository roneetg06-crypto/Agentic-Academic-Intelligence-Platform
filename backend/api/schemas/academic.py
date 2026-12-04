import uuid
from pydantic import BaseModel, ConfigDict


class StudentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    roll_number: str
    department: str
    semester: int
    section: str


class SubjectAttendanceOut(BaseModel):
    subject_id: str
    subject_code: str
    name: str
    present: int
    total: int
    percentage: float


class AttendanceSummaryOut(BaseModel):
    subjects: list[SubjectAttendanceOut]
    overall_percentage: float


class SubjectMarksOut(BaseModel):
    subject_id: str
    subject_code: str
    name: str
    assessments: int
    obtained: float
    max: float
    percentage: float


class MarksSummaryOut(BaseModel):
    subjects: list[SubjectMarksOut]
    overall_average: float


class SupportFlagOut(BaseModel):
    type: str
    subject_code: str
    value: float
    threshold: float
    severity: str


class SubjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    name: str
    department: str
    semester: int
    faculty_id: uuid.UUID


class SubjectStudentSummaryOut(BaseModel):
    student_id: uuid.UUID
    roll_number: str
    full_name: str
    attendance_percentage: float
    marks_percentage: float


class AtRiskStudentOut(BaseModel):
    student_id: str
    roll_number: str
    flags: list[SupportFlagOut]


class SubjectAverageAttendanceOut(BaseModel):
    subject_id: uuid.UUID
    subject_code: str
    name: str
    average_attendance: float


class HodOverviewOut(BaseModel):
    total_students: int
    at_risk_count: int
    subject_averages: list[SubjectAverageAttendanceOut]
