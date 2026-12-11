"""Slice 1.3a TDD tests: 0004 migration, SECURITY DEFINER meta-test, and OTP HMAC key rotation."""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from pydantic import ValidationError
from sqlalchemy import create_engine, text

from app.core.config import Settings, get_settings
from app.core.security import hash_otp_code, verify_otp_code
from app.db.rls import find_unsafe_security_definer_functions, find_unprotected_tenant_tables


BACKEND_DIR = Path(__file__).resolve().parents[1]


def _alembic_config(migration_url: str) -> Config:
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", migration_url)
    return cfg


def test_0004_migration_up_down_up_and_rls_meta_check() -> None:
    """0004 upgrades/downgrades cleanly and maintains ENABLE+FORCE RLS on all tenant_id tables."""
    settings = get_settings()
    cfg = _alembic_config(settings.migration_database_url)

    command.upgrade(cfg, "head")
    command.downgrade(cfg, "0003_slice_1_2_hardening")
    command.upgrade(cfg, "head")

    migrator_engine = create_engine(settings.migration_database_url, future=True)
    try:
        with migrator_engine.connect() as conn:
            assert find_unprotected_tenant_tables(conn) == []
    finally:
        migrator_engine.dispose()


def test_all_security_definer_functions_hardened() -> None:
    """Meta-test: every SECURITY DEFINER function in public must have fixed search_path, migrator owner, no PUBLIC execute, and prepai_app-only execute."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    try:
        with migrator_engine.connect() as conn:
            unsafe = find_unsafe_security_definer_functions(conn)
            assert unsafe == []

        # Negative test: creating an unsafe SECURITY DEFINER function is detected
        with migrator_engine.connect() as neg_conn:
            trans = neg_conn.begin()
            try:
                neg_conn.execute(
                    text(
                        """
                        CREATE FUNCTION public._tmp_unsafe_fn()
                        RETURNS int
                        LANGUAGE sql
                        SECURITY DEFINER
                        AS $$ SELECT 1; $$;
                        """
                    )
                )
                detected = find_unsafe_security_definer_functions(neg_conn)
                assert any(row["function_name"] == "_tmp_unsafe_fn" for row in detected)
            finally:
                trans.rollback()
    finally:
        migrator_engine.dispose()


def test_separate_otp_hmac_secret_and_kid_rotation() -> None:
    """OTP HMAC key must differ from JWT secret in production and support kid rotation."""
    with pytest.raises(ValidationError):
        Settings(
            app_env="production",
            database_url="postgresql+psycopg://prepai_app:pw@127.0.0.1:5433/prepai_test",
            platform_database_url="postgresql+psycopg://prepai_platform:pw@127.0.0.1:5433/prepai_test",
            migration_database_url="postgresql+psycopg://prepai_migrator:pw@127.0.0.1:5433/prepai_test",
            jwt_secret_key="a" * 64,
            otp_active_kid="k1",
            otp_hmac_keys={"k1": "a" * 64},
        )

    keys = {"k1": "1" * 64, "k2": "2" * 64}
    digest_k1 = hash_otp_code(
        code="482913",
        context="tenant:user:email_verify",
        key_id="k1",
        keys=keys,
    )
    # After active kid rotates to k2, stored k1 digest still verifies against k1
    assert (
        verify_otp_code(
            code="482913",
            expected_hash=digest_k1,
            context="tenant:user:email_verify",
            key_id="k1",
            keys=keys,
        )
        is True
    )
    assert (
        verify_otp_code(
            code="482913",
            expected_hash=digest_k1,
            context="tenant:user:email_verify",
            key_id="k2",
            keys=keys,
        )
        is False
    )
