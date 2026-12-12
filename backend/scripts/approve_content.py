"""Migrator-only CLI to approve PR-reviewed catalog items with reviewer name, date, and SHA-256 content hash.

Usage:
    cd d:\\prepaiMVP\\backend
    d:\\prepaiMVP\\.venv\\Scripts\\python.exe scripts\\approve_content.py `
        --item-type question --slugs q_sql_where_and_or `
        --reviewer "Ujjwal Dwivedi" --date 2026-12-12
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from sqlalchemy import create_engine

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from app.domains.catalog.approval import ITEM_TABLE_MAP, approve_catalog_items


def main() -> None:
    parser = argparse.ArgumentParser(description="Migrator-only content approval CLI (DRAFT -> APPROVED).")
    parser.add_argument(
        "--item-type",
        required=True,
        choices=sorted(ITEM_TABLE_MAP),
        help="Catalog item table type.",
    )
    parser.add_argument(
        "--slugs",
        required=True,
        help="Comma-separated item slug(s) to approve.",
    )
    parser.add_argument(
        "--reviewer",
        required=True,
        help="Full name of the human reviewer approving these items.",
    )
    parser.add_argument(
        "--date",
        required=True,
        dest="review_date",
        help="Approval date in YYYY-MM-DD format.",
    )
    args = parser.parse_args()

    parsed_date = date.fromisoformat(args.review_date)
    slug_list = [s.strip() for s in args.slugs.split(",") if s.strip()]
    settings = get_settings()
    engine = create_engine(settings.migration_database_url, future=True)
    try:
        approved = approve_catalog_items(
            engine,
            item_type=args.item_type,
            slugs=slug_list,
            reviewer=args.reviewer,
            review_date=parsed_date,
        )
        for rec in approved:
            print(
                f"APPROVED [{rec['item_type']}] {rec['slug']} by {rec['approved_by']} "
                f"on {rec['approved_at']} (sha256={rec['content_sha256'][:12]}...)"
            )
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
