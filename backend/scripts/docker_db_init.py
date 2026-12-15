"""One-shot PostgreSQL database & least-privilege role bootstrap for Docker Compose.

Replicates the role and privilege model of ``scripts/init_local_db.py`` inside
the containerized PostgreSQL service, using generated passwords supplied via
environment variables rather than hardcoded defaults.
"""

from __future__ import annotations

import os
import re
import sys

import psycopg
from psycopg import sql

_SAFE_IDENT_RE = re.compile(r"^[a-z][a-z0-9_]{1,62}$")


def _require_ident(value: str, label: str) -> str:
    if not _SAFE_IDENT_RE.fullmatch(value):
        raise ValueError(f"Invalid SQL identifier for {label}: {value!r}")
    return value


def _require_secret(env_name: str, *, min_len: int = 12) -> str:
    value = os.environ.get(env_name, "")
    if len(value) < min_len:
        raise RuntimeError(
            f"Missing or too-short secret in environment variable {env_name}."
        )
    return value


def _ensure_role(conn: psycopg.Connection, role_name: str, password: str) -> None:
    ident = sql.Identifier(role_name)
    pwd_lit = sql.Literal(password)
    row = conn.execute(
        "SELECT 1 FROM pg_roles WHERE rolname = %s",
        (role_name,),
    ).fetchone()
    if row is None:
        conn.execute(
            sql.SQL(
                "CREATE ROLE {} WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE "
                "NOBYPASSRLS NOREPLICATION PASSWORD {}"
            ).format(ident, pwd_lit)
        )
    else:
        conn.execute(
            sql.SQL(
                "ALTER ROLE {} WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE "
                "NOBYPASSRLS NOREPLICATION PASSWORD {}"
            ).format(ident, pwd_lit)
        )


def main() -> None:
    host = os.environ.get("POSTGRES_HOST", "postgres")
    port = int(os.environ.get("POSTGRES_PORT", "5432"))
    admin_user = _require_ident(
        os.environ.get("POSTGRES_ADMIN_USER", "postgres"),
        "POSTGRES_ADMIN_USER",
    )
    admin_password = _require_secret("POSTGRES_PASSWORD", min_len=12)
    db_name = _require_ident(
        os.environ.get("PREPAI_DB_NAME", "prepai_dev"),
        "PREPAI_DB_NAME",
    )

    migrator_password = _require_secret("PREPAI_MIGRATOR_PASSWORD", min_len=16)
    app_password = _require_secret("PREPAI_APP_PASSWORD", min_len=16)
    platform_password = _require_secret("PREPAI_PLATFORM_PASSWORD", min_len=16)

    with psycopg.connect(
        host=host,
        port=port,
        dbname="postgres",
        user=admin_user,
        password=admin_password,
        autocommit=True,
    ) as conn:
        _ensure_role(conn, "prepai_migrator", migrator_password)
        _ensure_role(conn, "prepai_app", app_password)
        _ensure_role(conn, "prepai_platform", platform_password)

        exists = conn.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            (db_name,),
        ).fetchone()
        if exists is None:
            conn.execute(
                sql.SQL("CREATE DATABASE {} OWNER {}").format(
                    sql.Identifier(db_name),
                    sql.Identifier("prepai_migrator"),
                )
            )
        else:
            conn.execute(
                sql.SQL("ALTER DATABASE {} OWNER TO {}").format(
                    sql.Identifier(db_name),
                    sql.Identifier("prepai_migrator"),
                )
            )

    with psycopg.connect(
        host=host,
        port=port,
        dbname=db_name,
        user=admin_user,
        password=admin_password,
        autocommit=True,
    ) as conn:
        db_ident = sql.Identifier(db_name)
        migrator_ident = sql.Identifier("prepai_migrator")
        app_ident = sql.Identifier("prepai_app")
        platform_ident = sql.Identifier("prepai_platform")

        conn.execute(sql.SQL("REVOKE ALL ON DATABASE {} FROM PUBLIC").format(db_ident))
        conn.execute(
            sql.SQL("GRANT CONNECT ON DATABASE {} TO {}, {}").format(
                db_ident, app_ident, platform_ident
            )
        )
        conn.execute("REVOKE ALL ON SCHEMA public FROM PUBLIC")
        conn.execute(
            sql.SQL("ALTER SCHEMA public OWNER TO {}").format(migrator_ident)
        )
        conn.execute(
            sql.SQL("GRANT ALL ON SCHEMA public TO {}").format(migrator_ident)
        )
        conn.execute(
            sql.SQL("REVOKE CREATE ON SCHEMA public FROM {}, {}").format(
                app_ident, platform_ident
            )
        )
        conn.execute(
            sql.SQL("GRANT USAGE ON SCHEMA public TO {}, {}").format(
                app_ident, platform_ident
            )
        )

    print(f"[docker-db-init] Database {db_name} and least-privilege roles verified.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"[docker-db-init] ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
