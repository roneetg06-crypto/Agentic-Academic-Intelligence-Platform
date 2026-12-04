from typing import Any

from pydantic import BaseModel, Field, field_validator


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)

    @field_validator("message", mode="before")
    @classmethod
    def strip_message(cls, v: Any) -> str:
        if isinstance(v, str):
            return v.strip()
        return v


class ChatResponse(BaseModel):
    answer: str
    agent_used: str | None = None
    citations: list[dict[str, Any]] = []
    data: dict[str, Any] | None = None
    intervention_id: str | None = None
    trace_id: str
