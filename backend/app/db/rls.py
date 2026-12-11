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
    """Enable and force basic fail-closed tenant_id RLS on a table (Slice 1.1 compatibility)."""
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
    """Drop basic tenant RLS policy and disable RLS during Alembic downgrade."""
    table = _validate_identifier(table_name)
    policy = _validate_identifier(policy_name)
    op.execute(f'DROP POLICY IF EXISTS "{policy}" ON "{table}";')
    op.execute(f'ALTER TABLE "{table}" NO FORCE ROW LEVEL SECURITY;')
    op.execute(f'ALTER TABLE "{table}" DISABLE ROW LEVEL SECURITY;')


def enable_scoped_tenant_rls(
    table_name: str,
    *,
    allow_platform_read: bool = False,
    allow_platform_insert_audit: bool = False,
    app_write_predicate: str | None = None,
    app_append_only: bool = False,
) -> None:
    """Enable and force 3-role fail-closed RLS (migrator, prepai_app, read-only prepai_platform)."""
    table = _validate_identifier(table_name)
    op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY;')
    op.execute(f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY;')

    # 1. Migrator policy (fail-closed per tenant context too)
    op.execute(
        f"""
        CREATE POLICY "tenant_isolation_migrator" ON "{table}"
        FOR ALL
        TO prepai_migrator
        USING (
            tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid
        )
        WITH CHECK (
            tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid
        );
        """
    )

    # 2. Application runtime role policy (ignores any platform GUCs)
    write_clause = "tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid"
    if app_write_predicate:
        write_clause = f"({write_clause}) AND ({app_write_predicate})"

    if app_append_only:
        op.execute(
            f"""
            CREATE POLICY "tenant_isolation_app_select" ON "{table}"
            FOR SELECT
            TO prepai_app
            USING (
                tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid
            );
            """
        )
        op.execute(
            f"""
            CREATE POLICY "tenant_isolation_app_insert" ON "{table}"
            FOR INSERT
            TO prepai_app
            WITH CHECK ({write_clause});
            """
        )
    else:
        op.execute(
            f"""
            CREATE POLICY "tenant_isolation_app" ON "{table}"
            FOR ALL
            TO prepai_app
            USING (
                tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid
            )
            WITH CHECK ({write_clause});
            """
        )

    # 3. Separate read-only platform role policies (NO BYPASSRLS)
    if allow_platform_read:
        op.execute(
            f"""
            CREATE POLICY "platform_scoped_read" ON "{table}"
            FOR SELECT
            TO prepai_platform
            USING (
                tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid
            );
            """
        )

    if allow_platform_insert_audit:
        op.execute(
            f"""
            CREATE POLICY "platform_audit_insert" ON "{table}"
            FOR INSERT
            TO prepai_platform
            WITH CHECK (
                tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid
                AND actor_role = 'super_admin'
            );
            """
        )


def disable_scoped_tenant_rls(table_name: str) -> None:
    """Drop all 3-role RLS policies and disable RLS during Alembic downgrade."""
    table = _validate_identifier(table_name)
    for policy in (
        "tenant_isolation_migrator",
        "tenant_isolation_app",
        "tenant_isolation_app_select",
        "tenant_isolation_app_insert",
        "platform_scoped_read",
        "platform_audit_insert",
    ):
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


def find_unsafe_security_definer_functions(conn: Connection) -> list[dict[str, object]]:
    """Audit all SECURITY DEFINER functions in public schema for owner, fixed search_path, and strict grants."""
    rows = conn.execute(
        text(
            """
            SELECT
                p.proname AS function_name,
                pg_get_userbyid(p.proowner) AS owner,
                p.proconfig AS proconfig,
                has_function_privilege('public', p.oid, 'EXECUTE') AS public_can_execute,
                has_function_privilege('prepai_app', p.oid, 'EXECUTE') AS app_can_execute,
                EXISTS (
                    SELECT 1
                    FROM pg_roles r
                    WHERE r.rolname NOT IN ('prepai_migrator', 'prepai_app')
                      AND NOT r.rolsuper
                      AND has_function_privilege(r.oid, p.oid, 'EXECUTE')
                ) AS other_role_can_execute
            FROM pg_proc p
            JOIN pg_namespace n ON n.oid = p.pronamespace
            WHERE n.nspname = 'public'
              AND p.prosecdef IS TRUE
              AND (
                  pg_get_userbyid(p.proowner) <> 'prepai_migrator'
                  OR NOT EXISTS (
                      SELECT 1
                      FROM unnest(COALESCE(p.proconfig, ARRAY[]::text[])) cfg
                      WHERE cfg LIKE 'search_path=%'
                        AND cfg NOT LIKE '%$user%'
                  )
                  OR p.proacl IS NULL
                  OR has_function_privilege('public', p.oid, 'EXECUTE')
                  OR NOT has_function_privilege('prepai_app', p.oid, 'EXECUTE')
                  OR EXISTS (
                      SELECT 1
                      FROM pg_roles r
                      WHERE r.rolname NOT IN ('prepai_migrator', 'prepai_app')
                        AND NOT r.rolsuper
                        AND has_function_privilege(r.oid, p.oid, 'EXECUTE')
                  )
              )
            ORDER BY p.proname;
            """
        )
    ).mappings().all()
    return [dict(r) for r in rows]
