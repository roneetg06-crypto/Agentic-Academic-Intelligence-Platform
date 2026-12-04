from typing import Any, TypedDict


class RouterState(TypedDict):
    question: str
    user_id: str
    role: str
    decision: dict[str, Any] | None
    agent_used: str | None
    answer: str | None
    citations: list[dict[str, Any]] | None
    data: dict[str, Any] | None
    intervention_id: str | None
    error: str | None
    trace: list[str]
