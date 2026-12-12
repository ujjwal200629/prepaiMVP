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


def seed_single_demo_student(
    *,
    app_env: str,
    migration_database_url: str,
    demo_password: str,
    tenant_slug: str = "demo-uni",
    student_email: str = "demo.student@demo.edu.in",
) -> dict[str, str]:
    """Create one verified & core-consented demo student account strictly in APP_ENV=development."""
    if app_env != "development":
        raise SystemExit(
            f"Refusing single demo student seed: APP_ENV must equal 'development' (got {app_env!r})."
        )
    if len(demo_password) < 12:
        raise ValueError("Demo student password must be at least 12 characters.")

    engine = create_engine(migration_database_url, future=True)
    pw_hash = hash_password(demo_password)
    domain = student_email.split("@", 1)[1].lower()
    created_status = "existing"

    try:
        with engine.begin() as conn:
            t_row = conn.execute(
                text("SELECT id FROM tenants WHERE slug = :slug"),
                {"slug": tenant_slug},
            ).first()
            if t_row:
                tenant_id = t_row[0]
            else:
                tenant_id = uuid.uuid4()
                conn.execute(
                    text(
                        "INSERT INTO tenants (id, slug, name, allowed_domains) "
                        "VALUES (:id, :slug, :name, :domains)"
                    ),
                    {
                        "id": str(tenant_id),
                        "slug": tenant_slug,
                        "name": "PrepAI Demo University (Dev Only)",
                        "domains": [domain],
                    },
                )

            set_tenant_context(conn, tenant_id)
            u_row = conn.execute(
                text("SELECT id FROM users WHERE lower(email) = :mail AND deleted_at IS NULL"),
                {"mail": student_email.lower()},
            ).first()
            if u_row:
                user_id = u_row[0]
            else:
                user_id = uuid.uuid4()
                conn.execute(
                    text(
                        "INSERT INTO users (id, tenant_id, email, full_name, password_hash, is_email_verified) "
                        "VALUES (:id, :tid, :mail, 'Demo Student', :pw, true)"
                    ),
                    {"id": str(user_id), "tid": str(tenant_id), "mail": student_email, "pw": pw_hash},
                )
                conn.execute(
                    text(
                        "INSERT INTO memberships (id, tenant_id, user_id, role, is_active) "
                        "VALUES (:id, :tid, :uid, 'student', true)"
                    ),
                    {"id": str(uuid.uuid4()), "tid": str(tenant_id), "uid": str(user_id)},
                )
                created_status = "created"

            # Grant core_analytics consent if not already active so demo student reaches dashboard cleanly
            consent_row = conn.execute(
                text(
                    "SELECT granted FROM consent_records WHERE user_id = :uid AND purpose = 'core_analytics' "
                    "ORDER BY recorded_at DESC LIMIT 1"
                ),
                {"uid": str(user_id)},
            ).first()
            if not consent_row or not consent_row[0]:
                conn.execute(
                    text(
                        "INSERT INTO consent_records (id, tenant_id, user_id, purpose, granted, policy_version, policy_text_sha256) "
                        "VALUES (:id, :tid, :uid, 'core_analytics', true, 'v1.0', 'demo_seed_consent')"
                    ),
                    {"id": str(uuid.uuid4()), "tid": str(tenant_id), "uid": str(user_id)},
                )
    finally:
        engine.dispose()

    return {
        "tenant_slug": tenant_slug,
        "email": student_email,
        "status": created_status,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed synthetic demo university tenants or a dev demo student.")
    parser.add_argument("--demo-password", default=os.environ.get("PREPAI_DEMO_PASSWORD", ""))
    parser.add_argument(
        "--single-demo-student",
        action="store_true",
        help="Development only: interactively create one verified student in demo-uni without hardcoded passwords.",
    )
    args = parser.parse_args()

    settings = get_settings()
    if settings.app_env == "production":
        raise SystemExit("Refusing to run demo seed script in production.")

    if args.single_demo_student:
        if settings.app_env != "development":
            raise SystemExit("Refusing --single-demo-student outside APP_ENV=development.")
        pw = getpass.getpass("Enter password for demo.student@demo.edu.in (>=12 chars): ")
        res = seed_single_demo_student(
            app_env=settings.app_env,
            migration_database_url=settings.migration_database_url,
            demo_password=pw,
        )
        print(
            f"Demo student ({res['status']}): tenant_slug={res['tenant_slug']}, "
            f"email={res['email']} — enter your chosen password at /login."
        )
        return

    pw = args.demo_password or getpass.getpass("Enter synthetic demo password (>=12 chars): ")
    summary = seed_demo_tenants(migration_database_url=settings.migration_database_url, demo_password=pw)
    for slug, entries in summary.items():
        print(f"Tenant '{slug}': {', '.join(entries)}")


if __name__ == "__main__":
    main()
