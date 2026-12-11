"""Shared PostgreSQL Row-Level Security migration helpers and catalog audit."""

from __future__ import annotations

import re

from alembic import op
from sqlalchemy import Connection, text


_IDENTIFIER_RE = re.compile(r"^[a-z_][a-z0-9_]*$")


def _validate_identifier(name: str) -> str:
    if not _IDENTIFIER_RE.match(name):
        raise ValueError(f"Unsafe SQL identifier: {name!r}")
    return name


def enable_tenant_rls(table_name: str, policy_name: str = "tenant_isolation") -> None:
    """Enable and force fail-closed tenant_id RLS on a table inside an Alembic migration."""
    table = _validate_identifier(table_name)
    policy = _validate_identifier(policy_name)
    op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY;')
    op.execute(f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY;')
    op.execute(
        f"""
        CREATE POLICY "{policy}" ON "{table}"
        FOR ALL
        USING (
            tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid
        )
        WITH CHECK (
            tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid
        );
        """
    )


def disable_tenant_rls(table_name: str, policy_name: str = "tenant_isolation") -> None:
    """Drop the tenant RLS policy and disable RLS during an Alembic downgrade."""
    table = _validate_identifier(table_name)
    policy = _validate_identifier(policy_name)
    op.execute(f'DROP POLICY IF EXISTS "{policy}" ON "{table}";')
    op.execute(f'ALTER TABLE "{table}" NO FORCE ROW LEVEL SECURITY;')
    op.execute(f'ALTER TABLE "{table}" DISABLE ROW LEVEL SECURITY;')


def find_unprotected_tenant_tables(conn: Connection) -> list[dict[str, object]]:
    """Return any table in public schema with a tenant_id column missing ENABLE/FORCE RLS or policy."""
    rows = conn.execute(
        text(
            """
            SELECT
                c.relname AS table_name,
                c.relrowsecurity AS rls_enabled,
                c.relforcerowsecurity AS rls_forced,
                (
                    SELECT count(*)
                    FROM pg_policies p
                    WHERE p.schemaname = n.nspname
                      AND p.tablename = c.relname
                ) AS policy_count
            FROM information_schema.columns cols
            JOIN pg_namespace n
              ON n.nspname = cols.table_schema
            JOIN pg_class c
              ON c.relnamespace = n.oid
             AND c.relname = cols.table_name
             AND c.relkind = 'r'
            WHERE cols.table_schema = 'public'
              AND cols.column_name = 'tenant_id'
              AND (
                  NOT c.relrowsecurity
                  OR NOT c.relforcerowsecurity
                  OR NOT EXISTS (
                      SELECT 1
                      FROM pg_policies p
                      WHERE p.schemaname = n.nspname
                        AND p.tablename = c.relname
                  )
              )
            ORDER BY c.relname;
            """
        )
    ).mappings().all()
    return [dict(r) for r in rows]
