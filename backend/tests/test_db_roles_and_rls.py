"""Slice 1.1 TDD tests for dual DB roles, Alembic lifecycle, and fail-closed RLS."""

from __future__ import annotations

import uuid
from pathlib import Path

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from app.core.config import get_settings
from app.db.rls import find_unprotected_tenant_tables
from app.db.session import set_tenant_context


BACKEND_DIR = Path(__file__).resolve().parents[1]


def _alembic_config(migration_url: str) -> Config:
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", migration_url)
    return cfg


def test_alembic_upgrade_downgrade_upgrade_cycle_runs_under_migrator() -> None:
    """Migrations must cleanly upgrade -> downgrade -> upgrade using prepai_migrator."""
    settings = get_settings()
    cfg = _alembic_config(settings.migration_database_url)

    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")


def test_app_role_is_low_privilege_and_not_owner() -> None:
    """Application role must not be superuser, must not bypass RLS, and must not own tables."""
    settings = get_settings()
    app_engine = create_engine(settings.database_url, future=True)
    try:
        with app_engine.connect() as conn:
            role_row = conn.execute(
                text(
                    """
                    SELECT rolname, rolsuper, rolbypassrls, rolcreatedb, rolcreaterole
                    FROM pg_roles
                    WHERE rolname = current_user
                    """
                )
            ).mappings().one()

            assert role_row["rolname"] == "prepai_app"
            assert role_row["rolsuper"] is False
            assert role_row["rolbypassrls"] is False
            assert role_row["rolcreatedb"] is False
            assert role_row["rolcreaterole"] is False

            owners = conn.execute(
                text(
                    """
                    SELECT tablename, tableowner
                    FROM pg_tables
                    WHERE schemaname = 'public'
                      AND tablename IN ('tenants', 'rls_foundation_checks')
                    """
                )
            ).mappings().all()
            assert len(owners) == 2
            for row in owners:
                assert row["tableowner"] == "prepai_migrator"
                assert row["tableowner"] != "prepai_app"

            # Application role must not have DDL privileges on public schema
            with pytest.raises(ProgrammingError) as exc_info:
                conn.execute(text("CREATE TABLE public._unauthorized_ddl (id int)"))
                conn.commit()
            assert isinstance(exc_info.value.orig, psycopg.errors.InsufficientPrivilege)
            conn.rollback()
    finally:
        app_engine.dispose()


def test_rls_fails_closed_when_tenant_context_unset_or_empty() -> None:
    """As prepai_app, querying or inserting without app.current_tenant_id must fail closed."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    app_engine = create_engine(settings.database_url, future=True)

    tenant_a = uuid.uuid4()
    row_a = uuid.uuid4()

    try:
        # Seed tenant + probe row under migrator inside explicit tenant transaction context
        with migrator_engine.begin() as conn:
            conn.execute(
                text("INSERT INTO tenants (id, slug, name) VALUES (:id, :slug, :name)"),
                {"id": str(tenant_a), "slug": f"uni-{tenant_a.hex[:8]}", "name": "Uni A"},
            )
            set_tenant_context(conn, tenant_a)
            conn.execute(
                text(
                    "INSERT INTO rls_foundation_checks (id, tenant_id, label) "
                    "VALUES (:id, :tid, :label)"
                ),
                {"id": str(row_a), "tid": str(tenant_a), "label": "secret-a"},
            )

        # 1. Unset app.current_tenant_id -> SELECT returns 0 rows, INSERT fails RLS
        with app_engine.begin() as conn:
            rows = conn.execute(text("SELECT id FROM rls_foundation_checks")).all()
            assert rows == []

            with pytest.raises(ProgrammingError) as exc_info:
                conn.execute(
                    text(
                        "INSERT INTO rls_foundation_checks (id, tenant_id, label) "
                        "VALUES (:id, :tid, :label)"
                    ),
                    {"id": str(uuid.uuid4()), "tid": str(tenant_a), "label": "no-context"},
                )
            assert isinstance(exc_info.value.orig, psycopg.errors.InsufficientPrivilege)

        # 2. Empty string '' app.current_tenant_id -> SELECT returns 0 rows, INSERT fails RLS
        with app_engine.begin() as conn:
            conn.execute(text("SET LOCAL app.current_tenant_id = ''"))
            rows = conn.execute(text("SELECT id FROM rls_foundation_checks")).all()
            assert rows == []

            with pytest.raises(ProgrammingError) as exc_info:
                conn.execute(
                    text(
                        "INSERT INTO rls_foundation_checks (id, tenant_id, label) "
                        "VALUES (:id, :tid, :label)"
                    ),
                    {"id": str(uuid.uuid4()), "tid": str(tenant_a), "label": "empty-context"},
                )
            assert isinstance(exc_info.value.orig, psycopg.errors.InsufficientPrivilege)
    finally:
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, tenant_a)
            conn.execute(
                text("DELETE FROM rls_foundation_checks WHERE tenant_id = :tid"),
                {"tid": str(tenant_a)},
            )
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tenant_a)})
        migrator_engine.dispose()
        app_engine.dispose()


def test_cross_tenant_isolation_as_application_role() -> None:
    """As prepai_app, Tenant B session cannot read, insert into, update, or delete Tenant A."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    app_engine = create_engine(settings.database_url, future=True)

    tenant_a = uuid.uuid4()
    tenant_b = uuid.uuid4()
    row_a = uuid.uuid4()
    row_b = uuid.uuid4()

    try:
        with migrator_engine.begin() as conn:
            conn.execute(
                text("INSERT INTO tenants (id, slug, name) VALUES (:id, :slug, :name)"),
                {"id": str(tenant_a), "slug": f"uni-a-{tenant_a.hex[:8]}", "name": "Uni A"},
            )
            conn.execute(
                text("INSERT INTO tenants (id, slug, name) VALUES (:id, :slug, :name)"),
                {"id": str(tenant_b), "slug": f"uni-b-{tenant_b.hex[:8]}", "name": "Uni B"},
            )
            set_tenant_context(conn, tenant_a)
            conn.execute(
                text(
                    "INSERT INTO rls_foundation_checks (id, tenant_id, label) "
                    "VALUES (:id, :tid, :label)"
                ),
                {"id": str(row_a), "tid": str(tenant_a), "label": "tenant-a-only"},
            )
            set_tenant_context(conn, tenant_b)
            conn.execute(
                text(
                    "INSERT INTO rls_foundation_checks (id, tenant_id, label) "
                    "VALUES (:id, :tid, :label)"
                ),
                {"id": str(row_b), "tid": str(tenant_b), "label": "tenant-b-only"},
            )

        # Tenant B reads only Tenant B and cannot mutate Tenant A
        with app_engine.begin() as conn:
            set_tenant_context(conn, tenant_b)
            visible_ids = {
                str(r[0])
                for r in conn.execute(text("SELECT id FROM rls_foundation_checks")).all()
            }
            assert visible_ids == {str(row_b)}

            upd = conn.execute(
                text("UPDATE rls_foundation_checks SET label = 'hijacked' WHERE id = :id"),
                {"id": str(row_a)},
            )
            assert upd.rowcount == 0

            deleted = conn.execute(
                text("DELETE FROM rls_foundation_checks WHERE id = :id"),
                {"id": str(row_a)},
            )
            assert deleted.rowcount == 0

            with pytest.raises(ProgrammingError) as exc_info:
                conn.execute(
                    text(
                        "INSERT INTO rls_foundation_checks (id, tenant_id, label) "
                        "VALUES (:id, :tid, :label)"
                    ),
                    {"id": str(uuid.uuid4()), "tid": str(tenant_a), "label": "forged-a"},
                )
            assert isinstance(exc_info.value.orig, psycopg.errors.InsufficientPrivilege)
    finally:
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, tenant_a)
            conn.execute(
                text("DELETE FROM rls_foundation_checks WHERE tenant_id = :tid"),
                {"tid": str(tenant_a)},
            )
            set_tenant_context(conn, tenant_b)
            conn.execute(
                text("DELETE FROM rls_foundation_checks WHERE tenant_id = :tid"),
                {"tid": str(tenant_b)},
            )
            conn.execute(
                text("DELETE FROM tenants WHERE id IN (:a, :b)"),
                {"a": str(tenant_a), "b": str(tenant_b)},
            )
        migrator_engine.dispose()
        app_engine.dispose()


def test_all_tenant_id_tables_have_enable_and_force_rls() -> None:
    """Meta-test: every table in public schema with tenant_id must ENABLE and FORCE RLS."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    try:
        with migrator_engine.connect() as conn:
            violations = find_unprotected_tenant_tables(conn)
            assert violations == []

        # Verify negative case: meta-check catches a tenant_id table missing ENABLE/FORCE RLS
        with migrator_engine.connect() as conn:
            trans = conn.begin()
            try:
                conn.execute(
                    text("CREATE TABLE public._tmp_missing_rls (id uuid, tenant_id uuid NOT NULL)")
                )
                detected = find_unprotected_tenant_tables(conn)
                assert any(item["table_name"] == "_tmp_missing_rls" for item in detected)
            finally:
                trans.rollback()
    finally:
        migrator_engine.dispose()


def test_app_role_cannot_enumerate_tenants_and_uses_exact_slug_lookup() -> None:
    """prepai_app has zero direct SELECT on tenants and must resolve tenants via exact-slug lookup."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    app_engine = create_engine(settings.database_url, future=True)
    tid = uuid.uuid4()
    inactive_tid = uuid.uuid4()
    active_slug = f"min-{tid.hex[:8]}"
    inactive_slug = f"ina-{inactive_tid.hex[:8]}"

    try:
        with migrator_engine.begin() as conn:
            conn.execute(
                text("INSERT INTO tenants (id, slug, name, status) VALUES (:id, :slug, :name, 'active')"),
                {"id": str(tid), "slug": active_slug, "name": "Minimal Uni"},
            )
            conn.execute(
                text("INSERT INTO tenants (id, slug, name, status) VALUES (:id, :slug, :name, 'suspended')"),
                {"id": str(inactive_tid), "slug": inactive_slug, "name": "Suspended Uni"},
            )

        with app_engine.connect() as conn:
            for forbidden_sql in (
                "SELECT id, slug, name, status FROM tenants",
                "SELECT id FROM tenants",
                "SELECT * FROM tenants",
                f"INSERT INTO tenants (id, slug, name) VALUES ('{uuid.uuid4()}', 'x', 'X')",
                f"UPDATE tenants SET name = 'Hacked' WHERE id = '{tid}'",
                f"DELETE FROM tenants WHERE id = '{tid}'",
            ):
                with pytest.raises(ProgrammingError) as exc_info:
                    conn.execute(text(forbidden_sql))
                    conn.commit()
                assert isinstance(exc_info.value.orig, psycopg.errors.InsufficientPrivilege)
                conn.rollback()

            # Narrow exact-slug lookup succeeds only for active exact match
            found = conn.execute(
                text("SELECT id, is_platform FROM public.lookup_active_tenant_by_slug(:slug)"),
                {"slug": f"  {active_slug.upper()}  "},
            ).mappings().first()
            assert found is not None
            assert found["id"] == tid
            assert found["is_platform"] is False

            assert (
                conn.execute(
                    text("SELECT id FROM public.lookup_active_tenant_by_slug(:slug)"),
                    {"slug": inactive_slug},
                ).first()
                is None
            )
            assert (
                conn.execute(
                    text("SELECT id FROM public.lookup_active_tenant_by_slug(:slug)"),
                    {"slug": "does-not-exist"},
                ).first()
                is None
            )
    finally:
        with migrator_engine.begin() as conn:
            conn.execute(
                text("DELETE FROM tenants WHERE id IN (:a, :b)"),
                {"a": str(tid), "b": str(inactive_tid)},
            )
        migrator_engine.dispose()
        app_engine.dispose()
