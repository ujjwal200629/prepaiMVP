"""Manual link-check script for curated resource URLs (never run in automated offline pytest).

Usage:
    cd d:\\prepaiMVP\\backend
    d:\\prepaiMVP\\.venv\\Scripts\\python.exe scripts\\verify_resource_links.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx

BACKEND_DIR = Path(__file__).resolve().parents[1]
SEED_PATH = BACKEND_DIR / "content_seeds" / "data_analyst" / "curated_resources_v1.json"


def main() -> None:
    resources = json.loads(SEED_PATH.read_text(encoding="utf-8"))
    failures: list[str] = []
    with httpx.Client(
        follow_redirects=True,
        timeout=10.0,
        headers={"User-Agent": "PrepAI-CatalogLinkChecker/0.1 (+https://localhost)"},
    ) as client:
        for res in resources:
            url = res["url"]
            try:
                r = client.head(url)
                if r.status_code in (403, 405):
                    with client.stream("GET", url) as g:
                        code = g.status_code
                else:
                    code = r.status_code
                ok = 200 <= code < 400
                status_tag = "OK" if ok else f"FAIL({code})"
                print(f"[{status_tag}] {res['slug']} -> {url}")
                if not ok:
                    failures.append(f"{res['slug']}: HTTP {code} ({url})")
            except Exception as exc:
                print(f"[ERROR] {res['slug']} -> {url} ({exc})")
                failures.append(f"{res['slug']}: {exc}")

    if failures:
        print("\nBroken or unreachable links:")
        for f in failures:
            print(f"  - {f}")
        sys.exit(1)
    print(f"\nAll {len(resources)} curated links verified reachable.")


if __name__ == "__main__":
    main()
