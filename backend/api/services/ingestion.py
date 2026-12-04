import re
import uuid
from pathlib import Path

from pypdf import PdfReader
from sqlalchemy import delete, insert
from sqlalchemy.orm import Session

from api.models.policy_chunk import PolicyChunk
from api.services.embeddings import embed_texts

EMBED_BATCH_SIZE = 32


def extract_pages(pdf_path: str | Path) -> list[tuple[int, str]]:
    """Extract non-empty, whitespace-cleaned (page_number, text) pairs from a PDF."""
    reader = PdfReader(str(pdf_path))
    pages: list[tuple[int, str]] = []
    for idx, page in enumerate(reader.pages, start=1):
        raw = page.extract_text() or ""
        cleaned = re.sub(r"[ \t]+", " ", raw)
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
        if cleaned:
            pages.append((idx, cleaned))
    return pages


def chunk_page(text: str, size: int = 800, overlap: int = 150) -> list[str]:
    """Split page text into overlapping chunks, preferring paragraph/sentence boundaries."""
    if not text:
        return []
    if len(text) <= size:
        return [text]

    chunks: list[str] = []
    start = 0
    n = len(text)

    while start < n:
        end = min(start + size, n)
        if end < n:
            # Prefer paragraph boundary, then sentence boundary, then space
            split_at = text.rfind("\n\n", start + size // 2, end)
            if split_at == -1:
                split_at = max(
                    text.rfind(". ", start + size // 2, end),
                    text.rfind("? ", start + size // 2, end),
                    text.rfind("! ", start + size // 2, end),
                )
                if split_at != -1:
                    split_at += 1
            if split_at == -1:
                split_at = text.rfind(" ", start + size // 2, end)
            if split_at != -1 and split_at > start:
                end = split_at

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end >= n:
            break
        start = max(end - overlap, start + 1)

    return chunks


def ingest_pdf(
    db: Session,
    pdf_path: str | Path,
    document_name: str,
) -> dict[str, int]:
    """Extract, chunk, embed, and bulk-insert PDF policy chunks (re-ingest safe)."""
    pages = extract_pages(pdf_path)

    chunk_records: list[dict] = []
    for page_number, page_text in pages:
        for chunk_idx, chunk_text in enumerate(chunk_page(page_text)):
            chunk_records.append(
                {
                    "id": uuid.uuid4(),
                    "document_name": document_name,
                    "page_number": page_number,
                    "chunk_index": chunk_idx,
                    "content": chunk_text,
                }
            )

    # Delete existing chunks for this document_name
    db.execute(delete(PolicyChunk).where(PolicyChunk.document_name == document_name))

    # Embed in batches of 32 and bulk-insert
    for i in range(0, len(chunk_records), EMBED_BATCH_SIZE):
        batch = chunk_records[i : i + EMBED_BATCH_SIZE]
        vectors = embed_texts([c["content"] for c in batch])
        for rec, vec in zip(batch, vectors):
            rec["embedding"] = vec
        db.execute(insert(PolicyChunk), batch)

    db.commit()
    return {"pages": len(pages), "chunks": len(chunk_records)}
