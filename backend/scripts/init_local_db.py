"""Idempotent local PostgreSQL 16 bootstrap for 3 roles and dev/test databases.

Creates:
  - Roles: prepai_migrator (schema owner, NOSUPERUSER NOBYPASSRLS)
           prepai_app      (low-privilege tenant runtime DML role, NOSUPERUSER NOBYPASSRLS)
           prepai_platform (read-only cross-tenant platform role, NOSUPERUSER NOBYPASSRLS)
  - Databases: prepai_dev, prepai_test (owned by prepai_migrator, no pgvector in Phase 1)
  - Local ignored env files: backend/.env and backend/.env.test (populated or updated safely)
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path
from urllib.parse import urlparse

import psycopg
from dotenv import dotenv_values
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
        for role in ("prepai_app", "prepai_platform"):
            conn.execute(
                sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(
                    sql.Identifier(db_name), sql.Identifier(role)
                )
            )
        conn.execute("REVOKE ALL ON SCHEMA public FROM PUBLIC")
        conn.execute("ALTER SCHEMA public OWNER TO prepai_migrator")
        conn.execute("GRANT ALL ON SCHEMA public TO prepai_migrator")
        for role in ("prepai_app", "prepai_platform"):
            conn.execute(
                sql.SQL("REVOKE CREATE ON SCHEMA public FROM {}").format(sql.Identifier(role))
            )
            conn.execute(
                sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(sql.Identifier(role))
            )


def _resolve_existing_password(env_path: Path, key: str, fallback: str) -> str:
    if env_path.exists():
        raw = dotenv_values(env_path).get(key)
        if raw:
            parsed = urlparse(raw)
            if parsed.password:
                return parsed.password
    return fallback


def _upsert_env_file(
    path: Path,
    db_name: str,
    app_pw: str,
    platform_pw: str,
    migrator_pw: str,
    app_env: str,
) -> None:
    platform_url = f"postgresql+psycopg://prepai_platform:{platform_pw}@{PG_HOST}:{PG_PORT}/{db_name}"
    otp_key = secrets.token_hex(32)
    extra_defaults = {
        "PLATFORM_DATABASE_URL": platform_url,
        "TRUST_PROXY_HEADERS": "false",
        "JWT_ISSUER": "prepai-api",
        "JWT_AUDIENCE": "prepai-clients",
        "ALLOW_SUPER_ADMIN_LOGIN_WITHOUT_MFA_IN_PROD": "false",
        "REFRESH_GRACE_WINDOW_SECONDS": "10",
        "SUPER_ADMIN_ACCESS_TTL_MINUTES": "10",
        "SUPER_ADMIN_REFRESH_TTL_HOURS": "8",
        "OTP_ACTIVE_KID": "k1",
        "OTP_HMAC_KEYS": f'{{"k1":"{otp_key}"}}',
        "OTP_TTL_MINUTES": "10",
        "OTP_MAX_ATTEMPTS": "5",
        "INVITE_TTL_HOURS": "72",
        "PLATFORM_LOGIN_RATE_LIMIT_MAX_ATTEMPTS": "3",
        "PLATFORM_LOGIN_RATE_LIMIT_WINDOW_SECONDS": "900",
        "AUDIT_FAILED_LOGIN_MAX_PER_WINDOW": "5",
        "AUDIT_FAILED_LOGIN_WINDOW_SECONDS": "60",
        "DEMO_MODE": "false",
        "DIAGNOSTIC_RETAKE_COOLDOWN_DAYS": "14",
    }
    if path.exists():
        lines = path.read_text(encoding="utf-8").splitlines()
        changed = False
        for key, val in extra_defaults.items():
            if not any(line.startswith(f"{key}=") for line in lines):
                lines.append(f"{key}={val}")
                changed = True
        if changed:
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return

    jwt_secret = secrets.token_hex(32)
    content = (
        f"APP_ENV={app_env}\n"
        "APP_NAME=PrepAI API\n"
        "LOG_LEVEL=INFO\n"
        f"DATABASE_URL=postgresql+psycopg://prepai_app:{app_pw}@{PG_HOST}:{PG_PORT}/{db_name}\n"
        f"PLATFORM_DATABASE_URL={platform_url}\n"
        f"MIGRATION_DATABASE_URL=postgresql+psycopg://prepai_migrator:{migrator_pw}@{PG_HOST}:{PG_PORT}/{db_name}\n"
        'CORS_ALLOWED_ORIGINS=["http://localhost:3000"]\n'
        "COOKIE_SAMESITE=lax\n"
        "COOKIE_SECURE=false\n"
        "COOKIE_DOMAIN=\n"
        "CSRF_COOKIE_NAME=prepai_csrf\n"
        "CSRF_HEADER_NAME=X-CSRF-Token\n"
        "TRUST_PROXY_HEADERS=false\n"
        f"JWT_SECRET_KEY={jwt_secret}\n"
        "JWT_ISSUER=prepai-api\n"
        "JWT_AUDIENCE=prepai-clients\n"
        "JWT_ACCESS_TTL_MINUTES=15\n"
        "ALLOW_SUPER_ADMIN_LOGIN_WITHOUT_MFA_IN_PROD=false\n"
        "REFRESH_TOKEN_TTL_DAYS=14\n"
        "REFRESH_GRACE_WINDOW_SECONDS=10\n"
        "SUPER_ADMIN_ACCESS_TTL_MINUTES=10\n"
        "SUPER_ADMIN_REFRESH_TTL_HOURS=8\n"
        "OTP_ACTIVE_KID=k1\n"
        f'OTP_HMAC_KEYS={{"k1":"{otp_key}"}}\n'
        "OTP_TTL_MINUTES=10\n"
        "OTP_MAX_ATTEMPTS=5\n"
        "INVITE_TTL_HOURS=72\n"
        "LOGIN_RATE_LIMIT_MAX_ATTEMPTS=5\n"
        "LOGIN_RATE_LIMIT_WINDOW_SECONDS=300\n"
        "PLATFORM_LOGIN_RATE_LIMIT_MAX_ATTEMPTS=3\n"
        "PLATFORM_LOGIN_RATE_LIMIT_WINDOW_SECONDS=900\n"
        "AUDIT_FAILED_LOGIN_MAX_PER_WINDOW=5\n"
        "AUDIT_FAILED_LOGIN_WINDOW_SECONDS=60\n"
        "DEMO_MODE=false\n"
        "DIAGNOSTIC_RETAKE_COOLDOWN_DAYS=14\n"
        "LEARNING_CHECK_MAX_ATTEMPTS=3\n"
        "LEARNING_CHECK_REQUIRED_ITEMS=2\n"
        "LEARNING_CHECK_RETRY_COOLDOWN_MINUTES=1440\n"
    )
    path.write_text(content, encoding="utf-8")


def main() -> None:
    """Create/update 3 local DB roles, hardened DB privileges, and ignored .env files."""
    dev_env = BACKEND_DIR / ".env"
    test_env = BACKEND_DIR / ".env.test"

    app_pw = os.environ.get("PREPAI_APP_PASSWORD") or _resolve_existing_password(
        dev_env, "DATABASE_URL", secrets.token_urlsafe(18)
    )
    migrator_pw = os.environ.get("PREPAI_MIGRATOR_PASSWORD") or _resolve_existing_password(
        dev_env, "MIGRATION_DATABASE_URL", secrets.token_urlsafe(18)
    )
    platform_pw = os.environ.get("PREPAI_PLATFORM_PASSWORD") or _resolve_existing_password(
        dev_env, "PLATFORM_DATABASE_URL", secrets.token_urlsafe(18)
    )

    with psycopg.connect(
        host=PG_HOST, port=PG_PORT, user=PG_ADMIN_USER, dbname="postgres", autocommit=True
    ) as conn:
        _ensure_role(conn, "prepai_migrator", migrator_pw)
        _ensure_role(conn, "prepai_app", app_pw)
        _ensure_role(conn, "prepai_platform", platform_pw)
        _ensure_database(conn, "prepai_dev", "prepai_migrator")
        _ensure_database(conn, "prepai_test", "prepai_migrator")

    _harden_database_privileges("prepai_dev")
    _harden_database_privileges("prepai_test")

    _upsert_env_file(dev_env, "prepai_dev", app_pw, platform_pw, migrator_pw, "development")
    _upsert_env_file(test_env, "prepai_test", app_pw, platform_pw, migrator_pw, "test")
    print(
        "Bootstrapped prepai_migrator, prepai_app, prepai_platform, prepai_dev, and prepai_test on PG 16."
    )


if __name__ == "__main__":
    main()
