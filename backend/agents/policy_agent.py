import re

from pydantic import BaseModel
from sqlalchemy.orm import Session

from agents.llm_client import GroqClient
from agents.prompts.policy_prompt import POLICY_SYSTEM_PROMPT
from agents.tools.policy_tools import (
    format_citations,
    format_context,
    retrieve_policy_documents,
)

NOT_FOUND_TEXT = "Not found in official policy."


class Citation(BaseModel):
    document_name: str
    page_number: int


class PolicyAnswer(BaseModel):
    answer: str
    citations: list[Citation]
    grounded: bool


class PolicyAgent:
    """Agent 2: Policy & Syllabus RAG Agent."""

    def __init__(self, llm_client: GroqClient | None = None) -> None:
        self._llm = llm_client or GroqClient()

    def answer(self, db: Session, question: str) -> PolicyAnswer:
        results = retrieve_policy_documents(db, question)
        if not results:
            return PolicyAnswer(
                answer=NOT_FOUND_TEXT,
                citations=[],
                grounded=False,
            )

        context = format_context(results)
        messages = [
            {"role": "system", "content": POLICY_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Context:\n{context}\n\nQuestion: {question.strip()}",
            },
        ]

        raw_answer = self._llm.chat(messages=messages, temperature=0.0).strip()
        raw_answer = re.sub(r"[\s\u00a0\u202f]+%", "%", raw_answer)
        if raw_answer == NOT_FOUND_TEXT:
            return PolicyAnswer(
                answer=NOT_FOUND_TEXT,
                citations=[],
                grounded=False,
            )

        valid_pairs = {(r["document_name"], int(r["page_number"])) for r in results}
        cited_matches = re.findall(r"\[([^,\]]+),\s*p\.(\d+)\]", raw_answer)

        filtered_citations: list[Citation] = []
        seen: set[tuple[str, int]] = set()
        for doc_name, page_str in cited_matches:
            pair = (doc_name.strip(), int(page_str))
            if pair in valid_pairs and pair not in seen:
                seen.add(pair)
                filtered_citations.append(
                    Citation(document_name=pair[0], page_number=pair[1])
                )

        if not filtered_citations:
            filtered_citations = [
                Citation(**c) for c in format_citations(results)
            ]

        return PolicyAnswer(
            answer=raw_answer,
            citations=filtered_citations,
            grounded=True,
        )
