import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import httpx
import pytest
from groq import RateLimitError

from agents.llm_client import GroqClient, LLMValidationError
from agents.schemas import InterventionPlan


def _make_completion_response(content: str) -> SimpleNamespace:
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
        usage=SimpleNamespace(prompt_tokens=10, completion_tokens=20, total_tokens=30),
    )


def test_chat_retries_on_rate_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    client = GroqClient(api_key="test-key", model="llama-3.3-70b-versatile")
    req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    resp = httpx.Response(429, request=req)
    rate_limit_exc = RateLimitError("rate limited", response=resp, body=None)

    mock_create = MagicMock(
        side_effect=[
            rate_limit_exc,
            rate_limit_exc,
            _make_completion_response("ok after retry"),
        ]
    )
    monkeypatch.setattr(client._client.chat.completions, "create", mock_create)

    result = client.chat([{"role": "user", "content": "hello"}])
    assert result == "ok after retry"
    assert mock_create.call_count == 3


def test_structured_chat_repairs_invalid_json(monkeypatch: pytest.MonkeyPatch) -> None:
    client = GroqClient(api_key="test-key", model="llama-3.3-70b-versatile")
    invalid_payload = json.dumps({"summary": "Missing required fields"})
    valid_payload = json.dumps(
        {
            "summary": "Student has low attendance in CS301.",
            "risk_factors": ["Attendance at 62% in CS301"],
            "weekly_actions": ["Attend all CS301 lectures this week"],
            "target_attendance": 75.0,
            "target_marks": 45.0,
            "faculty_note": "Schedule a 1-on-1 check-in.",
        }
    )

    mock_create = MagicMock(
        side_effect=[
            _make_completion_response(invalid_payload),
            _make_completion_response(valid_payload),
        ]
    )
    monkeypatch.setattr(client._client.chat.completions, "create", mock_create)

    plan = client.structured_chat(
        [{"role": "user", "content": "Generate plan"}],
        response_model=InterventionPlan,
    )
    assert isinstance(plan, InterventionPlan)
    assert plan.target_attendance == 75.0
    assert mock_create.call_count == 2


def test_structured_chat_raises_validation_error_after_repair(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = GroqClient(api_key="test-key", model="llama-3.3-70b-versatile")
    invalid_payload = json.dumps({"summary": "Still invalid"})

    mock_create = MagicMock(
        side_effect=[
            _make_completion_response(invalid_payload),
            _make_completion_response(invalid_payload),
        ]
    )
    monkeypatch.setattr(client._client.chat.completions, "create", mock_create)

    with pytest.raises(LLMValidationError):
        client.structured_chat(
            [{"role": "user", "content": "Generate plan"}],
            response_model=InterventionPlan,
        )


@pytest.mark.live
def test_live_groq_structured_chat() -> None:
    client = GroqClient()
    plan = client.structured_chat(
        [
            {
                "role": "user",
                "content": (
                    "Create a brief intervention plan for a 5th semester CSE student "
                    "with 60% attendance in DBMS."
                ),
            }
        ],
        response_model=InterventionPlan,
    )
    assert isinstance(plan, InterventionPlan)
    assert len(plan.weekly_actions) > 0
