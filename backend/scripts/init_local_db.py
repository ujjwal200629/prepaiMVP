"""Idempotent local PostgreSQL 16 bootstrap for dual roles and dev/test databases.

Creates:
  - Roles: prepai_migrator (schema owner, NOSUPERUSER NOBYPASSRLS)
           prepai_app      (low-privilege runtime DML role, NOSUPERUSER NOBYPASSRLS)
  - Databases: prepai_dev, prepai_test (owned by prepai_migrator, no pgvector in Phase 1)
  - Local ignored env files: backend/.env and backend/.env.test (if absent)
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path

import psycopg
from psycopg import sql


BACKEND_DIR = Path(__file__).resolve().parents[1]
PG_HOST = os.environ.get("PG16_HOST", "127.0.0.1")
PG_PORT = int(os.environ.get("PG16_PORT", "5433"))
PG_ADMIN_USER = os.environ.get("PG16_ADMIN_USER", "postgres")


def _ensure_role(conn: psycopg.Connection, role_name: str, password: str) -> None:
    exists = conn.execute(
        "SELECT 1 FROM pg_roles WHERE rolname = %s", (role_name,)
    ).fetchone()
    if exists:
        conn.execute(
            sql.SQL(
                "ALTER ROLE {} WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE "
                "NOBYPASSRLS NOREPLICATION PASSWORD {}"
            ).format(sql.Identifier(role_name), sql.Literal(password))
        )
    else:
        conn.execute(
            sql.SQL(
                "CREATE ROLE {} WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE "
                "NOBYPASSRLS NOREPLICATION PASSWORD {}"
            ).format(sql.Identifier(role_name), sql.Literal(password))
        )


def _ensure_database(conn: psycopg.Connection, db_name: str, owner: str) -> None:
    exists = conn.execute(
        "SELECT 1 FROM pg_database WHERE datname = %s", (db_name,)
    ).fetchone()
    if not exists:
        conn.execute(
            sql.SQL("CREATE DATABASE {} OWNER {}").format(
                sql.Identifier(db_name), sql.Identifier(owner)
            )
        )


def _harden_database_privileges(db_name: str) -> None:
    with psycopg.connect(
        host=PG_HOST, port=PG_PORT, user=PG_ADMIN_USER, dbname=db_name, autocommit=True
    ) as conn:
        conn.execute(
            sql.SQL("REVOKE ALL ON DATABASE {} FROM PUBLIC").format(sql.Identifier(db_name))
        )
        conn.execute(
            sql.SQL("GRANT CONNECT ON DATABASE {} TO prepai_app").format(sql.Identifier(db_name))
        )
        conn.execute("REVOKE ALL ON SCHEMA public FROM PUBLIC")
        conn.execute("ALTER SCHEMA public OWNER TO prepai_migrator")
        conn.execute("GRANT ALL ON SCHEMA public TO prepai_migrator")
        conn.execute("REVOKE CREATE ON SCHEMA public FROM prepai_app")
        conn.execute("GRANT USAGE ON SCHEMA public TO prepai_app")


def _write_env_file(path: Path, db_name: str, app_pw: str, migrator_pw: str, app_env: str) -> None:
    if path.exists():
        return
    jwt_secret = secrets.token_hex(32)
    content = (
        f"APP_ENV={app_env}\n"
        "APP_NAME=PrepAI API\n"
        "LOG_LEVEL=INFO\n"
        f"DATABASE_URL=postgresql+psycopg://prepai_app:{app_pw}@{PG_HOST}:{PG_PORT}/{db_name}\n"
        f"MIGRATION_DATABASE_URL=postgresql+psycopg://prepai_migrator:{migrator_pw}@{PG_HOST}:{PG_PORT}/{db_name}\n"
        'CORS_ALLOWED_ORIGINS=["http://localhost:3000"]\n'
        "COOKIE_SAMESITE=lax\n"
        "COOKIE_SECURE=false\n"
        "CSRF_COOKIE_NAME=prepai_csrf\n"
        "CSRF_HEADER_NAME=X-CSRF-Token\n"
        f"JWT_SECRET_KEY={jwt_secret}\n"
        "JWT_ACCESS_TTL_MINUTES=15\n"
        "REFRESH_TOKEN_TTL_DAYS=14\n"
        "LOGIN_RATE_LIMIT_MAX_ATTEMPTS=5\n"
        "LOGIN_RATE_LIMIT_WINDOW_SECONDS=300\n"
    )
    path.write_text(content, encoding="utf-8")


def main() -> None:
    """Create local dev/test roles, hardened DB privileges, and ignored .env files."""
    app_pw = os.environ.get("PREPAI_APP_PASSWORD") or secrets.token_urlsafe(18)
    migrator_pw = os.environ.get("PREPAI_MIGRATOR_PASSWORD") or secrets.token_urlsafe(18)

    with psycopg.connect(
        host=PG_HOST, port=PG_PORT, user=PG_ADMIN_USER, dbname="postgres", autocommit=True
    ) as conn:
        _ensure_role(conn, "prepai_migrator", migrator_pw)
        _ensure_role(conn, "prepai_app", app_pw)
        _ensure_database(conn, "prepai_dev", "prepai_migrator")
        _ensure_database(conn, "prepai_test", "prepai_migrator")

    _harden_database_privileges("prepai_dev")
    _harden_database_privileges("prepai_test")

    _write_env_file(BACKEND_DIR / ".env", "prepai_dev", app_pw, migrator_pw, "development")
    _write_env_file(BACKEND_DIR / ".env.test", "prepai_test", app_pw, migrator_pw, "test")
    print("Bootstrapped prepai_migrator, prepai_app, prepai_dev, and prepai_test on PostgreSQL 16.")


if __name__ == "__main__":
    main()
