"""Docker Compose post-migration & synthetic demo cohort helper.

Runs ONLY under the privileged one-shot ``migrate`` service (``prepai_migrator``).
Never prints generated database credentials; ephemeral demo account password
is printed ONLY to stdout for the interactive launcher window when seeding.
"""

from __future__ import annotations

import argparse
import secrets
import sys
from pathlib import Path

from sqlalchemy import create_engine, text

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from scripts.seed_catalog import sync_catalog_to_db
from scripts.seed_synthetic_cohort import (
    DEMO_TENANT_SLUG,
    delete_synthetic_cohort,
    seed_synthetic_cohort,
)

# Unambiguous copy-safe ASCII set for temporary demo passwords (no shell metacharacters).
_PW_ALPHABET = "abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789@#%-_"


def _generate_ephemeral_password(length: int = 16) -> str:
    return "".join(secrets.choice(_PW_ALPHABET) for _ in range(length))


def _post_migrate(migration_database_url: str) -> None:
    engine = create_engine(migration_database_url, future=True)
    try:
        counts = sync_catalog_to_db(
            engine,
            seed_dir=BACKEND_DIR / "content_seeds" / "data_analyst",
            verify_postgres=True,
        )
        with engine.begin() as conn:
            # Allow long-running runtime role (`prepai_app`) to verify Alembic
            # head currency read-only during development startup without holding
            # migrator credentials.
            conn.execute(text("GRANT SELECT ON TABLE alembic_version TO prepai_app"))
    finally:
        engine.dispose()

    print(
        "[docker-migrate] Catalog synced and alembic_version read grant applied: "
        + ", ".join(f"{k}={v}" for k, v in counts.items())
    )


def _seed_demo(*, app_env: str, migration_database_url: str, if_missing: bool) -> None:
    if app_env != "development":
        raise SystemExit(
            f"[docker-seed] Refusing synthetic demo cohort outside APP_ENV=development (got {app_env!r})."
        )

    if if_missing:
        engine = create_engine(migration_database_url, future=True)
        try:
            with engine.connect() as conn:
                existing = conn.execute(
                    text("SELECT 1 FROM tenants WHERE slug = :slug"),
                    {"slug": DEMO_TENANT_SLUG},
                ).fetchone()
        finally:
            engine.dispose()
        if existing is not None:
            print(
                "[docker-seed] Synthetic demo cohort already active; keeping current session credentials."
            )
            return

    demo_password = _generate_ephemeral_password(16)
    delete_synthetic_cohort(
        app_env=app_env,
        migration_database_url=migration_database_url,
    )
    summary = seed_synthetic_cohort(
        app_env=app_env,
        migration_database_url=migration_database_url,
        demo_password=demo_password,
    )

    print("")
    print("==========================================================================")
    print("  SYNTHETIC DEMO LOGIN CREDENTIALS (THIS SESSION ONLY - NOT SAVED)")
    print("==========================================================================")
    print(f"  Institution slug : {summary['tenant_slug']}")
    print(f"  Demo Student     : {summary['sample_student_email']}")
    print(f"  University Admin : {summary['admin_email']}")
    print(f"  University Staff : {summary['staff_email']}")
    print(f"  Session Password : {demo_password}")
    print(
        f"  Cohort seeded    : {summary['students_created']} synthetic students "
        f"({summary['submitted_diagnostics']} diagnostics)"
    )
    print("==========================================================================")
    print("")


def main() -> None:
    parser = argparse.ArgumentParser(description="Docker Compose DB setup & demo seed helper.")
    parser.add_argument(
        "--post-migrate",
        action="store_true",
        help="Sync catalog seed data and grant read-only alembic_version SELECT to prepai_app.",
    )
    parser.add_argument(
        "--seed-demo",
        action="store_true",
        help="Seed synthetic demo cohort with a freshly generated ephemeral password.",
    )
    parser.add_argument(
        "--if-missing",
        action="store_true",
        help="Skip demo re-seed if demo-cohort-uni already exists.",
    )
    args = parser.parse_args()

    if not args.post_migrate and not args.seed_demo:
        parser.error("Specify --post-migrate and/or --seed-demo.")

    settings = get_settings()
    if args.post_migrate:
        _post_migrate(settings.migration_database_url)
    if args.seed_demo:
        _seed_demo(
            app_env=settings.app_env,
            migration_database_url=settings.migration_database_url,
            if_missing=args.if_missing,
        )


if __name__ == "__main__":
    main()
