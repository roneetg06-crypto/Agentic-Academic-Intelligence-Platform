import pytest

from agents.tools.policy_tools import (
    format_citations,
    format_context,
    retrieve_policy_documents,
)
from api.core.database import SessionLocal
from api.services.ingestion import chunk_page


def test_format_context_and_citations() -> None:
    sample = [
        {
            "document_name": "Academic Handbook 2025",
            "page_number": 2,
            "chunk_index": 0,
            "content": "Minimum attendance is 75%.",
            "score": 0.85,
        },
        {
            "document_name": "Academic Handbook 2025",
            "page_number": 2,
            "chunk_index": 1,
            "content": "Condonation up to 65%.",
            "score": 0.72,
        },
        {
            "document_name": "Exam Rules",
            "page_number": 4,
            "chunk_index": 0,
            "content": "40% minimum internal marks.",
            "score": 0.65,
        },
    ]
    ctx = format_context(sample)
    assert "[1] (Academic Handbook 2025, p.2) Minimum attendance is 75%." in ctx
    assert "[3] (Exam Rules, p.4) 40% minimum internal marks." in ctx

    citations = format_citations(sample)
    assert citations == [
        {"document_name": "Academic Handbook 2025", "page_number": 2},
        {"document_name": "Exam Rules", "page_number": 4},
    ]


def test_chunk_page_splits_long_text() -> None:
    text = ("Attendance must be 75%. " * 50).strip()
    chunks = chunk_page(text, size=200, overlap=40)
    assert len(chunks) > 1
    assert chunk_page("") == []


@pytest.mark.live
def test_retrieve_policy_documents_live() -> None:
    with SessionLocal() as db:
        results = retrieve_policy_documents(db, "minimum attendance for exam")
        assert len(results) > 0
        assert any("75%" in r["content"] for r in results)

        gibberish = retrieve_policy_documents(db, "zxqvbnm plokijuhygtf rdxcv")
        assert gibberish == []
