import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from api.core.database import SessionLocal  # noqa: E402
from api.services.ingestion import ingest_pdf  # noqa: E402


def main() -> int:
    if len(sys.argv) < 3:
        print('Usage: python scripts/ingest_pdf.py <pdf_path> "<document_name>"')
        return 1

    pdf_path = Path(sys.argv[1])
    document_name = sys.argv[2]

    if not pdf_path.exists():
        print(f"Error: File not found: {pdf_path}")
        return 1

    with SessionLocal() as db:
        result = ingest_pdf(db, pdf_path, document_name)
    print(
        f"Ingested '{document_name}': {result['pages']} pages, {result['chunks']} chunks."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
