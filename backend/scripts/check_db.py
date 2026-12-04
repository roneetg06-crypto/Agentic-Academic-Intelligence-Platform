import sys
from pathlib import Path

from sqlalchemy import text

# Ensure backend/ is on sys.path when running as `python scripts/check_db.py`
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from api.core.database import engine  # noqa: E402


def main() -> int:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            print("PASS: Connected to Postgres (SELECT 1 succeeded).")

            row = conn.execute(
                text("SELECT extname FROM pg_extension WHERE extname = 'vector'")
            ).fetchone()
            if row:
                print("PASS: pgvector extension ('vector') is installed.")
            else:
                print(
                    "FAIL: pgvector extension ('vector') is NOT installed. "
                    "Run scripts/enable_pgvector.sql in the Supabase SQL Editor."
                )
                return 1
    except Exception as exc:
        print(f"FAIL: Database check failed: {exc}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
