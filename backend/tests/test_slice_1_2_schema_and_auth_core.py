"""Slice 1.2 TDD tests: migration, Argon2id-only storage, email uniqueness, and append-only tables."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError, ProgrammingError

from app.core.config import get_settings
from app.core.security import hash_password, verify_password
from app.db.rls import find_unprotected_tenant_tables
from app.db.session import set_tenant_context


BACKEND_DIR = Path(__file__).resolve().parents[1]


def _alembic_config(migration_url: str) -> Config:
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", migration_url)
    return cfg


def test_slice_1_2_migration_up_down_up_and_rls_meta_check() -> None:
    """Slice 1.2 migration upgrades/downgrades cleanly and satisfies RLS meta-check."""
    settings = get_settings()
    cfg = _alembic_config(settings.migration_database_url)

    command.upgrade(cfg, "head")
    command.downgrade(cfg, "0001_slice_1_1")
    command.upgrade(cfg, "head")

    migrator_engine = create_engine(settings.migration_database_url, future=True)
    try:
        with migrator_engine.connect() as conn:
            assert find_unprotected_tenant_tables(conn) == []
            owners = conn.execute(
                text(
                    """
                    SELECT tablename, tableowner
                    FROM pg_tables
                    WHERE schemaname = 'public'
                      AND tablename IN ('users', 'memberships', 'consent_records', 'audit_logs')
                    """
                )
            ).mappings().all()
            assert len(owners) == 4
            assert all(row["tableowner"] == "prepai_migrator" for row in owners)
    finally:
        migrator_engine.dispose()


def test_argon2id_hashing_and_db_check_constraint() -> None:
    """Only Argon2id hashes verify and pass the database CHECK constraint."""
    hashed = hash_password("StrongPass123!")
    assert hashed.startswith("$argon2id$")
    assert verify_password("StrongPass123!", hashed) is True
    assert verify_password("WrongPass123!", hashed) is False

    # Reject non-Argon2id hashes (bcrypt, sha256, plaintext) cleanly
    assert verify_password("secret", "$2b$12$abcdefghijklmnopqrstuuABCDEFGHIJKLMNOPQRSTUVWXYZ01234") is False
    assert verify_password("secret", "plaintext-secret") is False

    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    tid = uuid.uuid4()
    try:
        with migrator_engine.begin() as conn:
            conn.execute(
                text("INSERT INTO tenants (id, slug, name) VALUES (:id, :slug, :name)"),
                {"id": str(tid), "slug": f"arg-{tid.hex[:8]}", "name": "Argon Uni"},
            )
            set_tenant_context(conn, tid)
            with pytest.raises(IntegrityError):
                conn.execute(
                    text(
                        """
                        INSERT INTO users (id, tenant_id, email, full_name, password_hash)
                        VALUES (:id, :tid, :email, :name, :pw)
                        """
                    ),
                    {
                        "id": str(uuid.uuid4()),
                        "tid": str(tid),
                        "email": "bad@uni.edu",
                        "name": "Bad Hash",
                        "pw": "$2b$12$notargon2idhash",
                    },
                )
    finally:
        with migrator_engine.begin() as conn:
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})
        migrator_engine.dispose()


def test_email_uniqueness_per_tenant_case_insensitive_and_soft_delete() -> None:
    """Emails are unique case-insensitively per active tenant, reusable across tenants or after soft delete."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    app_engine = create_engine(settings.database_url, future=True)

    t1, t2 = uuid.uuid4(), uuid.uuid4()
    u1, u2, u3 = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    pw = hash_password("SecurePass123!")

    try:
        with migrator_engine.begin() as conn:
            conn.execute(
                text("INSERT INTO tenants (id, slug, name) VALUES (:id, :slug, :name)"),
                {"id": str(t1), "slug": f"t1-{t1.hex[:8]}", "name": "Tenant 1"},
            )
            conn.execute(
                text("INSERT INTO tenants (id, slug, name) VALUES (:id, :slug, :name)"),
                {"id": str(t2), "slug": f"t2-{t2.hex[:8]}", "name": "Tenant 2"},
            )

        with app_engine.begin() as conn:
            set_tenant_context(conn, t1)
            conn.execute(
                text(
                    "INSERT INTO users (id, tenant_id, email, full_name, password_hash) "
                    "VALUES (:id, :tid, :email, :name, :pw)"
                ),
                {"id": str(u1), "tid": str(t1), "email": "Priya@Uni.edu", "name": "Priya", "pw": pw},
            )

        # Case-insensitive duplicate in same tenant must fail
        with pytest.raises(IntegrityError):
            with app_engine.begin() as conn:
                set_tenant_context(conn, t1)
                conn.execute(
                    text(
                        "INSERT INTO users (id, tenant_id, email, full_name, password_hash) "
                        "VALUES (:id, :tid, :email, :name, :pw)"
                    ),
                    {"id": str(uuid.uuid4()), "tid": str(t1), "email": "priya@uni.edu", "name": "Dup", "pw": pw},
                )

        # Same email in Tenant 2 must succeed
        with app_engine.begin() as conn:
            set_tenant_context(conn, t2)
            conn.execute(
                text(
                    "INSERT INTO users (id, tenant_id, email, full_name, password_hash) "
                    "VALUES (:id, :tid, :email, :name, :pw)"
                ),
                {"id": str(u2), "tid": str(t2), "email": "priya@uni.edu", "name": "Priya T2", "pw": pw},
            )

        # Soft-deleting user in Tenant 1 allows re-registering same email in Tenant 1
        with app_engine.begin() as conn:
            set_tenant_context(conn, t1)
            conn.execute(
                text("UPDATE users SET deleted_at = :ts WHERE id = :id"),
                {"ts": datetime.now(timezone.utc), "id": str(u1)},
            )
            conn.execute(
                text(
                    "INSERT INTO users (id, tenant_id, email, full_name, password_hash) "
                    "VALUES (:id, :tid, :email, :name, :pw)"
                ),
                {"id": str(u3), "tid": str(t1), "email": "priya@uni.edu", "name": "Priya Rejoined", "pw": pw},
            )
    finally:
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, t1)
            conn.execute(text("DELETE FROM users WHERE tenant_id = :tid"), {"tid": str(t1)})
            set_tenant_context(conn, t2)
            conn.execute(text("DELETE FROM users WHERE tenant_id = :tid"), {"tid": str(t2)})
            conn.execute(text("DELETE FROM tenants WHERE id IN (:a, :b)"), {"a": str(t1), "b": str(t2)})
        migrator_engine.dispose()
        app_engine.dispose()


def test_consent_records_and_audit_logs_are_append_only_for_app_role() -> None:
    """prepai_app may SELECT/INSERT consent_records and audit_logs, never UPDATE/DELETE."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    app_engine = create_engine(settings.database_url, future=True)
    tid = uuid.uuid4()
    uid = uuid.uuid4()
    cid_grant, cid_revoke = uuid.uuid4(), uuid.uuid4()
    aid = uuid.uuid4()

    try:
        with migrator_engine.begin() as conn:
            conn.execute(
                text("INSERT INTO tenants (id, slug, name) VALUES (:id, :slug, :name)"),
                {"id": str(tid), "slug": f"app-{tid.hex[:8]}", "name": "Append Uni"},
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
                    "email": "student@append.edu",
                    "name": "Student",
                    "pw": hash_password("SecurePass123!"),
                },
            )

        with app_engine.begin() as conn:
            set_tenant_context(conn, tid)
            # Consent grant + withdrawal as new row
            conn.execute(
                text(
                    "INSERT INTO consent_records (id, tenant_id, user_id, purpose, granted, policy_version) "
                    "VALUES (:id, :tid, :uid, 'core_analytics', true, 'v1')"
                ),
                {"id": str(cid_grant), "tid": str(tid), "uid": str(uid)},
            )
            conn.execute(
                text(
                    "INSERT INTO consent_records (id, tenant_id, user_id, purpose, granted, policy_version) "
                    "VALUES (:id, :tid, :uid, 'core_analytics', false, 'v1')"
                ),
                {"id": str(cid_revoke), "tid": str(tid), "uid": str(uid)},
            )
            consents = conn.execute(
                text("SELECT granted FROM consent_records WHERE user_id = :uid ORDER BY recorded_at ASC"),
                {"uid": str(uid)},
            ).scalars().all()
            assert consents == [True, False]

            # Audit log insert & read
            conn.execute(
                text(
                    "INSERT INTO audit_logs (id, tenant_id, actor_id, actor_role, action, reason) "
                    "VALUES (:id, :tid, :aid, 'student', 'consent_updated', 'user action')"
                ),
                {"id": str(aid), "tid": str(tid), "aid": str(uid)},
            )
            assert (
                conn.execute(
                    text("SELECT action FROM audit_logs WHERE id = :id"),
                    {"id": str(aid)},
                ).scalar_one()
                == "consent_updated"
            )

        # UPDATE / DELETE on consent_records and audit_logs must be denied
        for stmt, params in (
            ("UPDATE consent_records SET granted = false WHERE id = :id", {"id": str(cid_grant)}),
            ("DELETE FROM consent_records WHERE id = :id", {"id": str(cid_grant)}),
            ("UPDATE audit_logs SET action = 'tampered' WHERE id = :id", {"id": str(aid)}),
            ("DELETE FROM audit_logs WHERE id = :id", {"id": str(aid)}),
        ):
            with pytest.raises(ProgrammingError) as exc_info:
                with app_engine.begin() as conn:
                    set_tenant_context(conn, tid)
                    conn.execute(text(stmt), params)
            assert isinstance(exc_info.value.orig, psycopg.errors.InsufficientPrivilege)
    finally:
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, tid)
            conn.execute(text("DELETE FROM audit_logs WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM consent_records WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM users WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})
        migrator_engine.dispose()
        app_engine.dispose()
