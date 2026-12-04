import random
import sys
import uuid
from datetime import date, timedelta
from pathlib import Path

from passlib.context import CryptContext
from sqlalchemy import delete, insert, select, func

# Ensure backend/ is on sys.path when running as `python scripts/seed.py`
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from api.core.database import SessionLocal  # noqa: E402
from api.models import (  # noqa: E402
    AttendanceRecord,
    AttendanceStatus,
    AuditLog,
    InternalMark,
    Intervention,
    Student,
    Subject,
    User,
    UserRole,
)

BATCH_SIZE = 5000

FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Ayaan",
    "Krishna", "Ishaan", "Shaurya", "Atharv", "Advik", "Pranav", "Dhruv",
    "Kabir", "Ritvik", "Ananya", "Diya", "Saanvi", "Aadhya", "Kiara", "Myra",
    "Pari", "Anika", "Navya", "Ira", "Riya", "Sneha", "Pooja", "Neha", "Kavya",
    "Meera", "Tanvi", "Shreya", "Nisha", "Rohan", "Siddharth", "Karan", "Vikram",
]

LAST_NAMES = [
    "Sharma", "Verma", "Gupta", "Patel", "Reddy", "Nair", "Iyer", "Rao",
    "Kumar", "Singh", "Joshi", "Kulkarni", "Desai", "Mehta", "Agarwal",
    "Malhotra", "Kapoor", "Bhat", "Menon", "Choudhary", "Mishra", "Pandey",
    "Tiwari", "Saxena", "Bansal",
]

SUBJECTS_DATA = [
    ("CS301", "DBMS"),
    ("CS302", "OS"),
    ("CS303", "CN"),
    ("CS304", "ML"),
    ("CS305", "SE"),
    ("CS306", "DAA"),
]


def bulk_insert(session, model, rows: list[dict]) -> None:
    for i in range(0, len(rows), BATCH_SIZE):
        session.execute(insert(model), rows[i : i + BATCH_SIZE])


def get_class_dates(num_days: int = 40) -> list[date]:
    """Return `num_days` recent class dates, skipping Sundays."""
    dates: list[date] = []
    current = date.today() - timedelta(days=1)
    while len(dates) < num_days:
        if current.weekday() != 6:  # 6 == Sunday
            dates.append(current)
        current -= timedelta(days=1)
    dates.reverse()
    return dates


def main() -> None:
    random.seed(42)
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    password_hash = pwd_context.hash("Demo@1234")

    with SessionLocal() as session:
        # 1. Clear seeded tables in FK-safe order
        session.execute(delete(Intervention))
        session.execute(delete(AttendanceRecord))
        session.execute(delete(InternalMark))
        session.execute(delete(AuditLog))
        session.execute(delete(Student))
        session.execute(delete(Subject))
        session.execute(delete(User))
        session.commit()

        # 2. Users: 1 HOD, 5 Faculty, 100 Students
        users_rows: list[dict] = []

        hod_id = uuid.uuid4()
        users_rows.append(
            {
                "id": hod_id,
                "email": "hod@rrr.edu",
                "password_hash": password_hash,
                "full_name": "Dr. Rajeshwar Kulkarni",
                "role": UserRole.HOD,
                "is_active": True,
            }
        )

        faculty_ids: list[uuid.UUID] = []
        faculty_names = [
            "Prof. Arvind Sharma",
            "Prof. Sunita Nair",
            "Prof. Vikramaditya Rao",
            "Prof. Meenakshi Iyer",
            "Prof. Sandeep Verma",
        ]
        for idx in range(1, 6):
            fid = uuid.uuid4()
            faculty_ids.append(fid)
            users_rows.append(
                {
                    "id": fid,
                    "email": f"faculty{idx}@rrr.edu",
                    "password_hash": password_hash,
                    "full_name": faculty_names[idx - 1],
                    "role": UserRole.FACULTY,
                    "is_active": True,
                }
            )

        student_rows: list[dict] = []
        sections = ["A", "B", "C", "D"]
        student_meta: list[dict] = []

        for idx in range(1, 101):
            uid = uuid.uuid4()
            sid = uuid.uuid4()
            full_name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
            roll_number = f"22CSE{idx:03d}"
            section = sections[(idx - 1) // 25]

            users_rows.append(
                {
                    "id": uid,
                    "email": f"student{idx}@rrr.edu",
                    "password_hash": password_hash,
                    "full_name": full_name,
                    "role": UserRole.STUDENT,
                    "is_active": True,
                }
            )
            student_rows.append(
                {
                    "id": sid,
                    "user_id": uid,
                    "roll_number": roll_number,
                    "department": "CSE",
                    "semester": 5,
                    "section": section,
                }
            )
            student_meta.append({"id": sid, "roll_number": roll_number})

        bulk_insert(session, User, users_rows)
        bulk_insert(session, Student, student_rows)

        # 3. Subjects: 6 subjects distributed across 5 faculty
        subject_rows: list[dict] = []
        subject_meta: list[dict] = []
        for idx, (code, name) in enumerate(SUBJECTS_DATA):
            sub_id = uuid.uuid4()
            subject_rows.append(
                {
                    "id": sub_id,
                    "code": code,
                    "name": name,
                    "department": "CSE",
                    "semester": 5,
                    "faculty_id": faculty_ids[idx % len(faculty_ids)],
                }
            )
            subject_meta.append({"id": sub_id, "code": code, "name": name})

        bulk_insert(session, Subject, subject_rows)

        # 4. Assign student profiles (70% good, 20% at-risk, 10% critical)
        indices = list(range(100))
        random.shuffle(indices)
        critical_set = set(indices[:10])
        at_risk_set = set(indices[10:30])
        # Weak marks (~15%): overlap 8 with at-risk/critical + 7 from good
        weak_marks_set = set(indices[:4] + indices[10:14] + indices[30:37])

        class_dates = get_class_dates(40)
        attendance_rows: list[dict] = []
        marks_rows: list[dict] = []

        # Track per-student issues for summary
        student_issues: dict[str, list[str]] = {}

        for s_idx, s_info in enumerate(student_meta):
            sid = s_info["id"]
            roll = s_info["roll_number"]
            issues: list[str] = []

            if s_idx in critical_set:
                low_att_subs = set(random.sample(range(6), random.randint(3, 5)))
            elif s_idx in at_risk_set:
                low_att_subs = set(random.sample(range(6), random.randint(1, 3)))
            else:
                low_att_subs = set()

            if s_idx in weak_marks_set:
                weak_mark_subs = set(random.sample(range(6), random.randint(1, 2)))
            else:
                weak_mark_subs = set()

            for sub_idx, sub in enumerate(subject_meta):
                sub_id = sub["id"]
                sub_code = sub["code"]

                # Attendance
                if sub_idx in low_att_subs:
                    if s_idx in critical_set:
                        target_pct = random.uniform(0.45, 0.62)
                    else:
                        target_pct = random.uniform(0.58, 0.72)
                else:
                    target_pct = random.uniform(0.80, 0.95)

                present_count = 0
                for d in class_dates:
                    is_present = random.random() < target_pct
                    if is_present:
                        present_count += 1
                    attendance_rows.append(
                        {
                            "id": uuid.uuid4(),
                            "student_id": sid,
                            "subject_id": sub_id,
                            "date": d,
                            "status": (
                                AttendanceStatus.PRESENT
                                if is_present
                                else AttendanceStatus.ABSENT
                            ),
                        }
                    )

                att_pct = (present_count / len(class_dates)) * 100
                if att_pct < 75.0:
                    issues.append(f"{sub_code}(att:{att_pct:.0f}%)")

                # Internal Marks: Mid1 /30, Mid2 /30, Assignment /10 (total /70)
                if sub_idx in weak_mark_subs:
                    mid1 = round(random.uniform(6, 11), 1)
                    mid2 = round(random.uniform(6, 11), 1)
                    assign = round(random.uniform(2, 4), 1)
                else:
                    mid1 = round(random.uniform(16, 29), 1)
                    mid2 = round(random.uniform(16, 29), 1)
                    assign = round(random.uniform(6, 10), 1)

                marks_rows.extend(
                    [
                        {
                            "id": uuid.uuid4(),
                            "student_id": sid,
                            "subject_id": sub_id,
                            "assessment_name": "Mid1",
                            "marks_obtained": mid1,
                            "max_marks": 30.0,
                        },
                        {
                            "id": uuid.uuid4(),
                            "student_id": sid,
                            "subject_id": sub_id,
                            "assessment_name": "Mid2",
                            "marks_obtained": mid2,
                            "max_marks": 30.0,
                        },
                        {
                            "id": uuid.uuid4(),
                            "student_id": sid,
                            "subject_id": sub_id,
                            "assessment_name": "Assignment",
                            "marks_obtained": assign,
                            "max_marks": 10.0,
                        },
                    ]
                )

                marks_pct = ((mid1 + mid2 + assign) / 70.0) * 100
                if marks_pct < 40.0:
                    issues.append(f"{sub_code}(marks:{marks_pct:.0f}%)")

            if issues:
                student_issues[roll] = issues

        bulk_insert(session, AttendanceRecord, attendance_rows)
        bulk_insert(session, InternalMark, marks_rows)
        session.commit()

        # 5. Print summary
        counts = {
            "users": session.scalar(select(func.count()).select_from(User)),
            "students": session.scalar(select(func.count()).select_from(Student)),
            "subjects": session.scalar(select(func.count()).select_from(Subject)),
            "attendance_records": session.scalar(
                select(func.count()).select_from(AttendanceRecord)
            ),
            "internal_marks": session.scalar(
                select(func.count()).select_from(InternalMark)
            ),
        }

        print("=== Seed Complete ===")
        for table, count in counts.items():
            print(f"  {table}: {count}")

        sorted_at_risk = sorted(
            student_issues.items(), key=lambda x: len(x[1]), reverse=True
        )
        print(f"\nAt-risk students (att < 75% or marks < 40%): {len(sorted_at_risk)}")
        print("Top 10 at-risk students:")
        for roll, issues in sorted_at_risk[:10]:
            print(f"  {roll}: {', '.join(issues)}")


if __name__ == "__main__":
    main()
