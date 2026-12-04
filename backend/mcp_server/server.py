import argparse
import uuid
from typing import Any

from fastmcp import FastMCP
from sqlalchemy.orm import Session

from agents.tools import academic_tools, policy_tools
from api.core.database import SessionLocal
from api.core.security import decode_token
from api.models.user import User
from api.services.audit import log_action

mcp = FastMCP("rrr-ai-academic-tools")


def _authenticate(db: Session, access_token: str, tool_name: str) -> User:
    try:
        payload = decode_token(access_token)
    except ValueError:
        log_action(
            db=db,
            user_id=None,
            action="MCP_AUTH_FAILED",
            resource=f"mcp/{tool_name}",
            details={"reason": "invalid_or_expired_token"},
        )
        raise ValueError("Invalid or expired access token")

    if payload.get("type") != "access":
        log_action(
            db=db,
            user_id=None,
            action="MCP_AUTH_FAILED",
            resource=f"mcp/{tool_name}",
            details={"reason": "invalid_token_type"},
        )
        raise ValueError("Invalid token type: access token required")

    sub = payload.get("sub")
    try:
        user_id = uuid.UUID(sub) if sub else None
    except ValueError:
        user_id = None

    if not user_id:
        log_action(
            db=db,
            user_id=None,
            action="MCP_AUTH_FAILED",
            resource=f"mcp/{tool_name}",
            details={"reason": "invalid_subject"},
        )
        raise ValueError("Invalid token subject")

    user = db.get(User, user_id)
    if not user or not user.is_active:
        log_action(
            db=db,
            user_id=user_id,
            action="MCP_AUTH_FAILED",
            resource=f"mcp/{tool_name}",
            details={"reason": "user_not_found_or_inactive"},
        )
        raise ValueError("User not found or inactive")

    return user


@mcp.tool()
def get_student_attendance(
    access_token: str,
    student_id: str | None = None,
    subject_code: str | None = None,
) -> dict[str, Any]:
    """Get per-subject and overall attendance summary for a student."""
    with SessionLocal() as db:
        user = _authenticate(db, access_token, "get_student_attendance")
        return academic_tools.get_student_attendance(
            db, user, student_id=student_id, subject_code=subject_code
        )


@mcp.tool()
def get_student_marks(
    access_token: str,
    student_id: str | None = None,
    subject_code: str | None = None,
) -> dict[str, Any]:
    """Get per-subject internal marks summary for a student."""
    with SessionLocal() as db:
        user = _authenticate(db, access_token, "get_student_marks")
        return academic_tools.get_student_marks(
            db, user, student_id=student_id, subject_code=subject_code
        )


@mcp.tool()
def retrieve_policy_documents(
    access_token: str,
    query: str,
    top_k: int = 5,
) -> dict[str, Any]:
    """Search official academic policy documents."""
    with SessionLocal() as db:
        _authenticate(db, access_token, "retrieve_policy_documents")
        results = policy_tools.retrieve_policy_documents(db, query, top_k=top_k)
        return {"results": results}


def main() -> None:
    parser = argparse.ArgumentParser(description="RRR AI FastMCP Server")
    parser.add_argument("--http", action="store_true", help="Run over HTTP transport")
    parser.add_argument("--port", type=int, default=8001, help="HTTP port (default 8001)")
    args = parser.parse_args()

    if args.http:
        mcp.run(transport="http", host="0.0.0.0", port=args.port)
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
