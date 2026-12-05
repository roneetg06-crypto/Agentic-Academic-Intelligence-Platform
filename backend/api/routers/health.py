from fastapi import APIRouter, Depends, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from api.core.database import get_db

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check(request: Request, db: Session = Depends(get_db)) -> dict[str, str | None]:
    """Check API, database, and LLM connectivity."""
    db_status = "up"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "down"
    llm_status = getattr(request.app.state, "llm_status", "unknown")
    llm_error = getattr(request.app.state, "llm_error", None)
    return {"status": "ok", "db": db_status, "llm": llm_status, "llm_error": llm_error}
