"""Generate the Markdown content review pack for Data Analyst DRAFT skills, questions, check items, and resources.

Usage:
    cd d:\\prepaiMVP\\backend
    d:\\prepaiMVP\\.venv\\Scripts\\python.exe scripts\\export_content_review_pack.py
"""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.domains.catalog.approval import export_content_review_pack
from app.domains.catalog.loader import load_seed_bundle, validate_skill_dag


def main() -> None:
    seed_dir = BACKEND_DIR / "content_seeds" / "data_analyst"
    bundle = load_seed_bundle(seed_dir)
    validate_skill_dag(bundle["skills"])
    out = REPO_ROOT / "review" / "DATA_ANALYST_CONTENT_REVIEW_PACK.md"
    export_content_review_pack(seed_dir=seed_dir, output_path=out)
    print(
        f"Exported review pack -> {out} "
        f"({len(bundle['skills'])} skills, {len(bundle['questions'])} diagnostic questions, "
        f"{len(bundle['check_items'])} Stage 2 check items, {len(bundle['resources'])} resources)."
    )


if __name__ == "__main__":
    main()
