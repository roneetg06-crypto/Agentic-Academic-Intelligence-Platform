import pytest


@pytest.mark.parametrize(
    ("method", "path", "role", "expected_statuses"),
    [
        ("GET", "/api/v1/students/me", "ANON", (401, 403)),
        ("GET", "/api/v1/students/me", "STUDENT", (200,)),
        ("GET", "/api/v1/students/me", "FACULTY", (403,)),
        ("GET", "/api/v1/students/me", "HOD", (403,)),
        ("GET", "/api/v1/dashboard/hod-overview", "ANON", (401, 403)),
        ("GET", "/api/v1/dashboard/hod-overview", "STUDENT", (403,)),
        ("GET", "/api/v1/dashboard/hod-overview", "FACULTY", (403,)),
        ("GET", "/api/v1/dashboard/hod-overview", "HOD", (200,)),
        ("GET", "/api/v1/audit-logs", "ANON", (401, 403)),
        ("GET", "/api/v1/audit-logs", "STUDENT", (403,)),
        ("GET", "/api/v1/audit-logs", "FACULTY", (403,)),
        ("GET", "/api/v1/audit-logs", "HOD", (200,)),
        ("GET", "/api/v1/interventions", "ANON", (401, 403)),
        ("GET", "/api/v1/interventions", "STUDENT", (403,)),
        ("GET", "/api/v1/interventions", "FACULTY", (200,)),
        ("GET", "/api/v1/interventions", "HOD", (200,)),
        ("GET", "/api/v1/subjects", "ANON", (401, 403)),
        ("GET", "/api/v1/subjects", "STUDENT", (200,)),
        ("GET", "/api/v1/subjects", "FACULTY", (200,)),
        ("GET", "/api/v1/subjects", "HOD", (200,)),
    ],
)
def test_rbac_endpoint_matrix(
    client,
    student_token: str,
    faculty_token: str,
    hod_token: str,
    method: str,
    path: str,
    role: str,
    expected_statuses: tuple[int, ...],
) -> None:
    tokens = {
        "STUDENT": student_token,
        "FACULTY": faculty_token,
        "HOD": hod_token,
    }
    headers = (
        {"Authorization": f"Bearer {tokens[role]}"} if role in tokens else {}
    )
    resp = client.request(method, path, headers=headers)
    assert resp.status_code in expected_statuses
