from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.models.policy_chunk import PolicyChunk
from api.services.embeddings import embed_query


def retrieve_policy_documents(
    db: Session,
    query: str,
    top_k: int = 5,
    min_score: float = 0.30,
) -> list[dict[str, Any]]:
    """Read-only pgvector cosine similarity search over policy_chunks."""
    cleaned_query = query.strip()[:500]
    if not cleaned_query:
        return []

    q_vec = embed_query(cleaned_query)
    distance_expr = PolicyChunk.embedding.cosine_distance(q_vec).label("distance")

    stmt = (
        select(
            PolicyChunk.document_name,
            PolicyChunk.page_number,
            PolicyChunk.chunk_index,
            PolicyChunk.content,
            distance_expr,
        )
        .order_by(distance_expr)
        .limit(top_k)
    )

    rows = db.execute(stmt).all()
    results: list[dict[str, Any]] = []
    for row in rows:
        score = round(1.0 - float(row.distance), 4)
        if score >= min_score:
            results.append(
                {
                    "document_name": row.document_name,
                    "page_number": row.page_number,
                    "chunk_index": row.chunk_index,
                    "content": row.content,
                    "score": score,
                }
            )
    return results


def format_context(results: list[dict[str, Any]]) -> str:
    """Format retrieved policy chunks as numbered context for LLM prompts."""
    lines = [
        f"[{idx}] ({item['document_name']}, p.{item['page_number']}) {item['content']}"
        for idx, item in enumerate(results, start=1)
    ]
    return "\n\n".join(lines)


def format_citations(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return deduplicated {document_name, page_number} citations in order."""
    seen: set[tuple[str, int]] = set()
    citations: list[dict[str, Any]] = []
    for item in results:
        key = (item["document_name"], item["page_number"])
        if key not in seen:
            seen.add(key)
            citations.append(
                {
                    "document_name": item["document_name"],
                    "page_number": item["page_number"],
                }
            )
    return citations
