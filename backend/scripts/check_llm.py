import sys
from pathlib import Path

import httpx

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from agents.llm_client import GroqClient, _normalize_groq_base_url  # noqa: E402
from agents.schemas import InterventionPlan  # noqa: E402
from api.core.config import get_settings  # noqa: E402


def main() -> int:
    s = get_settings()
    base_url = _normalize_groq_base_url(s.GROQ_BASE_URL)
    masked_key = f"{s.GROQ_API_KEY[:6]}...{s.GROQ_API_KEY[-4:]}" if len(s.GROQ_API_KEY) > 10 else "***"
    print(f"Config: base_url={base_url}, model={s.GROQ_MODEL}, key={masked_key}")

    try:
        resp = httpx.get(
            f"{base_url}/openai/v1/models",
            headers={"Authorization": f"Bearer {s.GROQ_API_KEY}"},
            timeout=10.0,
        )
        resp.raise_for_status()
        models = sorted(m["id"] for m in resp.json().get("data", []))
        print(f"PASS: Listed {len(models)} models. Active model in list: {s.GROQ_MODEL in models}")
    except Exception as exc:
        print(f"FAIL: Could not list models: {exc}")
        return 1

    client = GroqClient()
    try:
        reply = client.chat([{"role": "user", "content": "Reply with OK"}], temperature=0.0)
        print(f"PASS: chat() succeeded ({reply[:30]!r})")
    except Exception as exc:
        print(f"FAIL: chat() failed: {exc}")
        return 1

    try:
        plan = client.structured_chat(
            [{"role": "user", "content": "Draft a brief plan for 60% attendance in CS301."}],
            response_model=InterventionPlan,
        )
        print(f"PASS: structured_chat() succeeded (target_attendance={plan.target_attendance})")
    except Exception as exc:
        print(f"FAIL: structured_chat() failed: {exc}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
