"""Slice 1.2 TDD tests: 3-role RLS, GUC spoof resistance, platform audit, and pool isolation."""

from __future__ import annotations

import uuid

import psycopg
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.platform import enter_platform_admin_context
from app.db.session import set_tenant_context
from scripts.bootstrap_super_admin import bootstrap_super_admin


def test_platform_role_is_low_privilege_and_read_only_on_domain_tables() -> None:
    """prepai_platform has NOBYPASSRLS, is non-owner, and cannot write domain tables."""
    settings = get_settings()
    platform_engine = create_engine(settings.platform_database_url, future=True)
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    tid = uuid.uuid4()

    try:
        with migrator_engine.begin() as conn:
            conn.execute(
                text("INSERT INTO tenants (id, slug, name) VALUES (:id, :slug, :name)"),
                {"id": str(tid), "slug": f"plat-{tid.hex[:8]}", "name": "Plat Uni"},
            )

        with platform_engine.connect() as conn:
            role_row = conn.execute(
                text(
                    """
                    SELECT rolname, rolsuper, rolbypassrls, rolcreatedb, rolcreaterole
                    FROM pg_roles
                    WHERE rolname = current_user
                    """
                )
            ).mappings().one()
            assert role_row["rolname"] == "prepai_platform"
            assert role_row["rolsuper"] is False
            assert role_row["rolbypassrls"] is False
            assert role_row["rolcreatedb"] is False
            assert role_row["rolcreaterole"] is False

            # Read-only on domain tables; append-only on audit_logs
            for sql_stmt in (
                f"INSERT INTO tenants (id, slug, name) VALUES ('{uuid.uuid4()}', 'x', 'X')",
                f"UPDATE tenants SET name = 'Tamper' WHERE id = '{tid}'",
                f"INSERT INTO users (id, tenant_id, email, full_name, password_hash) VALUES ('{uuid.uuid4()}', '{tid}', 'x@y.com', 'X', '{hash_password('StrongPass123!')}')",
                f"DELETE FROM users WHERE tenant_id = '{tid}'",
                f"INSERT INTO memberships (id, tenant_id, user_id, role) VALUES ('{uuid.uuid4()}', '{tid}', '{uuid.uuid4()}', 'student')",
                f"INSERT INTO consent_records (id, tenant_id, user_id, purpose, granted, policy_version) VALUES ('{uuid.uuid4()}', '{tid}', '{uuid.uuid4()}', 'p', true, 'v1')",
                f"UPDATE audit_logs SET action = 'x' WHERE tenant_id = '{tid}'",
                f"DELETE FROM audit_logs WHERE tenant_id = '{tid}'",
            ):
                with pytest.raises(ProgrammingError) as exc_info:
                    with platform_engine.begin() as wconn:
                        set_tenant_context(wconn, tid)
                        wconn.execute(text(sql_stmt))
                assert isinstance(exc_info.value.orig, psycopg.errors.InsufficientPrivilege)
    finally:
        with migrator_engine.begin() as conn:
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})
        platform_engine.dispose()
        migrator_engine.dispose()


def test_app_role_cannot_forge_platform_gucs_or_create_super_admin() -> None:
    """Forcing platform GUCs or super_admin membership via prepai_app must fail completely."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    app_engine = create_engine(settings.database_url, future=True)

    target_tid = uuid.uuid4()
    target_uid = uuid.uuid4()
    platform_tid = None
    super_admin_uid = None

    try:
        platform_tid, super_admin_uid = bootstrap_super_admin(
            migration_database_url=settings.migration_database_url,
            email=f"ops-{uuid.uuid4().hex[:8]}@prepai.local",
            full_name="Platform Root",
            password="VeryStrongSuperAdminPassword123!",
        )

        with migrator_engine.begin() as conn:
            conn.execute(
                text("INSERT INTO tenants (id, slug, name) VALUES (:id, :slug, :name)"),
                {"id": str(target_tid), "slug": f"tgt-{target_tid.hex[:8]}", "name": "Target Uni"},
            )
            set_tenant_context(conn, target_tid)
            conn.execute(
                text(
                    "INSERT INTO users (id, tenant_id, email, full_name, password_hash) "
                    "VALUES (:id, :tid, :email, :name, :pw)"
                ),
                {
                    "id": str(target_uid),
                    "tid": str(target_tid),
                    "email": "priya@target.edu",
                    "name": "Priya",
                    "pw": hash_password("StrongPass123!"),
                },
            )

        # 1. Spoofing platform GUCs with REAL super_admin UUID as prepai_app must return 0 rows
        with app_engine.begin() as conn:
            conn.execute(text("SET LOCAL app.platform_admin_scope = 'enabled'"))
            conn.execute(
                text("SELECT set_config('app.platform_admin_actor_id', :uid, true)"),
                {"uid": str(super_admin_uid)},
            )
            assert conn.execute(text("SELECT id FROM users")).all() == []
            assert conn.execute(text("SELECT id FROM memberships")).all() == []
            assert conn.execute(text("SELECT id FROM consent_records")).all() == []
            assert conn.execute(text("SELECT id FROM audit_logs")).all() == []

        # 2. prepai_app cannot insert or promote a super_admin membership even in its own tenant
        with pytest.raises(ProgrammingError) as exc_info:
            with app_engine.begin() as conn:
                set_tenant_context(conn, target_tid)
                conn.execute(
                    text(
                        "INSERT INTO memberships (id, tenant_id, user_id, role) "
                        "VALUES (:id, :tid, :uid, 'super_admin')"
                    ),
                    {"id": str(uuid.uuid4()), "tid": str(target_tid), "uid": str(target_uid)},
                )
        assert isinstance(exc_info.value.orig, psycopg.errors.InsufficientPrivilege)
    finally:
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, target_tid)
            conn.execute(text("DELETE FROM users WHERE tenant_id = :tid"), {"tid": str(target_tid)})
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(target_tid)})
            if platform_tid and super_admin_uid:
                set_tenant_context(conn, platform_tid)
                conn.execute(
                    text("DELETE FROM memberships WHERE user_id = :uid"),
                    {"uid": str(super_admin_uid)},
                )
                conn.execute(
                    text("DELETE FROM users WHERE id = :uid"),
                    {"uid": str(super_admin_uid)},
                )
        migrator_engine.dispose()
        app_engine.dispose()


def test_super_admin_platform_context_reads_target_and_writes_target_audit() -> None:
    """Valid super_admin uses prepai_platform to read target tenant and logs audit onto target tenant_id."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    app_engine = create_engine(settings.database_url, future=True)

    target_tid = uuid.uuid4()
    uni_admin_uid = uuid.uuid4()
    platform_tid = None
    super_admin_uid = None

    try:
        platform_tid, super_admin_uid = bootstrap_super_admin(
            migration_database_url=settings.migration_database_url,
            email=f"super-{uuid.uuid4().hex[:8]}@prepai.local",
            full_name="Platform Super",
            password="VeryStrongSuperAdminPassword123!",
        )

        with migrator_engine.begin() as conn:
            conn.execute(
                text("INSERT INTO tenants (id, slug, name) VALUES (:id, :slug, :name)"),
                {"id": str(target_tid), "slug": f"aud-{target_tid.hex[:8]}", "name": "Audit Uni"},
            )
            set_tenant_context(conn, target_tid)
            conn.execute(
                text(
                    "INSERT INTO users (id, tenant_id, email, full_name, password_hash) "
                    "VALUES (:id, :tid, :email, :name, :pw)"
                ),
                {
                    "id": str(uni_admin_uid),
                    "tid": str(target_tid),
                    "email": "tpo@audit.edu",
                    "name": "TPO",
                    "pw": hash_password("StrongPass123!"),
                },
            )
            conn.execute(
                text(
                    "INSERT INTO memberships (id, tenant_id, user_id, role) "
                    "VALUES (:id, :tid, :uid, 'university_admin')"
                ),
                {"id": str(uuid.uuid4()), "tid": str(target_tid), "uid": str(uni_admin_uid)},
            )

        # Missing reason must be rejected
        with pytest.raises(ValueError):
            with enter_platform_admin_context(
                actor_user_id=super_admin_uid,
                platform_tenant_id=platform_tid,
                target_tenant_id=target_tid,
                action="inspect_users",
                reason="   ",
            ):
                pass

        # University admin must be denied even if attempting to invoke platform context
        with pytest.raises(PermissionError):
            with enter_platform_admin_context(
                actor_user_id=uni_admin_uid,
                platform_tenant_id=target_tid,
                target_tenant_id=target_tid,
                action="inspect_users",
                reason="Unauthorized attempt",
            ):
                pass

        # Inactive super_admin membership must also be denied
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, platform_tid)
            conn.execute(
                text("UPDATE memberships SET is_active = false WHERE user_id = :uid"),
                {"uid": str(super_admin_uid)},
            )
        with pytest.raises(PermissionError):
            with enter_platform_admin_context(
                actor_user_id=super_admin_uid,
                platform_tenant_id=platform_tid,
                target_tenant_id=target_tid,
                action="inspect_users",
                reason="Inactive operator check",
            ):
                pass
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, platform_tid)
            conn.execute(
                text("UPDATE memberships SET is_active = true WHERE user_id = :uid"),
                {"uid": str(super_admin_uid)},
            )

        # Active super_admin succeeds, reads target tenant, and target tenant can view audit entry
        with enter_platform_admin_context(
            actor_user_id=super_admin_uid,
            platform_tenant_id=platform_tid,
            target_tenant_id=target_tid,
            action="inspect_users",
            reason="Support verification",
        ) as pconn:
            emails = pconn.execute(text("SELECT email FROM users")).scalars().all()
            assert emails == ["tpo@audit.edu"]

        with app_engine.connect() as conn:
            with conn.begin():
                set_tenant_context(conn, target_tid)
                logs = conn.execute(
                    text("SELECT tenant_id, actor_id, actor_role, action, reason FROM audit_logs")
                ).mappings().all()
                assert len(logs) == 1
                assert logs[0]["tenant_id"] == target_tid
                assert logs[0]["actor_id"] == super_admin_uid
                assert logs[0]["actor_role"] == "super_admin"
                assert logs[0]["action"] == "inspect_users"
                assert logs[0]["reason"] == "Support verification"
    finally:
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, target_tid)
            conn.execute(text("DELETE FROM audit_logs WHERE tenant_id = :tid"), {"tid": str(target_tid)})
            conn.execute(text("DELETE FROM memberships WHERE tenant_id = :tid"), {"tid": str(target_tid)})
            conn.execute(text("DELETE FROM users WHERE tenant_id = :tid"), {"tid": str(target_tid)})
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(target_tid)})
            if platform_tid and super_admin_uid:
                set_tenant_context(conn, platform_tid)
                conn.execute(text("DELETE FROM memberships WHERE user_id = :uid"), {"uid": str(super_admin_uid)})
                conn.execute(text("DELETE FROM users WHERE id = :uid"), {"uid": str(super_admin_uid)})
        migrator_engine.dispose()
        app_engine.dispose()


def test_no_tenant_or_platform_context_leaks_across_pooled_connections() -> None:
    """Reusing a single pooled connection after commit or rollback must retain zero tenant context."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    app_pool = create_engine(settings.database_url, pool_size=1, max_overflow=0, future=True)
    platform_pool = create_engine(settings.platform_database_url, pool_size=1, max_overflow=0, future=True)

    tid = uuid.uuid4()
    uid = uuid.uuid4()
    platform_tid = None
    super_admin_uid = None

    try:
        platform_tid, super_admin_uid = bootstrap_super_admin(
            migration_database_url=settings.migration_database_url,
            email=f"pool-{uuid.uuid4().hex[:8]}@prepai.local",
            full_name="Pool Super",
            password="VeryStrongSuperAdminPassword123!",
        )

        with migrator_engine.begin() as conn:
            conn.execute(
                text("INSERT INTO tenants (id, slug, name) VALUES (:id, :slug, :name)"),
                {"id": str(tid), "slug": f"pool-{tid.hex[:8]}", "name": "Pool Uni"},
            )
            set_tenant_context(conn, tid)
            conn.execute(
                text(
                    "INSERT INTO users (id, tenant_id, email, full_name, password_hash) "
                    "VALUES (:id, :tid, :email, :name, :pw)"
                ),
                {
                    "id": str(uid),
                    "tid": str(tid),
                    "email": "pooled@uni.edu",
                    "name": "Pooled",
                    "pw": hash_password("StrongPass123!"),
                },
            )

        # 1. App pool reuse after commit & after rollback
        with app_pool.begin() as conn:
            set_tenant_context(conn, tid)
            assert len(conn.execute(text("SELECT id FROM users")).all()) == 1

        with app_pool.begin() as conn:
            assert conn.execute(text("SELECT current_setting('app.current_tenant_id', true)")).scalar_one() in (None, "")
            assert conn.execute(text("SELECT id FROM users")).all() == []

        try:
            with app_pool.begin() as conn:
                set_tenant_context(conn, tid)
                assert len(conn.execute(text("SELECT id FROM users")).all()) == 1
                raise RuntimeError("trigger rollback")
        except RuntimeError:
            pass

        with app_pool.begin() as conn:
            assert conn.execute(text("SELECT current_setting('app.current_tenant_id', true)")).scalar_one() in (None, "")
            assert conn.execute(text("SELECT id FROM users")).all() == []

        # 2. Platform pool reuse after commit & after rollback
        with enter_platform_admin_context(
            actor_user_id=super_admin_uid,
            platform_tenant_id=platform_tid,
            target_tenant_id=tid,
            action="pool_test",
            reason="commit leak test",
            platform_engine=platform_pool,
        ) as pconn:
            assert len(pconn.execute(text("SELECT id FROM users")).all()) == 1

        with platform_pool.begin() as conn:
            assert conn.execute(text("SELECT current_setting('app.current_tenant_id', true)")).scalar_one() in (None, "")
            assert conn.execute(text("SELECT id FROM users")).all() == []

        try:
            with enter_platform_admin_context(
                actor_user_id=super_admin_uid,
                platform_tenant_id=platform_tid,
                target_tenant_id=tid,
                action="pool_test_rb",
                reason="rollback leak test",
                platform_engine=platform_pool,
            ) as pconn:
                assert len(pconn.execute(text("SELECT id FROM users")).all()) == 1
                raise RuntimeError("trigger platform rollback")
        except RuntimeError:
            pass

        with platform_pool.begin() as conn:
            assert conn.execute(text("SELECT current_setting('app.current_tenant_id', true)")).scalar_one() in (None, "")
            assert conn.execute(text("SELECT id FROM users")).all() == []
    finally:
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, tid)
            conn.execute(text("DELETE FROM audit_logs WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM users WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})
            if platform_tid and super_admin_uid:
                set_tenant_context(conn, platform_tid)
                conn.execute(text("DELETE FROM memberships WHERE user_id = :uid"), {"uid": str(super_admin_uid)})
                conn.execute(text("DELETE FROM users WHERE id = :uid"), {"uid": str(super_admin_uid)})
        app_pool.dispose()
        platform_pool.dispose()
        migrator_engine.dispose()


def test_rls_isolation_and_fail_closed_across_slice_1_2_tables() -> None:
    """As prepai_app, unset context returns 0 rows and Tenant B cannot see Tenant A across all 4 tables."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    app_engine = create_engine(settings.database_url, future=True)

    ta, tb = uuid.uuid4(), uuid.uuid4()
    ua, ub = uuid.uuid4(), uuid.uuid4()

    try:
        with migrator_engine.begin() as conn:
            conn.execute(
                text("INSERT INTO tenants (id, slug, name) VALUES (:id, :slug, :name)"),
                {"id": str(ta), "slug": f"iso-a-{ta.hex[:8]}", "name": "Iso A"},
            )
            conn.execute(
                text("INSERT INTO tenants (id, slug, name) VALUES (:id, :slug, :name)"),
                {"id": str(tb), "slug": f"iso-b-{tb.hex[:8]}", "name": "Iso B"},
            )
            for tid, uid, email in ((ta, ua, "a@iso.edu"), (tb, ub, "b@iso.edu")):
                set_tenant_context(conn, tid)
                conn.execute(
                    text(
                        "INSERT INTO users (id, tenant_id, email, full_name, password_hash) "
                        "VALUES (:id, :tid, :email, 'User', :pw)"
                    ),
                    {"id": str(uid), "tid": str(tid), "email": email, "pw": hash_password("StrongPass123!")},
                )
                conn.execute(
                    text(
                        "INSERT INTO memberships (id, tenant_id, user_id, role) "
                        "VALUES (:id, :tid, :uid, 'student')"
                    ),
                    {"id": str(uuid.uuid4()), "tid": str(tid), "uid": str(uid)},
                )
                conn.execute(
                    text(
                        "INSERT INTO consent_records (id, tenant_id, user_id, purpose, granted, policy_version) "
                        "VALUES (:id, :tid, :uid, 'core', true, 'v1')"
                    ),
                    {"id": str(uuid.uuid4()), "tid": str(tid), "uid": str(uid)},
                )
                conn.execute(
                    text(
                        "INSERT INTO audit_logs (id, tenant_id, actor_id, actor_role, action, reason) "
                        "VALUES (:id, :tid, :uid, 'student', 'seeded', 'test')"
                    ),
                    {"id": str(uuid.uuid4()), "tid": str(tid), "uid": str(uid)},
                )

        # Unset context fails closed
        with app_engine.begin() as conn:
            for tbl in ("users", "memberships", "consent_records", "audit_logs"):
                assert conn.execute(text(f"SELECT id FROM {tbl}")).all() == []

        # Tenant B sees only Tenant B
        with app_engine.begin() as conn:
            set_tenant_context(conn, tb)
            for tbl in ("users", "memberships", "consent_records", "audit_logs"):
                tids = set(conn.execute(text(f"SELECT tenant_id FROM {tbl}")).scalars().all())
                assert tids == {tb}
    finally:
        with migrator_engine.begin() as conn:
            for tid in (ta, tb):
                set_tenant_context(conn, tid)
                for tbl in ("audit_logs", "consent_records", "memberships", "users"):
                    conn.execute(text(f"DELETE FROM {tbl} WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM tenants WHERE id IN (:a, :b)"), {"a": str(ta), "b": str(tb)})
        migrator_engine.dispose()
        app_engine.dispose()


def test_bootstrap_super_admin_rejects_app_role() -> None:
    """bootstrap_super_admin must refuse execution when passed a prepai_app connection URL."""
    settings = get_settings()
    with pytest.raises(PermissionError):
        bootstrap_super_admin(
            migration_database_url=settings.database_url,
            email="forged@prepai.local",
            full_name="Forged",
            password="VeryStrongSuperAdminPassword123!",
        )
