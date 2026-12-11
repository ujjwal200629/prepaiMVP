"""Slice 1.2 test stubs for generic login error contract (HTTP login arrives in Slice 1.3)."""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import create_engine, text

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import set_tenant_context
from app.domains.auth.service import InvalidCredentialsError, verify_tenant_login_credentials


def test_generic_login_error_identical_across_unknown_tenant_unknown_email_and_wrong_password() -> None:
    """Unknown tenant, unknown email, and wrong password must emit identical generic error."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    app_engine = create_engine(settings.database_url, future=True)

    tid = uuid.uuid4()
    uid = uuid.uuid4()
    slug = f"login-{tid.hex[:8]}"

    try:
        with migrator_engine.begin() as conn:
            conn.execute(
                text("INSERT INTO tenants (id, slug, name) VALUES (:id, :slug, :name)"),
                {"id": str(tid), "slug": slug, "name": "Login Uni"},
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
                    "email": "student@login.edu",
                    "name": "Student",
                    "pw": hash_password("CorrectPassword123!"),
                },
            )

        with app_engine.connect() as conn:
            # 1. Valid credentials succeed
            authed = verify_tenant_login_credentials(
                conn, tenant_slug=slug, email="Student@Login.edu", password="CorrectPassword123!"
            )
            assert authed.user_id == uid
            assert authed.tenant_id == tid

            # 2. Unknown tenant, unknown email, and wrong password raise identical message & code
            errors: list[tuple[str, str]] = []
            for attempt_slug, attempt_email, attempt_pw in (
                ("nonexistent-uni", "student@login.edu", "CorrectPassword123!"),
                (slug, "nobody@login.edu", "CorrectPassword123!"),
                (slug, "student@login.edu", "WrongPassword123!"),
            ):
                with pytest.raises(InvalidCredentialsError) as exc_info:
                    verify_tenant_login_credentials(
                        conn,
                        tenant_slug=attempt_slug,
                        email=attempt_email,
                        password=attempt_pw,
                    )
                errors.append((exc_info.value.code, str(exc_info.value)))

            assert len(set(errors)) == 1
            assert errors[0] == ("INVALID_CREDENTIALS", "Invalid credentials.")

            # 3. Soft-deleted user also produces identical error
            with migrator_engine.begin() as mconn:
                set_tenant_context(mconn, tid)
                mconn.execute(
                    text("UPDATE users SET deleted_at = now() WHERE id = :id"),
                    {"id": str(uid)},
                )
            with pytest.raises(InvalidCredentialsError) as deleted_exc:
                verify_tenant_login_credentials(
                    conn, tenant_slug=slug, email="student@login.edu", password="CorrectPassword123!"
                )
            assert (deleted_exc.value.code, str(deleted_exc.value)) == errors[0]
    finally:
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, tid)
            conn.execute(text("DELETE FROM users WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})
        migrator_engine.dispose()
        app_engine.dispose()
