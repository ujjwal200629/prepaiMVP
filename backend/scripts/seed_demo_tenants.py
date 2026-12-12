"""Idempotent local synthetic seed for 2 demo university tenants (alpha-uni, beta-uni).

Runs via prepai_migrator ONLY and refuses to execute when APP_ENV == 'production'.
"""

from __future__ import annotations

import argparse
import getpass
import os
import sys
import uuid
from pathlib import Path

from sqlalchemy import create_engine, text

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import set_tenant_context


DEMO_TENANTS: tuple[tuple[str, str, list[str], tuple[tuple[str, str, str], ...]], ...] = (
    (
        "alpha-uni",
        "Alpha Institute of Technology (Demo)",
        ["alpha.edu.in"],
        (
            ("student@alpha.edu.in", "Aarav Sharma", "student"),
            ("staff@alpha.edu.in", "Meera Nair", "university_staff"),
            ("tpo@alpha.edu.in", "Rajesh Verma", "university_admin"),
        ),
    ),
    (
        "beta-uni",
        "Beta Engineering University (Demo)",
        ["beta.edu.in"],
        (
            ("student@beta.edu.in", "Diya Patel", "student"),
            ("tpo@beta.edu.in", "Kiran Rao", "university_admin"),
        ),
    ),
)


def seed_demo_tenants(
    *,
    migration_database_url: str,
    demo_password: str,
    tenants_spec: tuple[tuple[str, str, list[str], tuple[tuple[str, str, str], ...]], ...] = DEMO_TENANTS,
) -> dict[str, list[str]]:
    """Seed two synthetic university tenants and verified demo accounts under migrator."""
    if len(demo_password) < 12:
        raise ValueError("Demo password must be at least 12 characters.")

    engine = create_engine(migration_database_url, future=True)
    pw_hash = hash_password(demo_password)
    created: dict[str, list[str]] = {}

    try:
        with engine.begin() as conn:
            for slug, name, domains, users in tenants_spec:
                row = conn.execute(
                    text("SELECT id FROM tenants WHERE slug = :slug"),
                    {"slug": slug},
                ).first()
                if row:
                    tenant_id = row[0]
                    conn.execute(
                        text("UPDATE tenants SET allowed_domains = :domains WHERE id = :id"),
                        {"domains": domains, "id": str(tenant_id)},
                    )
                else:
                    tenant_id = uuid.uuid4()
                    conn.execute(
                        text(
                            "INSERT INTO tenants (id, slug, name, allowed_domains) "
                            "VALUES (:id, :slug, :name, :domains)"
                        ),
                        {"id": str(tenant_id), "slug": slug, "name": name, "domains": domains},
                    )

                set_tenant_context(conn, tenant_id)
                tenant_users: list[str] = []
                for email, full_name, role in users:
                    existing_user = conn.execute(
                        text("SELECT id FROM users WHERE lower(email) = :email AND deleted_at IS NULL"),
                        {"email": email.lower()},
                    ).first()
                    if existing_user:
                        tenant_users.append(f"{email} ({role}, existing)")
                        continue
                    uid = uuid.uuid4()
                    conn.execute(
                        text(
                            "INSERT INTO users (id, tenant_id, email, full_name, password_hash, is_email_verified) "
                            "VALUES (:id, :tid, :email, :name, :pw, true)"
                        ),
                        {
                            "id": str(uid),
                            "tid": str(tenant_id),
                            "email": email,
                            "name": full_name,
                            "pw": pw_hash,
                        },
                    )
                    conn.execute(
                        text(
                            "INSERT INTO memberships (id, tenant_id, user_id, role, is_active) "
                            "VALUES (:id, :tid, :uid, :role, true)"
                        ),
                        {"id": str(uuid.uuid4()), "tid": str(tenant_id), "uid": str(uid), "role": role},
                    )
                    tenant_users.append(f"{email} ({role}, created)")
                created[slug] = tenant_users
    finally:
        engine.dispose()

    return created


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed two synthetic demo university tenants.")
    parser.add_argument("--demo-password", default=os.environ.get("PREPAI_DEMO_PASSWORD", ""))
    args = parser.parse_args()

    settings = get_settings()
    if settings.app_env == "production":
        raise SystemExit("Refusing to run demo seed script in production.")

    pw = args.demo_password or getpass.getpass("Enter synthetic demo password (>=12 chars): ")
    summary = seed_demo_tenants(migration_database_url=settings.migration_database_url, demo_password=pw)
    for slug, entries in summary.items():
        print(f"Tenant '{slug}': {', '.join(entries)}")


if __name__ == "__main__":
    main()
