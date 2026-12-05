import argparse
import json
from pathlib import Path

import httpx


def login(client: httpx.Client, base_url: str, email: str, password: str) -> str:
    resp = client.post(
        f"{base_url}/auth/login",
        json={"email": email, "password": password},
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run RRR AI demo questions against /chat")
    parser.add_argument(
        "--base-url",
        default="http://localhost:8000/api/v1",
        help="Backend API base URL",
    )
    parser.add_argument(
        "--password",
        default="Demo@1234",
        help="Demo account password",
    )
    args = parser.parse_args()

    questions_path = (
        Path(__file__).resolve().parent.parent.parent / "docs" / "demo_questions.json"
    )
    questions = json.loads(questions_path.read_text(encoding="utf-8"))

    tokens: dict[str, str] = {}
    passed = 0

    with httpx.Client(timeout=45.0) as client:
        for item in questions:
            email = item["email"]
            if email not in tokens:
                tokens[email] = login(client, args.base_url, email, args.password)

            resp = client.post(
                f"{args.base_url}/chat",
                headers={"Authorization": f"Bearer {tokens[email]}"},
                json={"message": item["question"]},
            )
            if resp.status_code != 200:
                print(f"{item['id']} | FAIL | HTTP {resp.status_code}")
                continue

            data = resp.json()
            agent = data.get("agent_used")
            answer = data.get("answer", "")
            citations = data.get("citations", [])

            ok_agent = agent == item["expected_agent"]
            ok_kw = all(
                kw.lower() in answer.lower() for kw in item.get("expected_keywords", [])
            )
            ok_cit = (not item.get("require_citation")) or len(citations) > 0

            is_pass = ok_agent and ok_kw and ok_cit
            if is_pass:
                passed += 1

            status_str = "PASS" if is_pass else "FAIL"
            short_ans = answer.replace("\n", " ")[:60]
            print(f"{item['id']} | {agent} | {status_str} | {short_ans}")

    print(f"\nSummary: {passed}/{len(questions)} passed.")
    return 0 if passed == len(questions) else 1


if __name__ == "__main__":
    raise SystemExit(main())
