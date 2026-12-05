from datetime import datetime, timedelta, timezone

from jose import jwt

from api.core.config import get_settings
from api.core.security import create_access_token, create_refresh_token, hash_password
from api.models.user import User, UserRole


def test_register_rules(client, seeded_data) -> None:
    # HOD cannot be registered via public endpoint
    r_hod = client.post(
        "/api/v1/auth/register",
        json={
            "email": "newhod@rrr.edu",
            "password": "Password123",
            "full_name": "New HOD",
            "role": "HOD",
        },
    )
    assert r_hod.status_code == 422

    # Weak password rejected
    r_weak = client.post(
        "/api/v1/auth/register",
        json={
            "email": "weak@rrr.edu",
            "password": "short",
            "full_name": "Weak",
            "role": "STUDENT",
        },
    )
    assert r_weak.status_code == 422

    # Valid registration
    r_ok = client.post(
        "/api/v1/auth/register",
        json={
            "email": "fresh@rrr.edu",
            "password": "Password123",
            "full_name": "Fresh Student",
            "role": "STUDENT",
        },
    )
    assert r_ok.status_code == 201
    assert "password_hash" not in r_ok.json()

    # Duplicate email rejected
    r_dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": "fresh@rrr.edu",
            "password": "Password123",
            "full_name": "Dup",
            "role": "STUDENT",
        },
    )
    assert r_dup.status_code == 409


def test_login_success_and_generic_error(client, seeded_data) -> None:
    r_ok = client.post(
        "/api/v1/auth/login",
        json={"email": "stu1_test@rrr.edu", "password": "Demo@1234"},
    )
    assert r_ok.status_code == 200
    assert "access_token" in r_ok.json()
    assert "password_hash" not in r_ok.json()

    r_bad_pw = client.post(
        "/api/v1/auth/login",
        json={"email": "stu1_test@rrr.edu", "password": "WrongPassword"},
    )
    r_bad_email = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@rrr.edu", "password": "Demo@1234"},
    )
    assert r_bad_pw.status_code == 401
    assert r_bad_email.status_code == 401
    assert r_bad_pw.json()["detail"] == "Invalid credentials"
    assert r_bad_email.json()["detail"] == "Invalid credentials"


def test_inactive_user_blocked(client, db) -> None:
    inactive = User(
        email="inactive@rrr.edu",
        password_hash=hash_password("Demo@1234"),
        full_name="Inactive",
        role=UserRole.STUDENT,
        is_active=False,
    )
    db.add(inactive)
    db.commit()

    r = client.post(
        "/api/v1/auth/login",
        json={"email": "inactive@rrr.edu", "password": "Demo@1234"},
    )
    assert r.status_code == 403


def test_token_validation_rules(client, seeded_data) -> None:
    u = seeded_data["student_users"][0]
    settings = get_settings()

    # Expired token
    expired = jwt.encode(
        {
            "sub": str(u.id),
            "role": "STUDENT",
            "type": "access",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
        },
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )
    assert (
        client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"}
        ).status_code
        == 401
    )

    # Refresh token cannot be used as access token
    refresh_tok = create_refresh_token(str(u.id), "STUDENT")
    assert (
        client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {refresh_tok}"}
        ).status_code
        == 401
    )

    # Access token cannot be used on /refresh
    access_tok = create_access_token(str(u.id), "STUDENT")
    assert (
        client.post(
            "/api/v1/auth/refresh", json={"refresh_token": access_tok}
        ).status_code
        == 401
    )

    # Tampered token rejected
    assert (
        client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {access_tok}tampered"},
        ).status_code
        == 401
    )

    # Valid refresh token issues new tokens
    r_ref = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_tok})
    assert r_ref.status_code == 200
    assert "access_token" in r_ref.json()

    # Valid access token returns /me without password_hash
    r_me = client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {access_tok}"}
    )
    assert r_me.status_code == 200
    assert "password_hash" not in r_me.json()


def test_health_endpoint(client) -> None:
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["db"] == "up"
    assert "llm" in data
    assert "llm_error" in data
