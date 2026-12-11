"""Migrator-only bootstrap script for the initial super_admin principal.

Must NEVER execute via prepai_app or any HTTP API route.
"""

from __future__ import annotations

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


PLATFORM_TENANT_SLUG = "prepai-platform"
PLATFORM_TENANT_NAME = "PrepAI Platform"


def bootstrap_super_admin(
    *,
    migration_database_url: str,
    email: str,
    full_name: str,
    password: str,
) -> tuple[uuid.UUID, uuid.UUID]:
    """Create or ensure the platform tenant and an active super_admin using prepai_migrator only."""
    if len(password) < 12:
        raise ValueError("Super admin password must be at least 12 characters.")

    normalized_email = email.strip().lower()
    if "@" not in normalized_email:
        raise ValueError("Valid email required for super_admin bootstrap.")

    engine = create_engine(migration_database_url, future=True)
    try:
        with engine.begin() as conn:
            role_name = conn.execute(text("SELECT current_user")).scalar_one()
            if role_name != "prepai_migrator":
                raise PermissionError(
                    f"Super admin bootstrap must run as prepai_migrator, got {role_name!r}."
                )

            tenant = conn.execute(
                text("SELECT id FROM tenants WHERE slug = :slug"),
                {"slug": PLATFORM_TENANT_SLUG},
            ).first()
            if tenant:
                platform_tid = tenant[0]
                conn.execute(
                    text("UPDATE tenants SET is_platform = true WHERE id = :id"),
                    {"id": str(platform_tid)},
                )
            else:
                platform_tid = uuid.uuid4()
                conn.execute(
                    text(
                        "INSERT INTO tenants (id, slug, name, is_platform) "
                        "VALUES (:id, :slug, :name, true)"
                    ),
                    {
                        "id": str(platform_tid),
                        "slug": PLATFORM_TENANT_SLUG,
                        "name": PLATFORM_TENANT_NAME,
                    },
                )

            set_tenant_context(conn, platform_tid)
            existing_user = conn.execute(
                text(
                    "SELECT id FROM users WHERE lower(email) = :email AND deleted_at IS NULL"
                ),
                {"email": normalized_email},
            ).first()

            if existing_user:
                user_id = existing_user[0]
            else:
                user_id = uuid.uuid4()
                conn.execute(
                    text(
                        """
                        INSERT INTO users (id, tenant_id, email, full_name, password_hash, is_email_verified)
                        VALUES (:id, :tid, :email, :name, :pw, true)
                        """
                    ),
                    {
                        "id": str(user_id),
                        "tid": str(platform_tid),
                        "email": normalized_email,
                        "name": full_name.strip(),
                        "pw": hash_password(password),
                    },
                )

            existing_membership = conn.execute(
                text("SELECT id, role FROM memberships WHERE user_id = :uid"),
                {"uid": str(user_id)},
            ).first()
            if not existing_membership:
                conn.execute(
                    text(
                        """
                        INSERT INTO memberships (id, tenant_id, user_id, role, is_active)
                        VALUES (:id, :tid, :uid, 'super_admin', true)
                        """
                    ),
                    {
                        "id": str(uuid.uuid4()),
                        "tid": str(platform_tid),
                        "uid": str(user_id),
                    },
                )

        return platform_tid, user_id
    finally:
        engine.dispose()


def main() -> None:
    """CLI entry point prompting interactively for the super_admin password via getpass."""
    email = os.environ.get("PREPAI_BOOTSTRAP_ADMIN_EMAIL", "").strip()
    if not email:
        email = input("Super admin email: ").strip()
    full_name = os.environ.get("PREPAI_BOOTSTRAP_ADMIN_NAME", "PrepAI Operator").strip()

    password = getpass.getpass("Super admin password (min 12 chars): ")
    confirm = getpass.getpass("Confirm super admin password: ")
    if password != confirm:
        raise SystemExit("Passwords do not match.")
    if len(password) < 12:
        raise SystemExit("Super admin password must be at least 12 characters.")

    settings = get_settings()
    platform_tid, user_id = bootstrap_super_admin(
        migration_database_url=settings.migration_database_url,
        email=email,
        full_name=full_name,
        password=password,
    )
    print(f"Bootstrapped super_admin {user_id} under platform tenant {platform_tid}.")


if __name__ == "__main__":
    main()
