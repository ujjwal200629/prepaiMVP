"""Load and verify PR-reviewed Data Analyst DRAFT/APPROVED catalog seeds via prepai_migrator.

Usage:
    cd d:\\prepaiMVP\\backend
    d:\\prepaiMVP\\.venv\\Scripts\\python.exe scripts\\seed_catalog.py
"""

from __future__ import annotations

import sys
from pathlib import Path

from sqlalchemy import create_engine

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from app.domains.catalog.loader import sync_catalog_to_db


def main() -> None:
    settings = get_settings()
    seed_dir = BACKEND_DIR / "content_seeds" / "data_analyst"
    engine = create_engine(settings.migration_database_url, future=True)
    try:
        counts = sync_catalog_to_db(engine, seed_dir=seed_dir, verify_postgres=True)
        print(
            f"Catalog synced cleanly: {counts['skills']} skills, "
            f"{counts['questions']} questions (SQLite+PG SQL verified), "
            f"{counts['check_items']} Stage 2 check items, "
            f"{counts['resources']} curated resources."
        )
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
