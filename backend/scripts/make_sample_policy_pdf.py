from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer


PAGES_CONTENT = [
    (
        "Section 1: Attendance & Examination Eligibility",
        [
            "1.1 Minimum Attendance Requirement: Every student enrolled in an undergraduate or postgraduate program must maintain a minimum of 75% attendance in each registered course (theory and laboratory separately) to be eligible to appear for the end-semester examinations.",
            "1.2 Condonation Policy: Students whose attendance falls between 65% and 74.99% in a course may apply for attendance condonation through the Head of Department (HOD). Condonation is granted only upon submission of valid medical certificates from a registered medical practitioner or documented participation in university-approved events.",
            "1.3 Detention Rules: Students with attendance strictly below 65% in any course, or those whose condonation request is rejected, shall be detained in that course. Detained students are barred from writing the end-semester examination and must re-register for the course in the subsequent offering.",
        ],
    ),
    (
        "Section 2: Internal Assessment & Minimum Marks",
        [
            "2.1 Continuous Internal Evaluation (CIE): Internal assessment for each theory course comprises two mid-semester examinations (Mid1 and Mid2, 30 marks each) and continuous assignments/quizzes (10 marks), totaling 70 marks, scaled as per curriculum.",
            "2.2 Minimum Internal Marks: A student must secure at least 40% of the maximum internal marks in a course to be declared eligible for passing the continuous internal evaluation component. Students scoring below 40% are flagged for academic intervention.",
            "2.3 Improvement & Remedial Support: Faculty advisors must schedule mandatory remedial sessions and weekly progress reviews for students flagged for low internal marks or low attendance.",
        ],
    ),
    (
        "Section 3: Credit Requirements & Promotion",
        [
            "3.1 Semester Credit Load: A typical B.Tech CSE semester carries 20 to 24 credits. Students must earn a minimum of 160 credits over 8 semesters to qualify for the award of the degree.",
            "3.2 Year-to-Year Promotion: To be promoted from the second year to the third year, a student must have cleared all first-year backlog courses and earned at least 50% of the total credits up to the fourth semester.",
            "3.3 Academic Probation: Students with a CGPA below 5.0 at the end of an academic year are placed on academic probation and assigned a faculty mentor.",
        ],
    ),
    (
        "Section 4: Grading Scale & Academic Integrity",
        [
            "4.1 Grading Scale: The university follows a 10-point relative/absolute grading scale: O (90-100%, 10 points), A+ (80-89%, 9 points), A (70-79%, 8 points), B+ (60-69%, 7 points), B (50-59%, 6 points), C (40-49%, 5 points), and F (Below 40%, 0 points - Fail).",
            "4.2 Passing Criteria: A student must obtain a minimum of 40% in the end-semester examination and 40% overall (internal + external combined) to pass a course.",
            "4.3 Academic Integrity: Plagiarism, impersonation, or malpractice in internal assessments or examinations results in immediate cancellation of the assessment and disciplinary action by the Examination Committee.",
        ],
    ),
]


def main() -> None:
    docs_dir = Path(__file__).resolve().parent.parent.parent / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    output_path = docs_dir / "sample_policy.pdf"

    doc = SimpleDocTemplate(str(output_path), pagesize=letter)
    styles = getSampleStyleSheet()
    story = []

    for idx, (title, paragraphs) in enumerate(PAGES_CONTENT):
        story.append(Paragraph(f"<b>{title}</b>", styles["Heading1"]))
        story.append(Spacer(1, 12))
        for p in paragraphs:
            story.append(Paragraph(p, styles["BodyText"]))
            story.append(Spacer(1, 10))
        if idx < len(PAGES_CONTENT) - 1:
            story.append(PageBreak())

    doc.build(story)
    print(f"Generated {output_path}")


if __name__ == "__main__":
    main()
