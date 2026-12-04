import asyncio
import logging
import time
import uuid
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from agents.router import run_router
from api.core.database import get_db
from api.core.deps import get_current_user
from api.models.user import User
from api.schemas.chat import ChatRequest, ChatResponse
from api.services.audit import get_client_ip, log_action

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])

RATE_LIMIT_MAX = 20
RATE_LIMIT_WINDOW_SEC = 60.0
_rate_buckets: dict[str, deque[float]] = defaultdict(deque)


def _check_rate_limit(user_id: uuid.UUID) -> None:
    now = time.monotonic()
    bucket = _rate_buckets[str(user_id)]
    while bucket and (now - bucket[0]) > RATE_LIMIT_WINDOW_SEC:
        bucket.popleft()
    if len(bucket) >= RATE_LIMIT_MAX:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again later.",
        )
    bucket.append(now)


@router.post("", response_model=ChatResponse)
async def chat(
    payload: ChatRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatResponse:
    """Unified AI chat endpoint routed through the LangGraph supervisor."""
    _check_rate_limit(current_user.id)
    trace_id = str(uuid.uuid4())
    ip = get_client_ip(request)
    start = time.perf_counter()

    auth_header = request.headers.get("authorization", "")
    access_token = (
        auth_header.split(" ", 1)[1].strip()
        if auth_header.lower().startswith("bearer ")
        else None
    )

    try:
        state = await asyncio.wait_for(
            asyncio.to_thread(
                run_router,
                db,
                current_user,
                payload.message,
                None,
                access_token,
            ),
            timeout=45.0,
        )
    except asyncio.TimeoutError:
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.error("Chat request timed out (trace_id=%s)", trace_id)
        log_action(
            db=db,
            user_id=current_user.id,
            action="CHAT_REQUEST",
            resource="chat",
            details={
                "agent_used": None,
                "message_length": len(payload.message),
                "latency_ms": latency_ms,
                "status": "error",
            },
            ip_address=ip,
        )
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Request timed out",
        )
    except Exception:
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.exception("Unhandled error in /chat (trace_id=%s)", trace_id)
        log_action(
            db=db,
            user_id=current_user.id,
            action="CHAT_REQUEST",
            resource="chat",
            details={
                "agent_used": None,
                "message_length": len(payload.message),
                "latency_ms": latency_ms,
                "status": "error",
            },
            ip_address=ip,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Something went wrong",
        )

    latency_ms = round((time.perf_counter() - start) * 1000, 2)
    agent_used = state.get("agent_used")
    has_error = bool(state.get("error"))
    log_action(
        db=db,
        user_id=current_user.id,
        action="CHAT_REQUEST",
        resource="chat",
        details={
            "agent_used": agent_used,
            "message_length": len(payload.message),
            "latency_ms": latency_ms,
            "status": "error" if has_error else "success",
        },
        ip_address=ip,
    )

    return ChatResponse(
        answer=state.get("answer") or "",
        agent_used=agent_used,
        citations=state.get("citations") or [],
        data=state.get("data"),
        intervention_id=state.get("intervention_id"),
        trace_id=trace_id,
    )
