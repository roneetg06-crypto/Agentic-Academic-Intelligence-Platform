import logging
import uuid
from typing import Any

from fastapi import Request
from sqlalchemy.orm import Session

from api.models.audit_log import AuditLog

logger = logging.getLogger(__name__)

REDACT_KEYS = {"password", "token", "api_key", "authorization"}


def _sanitize_details(details: dict[str, Any] | None) -> dict[str, Any] | None:
    if details is None:
        return None
    sanitized: dict[str, Any] = {}
    for key, value in details.items():
        if key.lower() in REDACT_KEYS:
            sanitized[key] = "[REDACTED]"
        elif isinstance(value, dict):
            sanitized[key] = _sanitize_details(value)
        else:
            sanitized[key] = value
    return sanitized


def get_client_ip(request: Request) -> str | None:
    """Extract client IP address, honoring X-Forwarded-For if present."""
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    if request.client:
        return request.client.host
    return None


def log_action(
    db: Session,
    user_id: uuid.UUID | None,
    action: str,
    resource: str,
    details: dict[str, Any] | None = None,
    ip_address: str | None = None,
) -> None:
    """Persist an audit log entry. Never raises on failure."""
    try:
        entry = AuditLog(
            user_id=user_id,
            action=action,
            resource=resource,
            details=_sanitize_details(details),
            ip_address=ip_address,
        )
        db.add(entry)
        db.commit()
    except Exception:
        logger.exception(
            "Failed to write audit log (action=%s, resource=%s)",
            action,
            resource,
        )
        try:
            db.rollback()
        except Exception:
            pass
