"""Slice 1.3a TDD tests: request/security log redaction, unknown-tenant security log, and audit write throttling."""

from __future__ import annotations

import logging
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import set_tenant_context
from app.main import create_app


def test_request_logs_never_record_cookies_auth_headers_or_auth_bodies(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """HTTP and security logs must never capture Authorization headers, cookies, or passwords."""
    settings = get_settings()
    app = create_app(settings=settings.model_copy(update={"app_env": "development"}))
    caplog.set_level(logging.DEBUG)

    secret_bearer = "SuperSecretJwtPayloadToken123456"
    secret_cookie = "SuperSecretRefreshCookieValue987654"
    secret_password = "MySecretLoginPassword999!"

    with TestClient(app) as client:
        client.post(
            "/api/v1/auth/login",
            headers={
                "Authorization": f"Bearer {secret_bearer}",
                "Cookie": f"prepai_refresh={secret_cookie}",
            },
            json={
                "tenant_slug": "no-such-tenant",
                "email": "user@example.com",
                "password": secret_password,
            },
        )
        client.get(
            "/api/v1/auth/me",
            headers={
                "Authorization": f"Bearer {secret_bearer}",
                "Cookie": f"prepai_refresh={secret_cookie}",
            },
        )

    assert secret_bearer not in caplog.text
    assert secret_cookie not in caplog.text
    assert secret_password not in caplog.text


def test_unknown_tenant_uses_security_log_and_known_tenant_failed_login_audit_rate_limited(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Unknown-tenant login failures log to prepai.security (0 audit_logs rows); known-tenant failures throttle DB audit writes."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    tid = uuid.uuid4()
    slug = f"audlim-{tid.hex[:8]}"

    try:
        with migrator_engine.begin() as conn:
            conn.execute(
                text("INSERT INTO tenants (id, slug, name) VALUES (:id, :slug, :name)"),
                {"id": str(tid), "slug": slug, "name": "Audit Limit Uni"},
            )
            set_tenant_context(conn, tid)
            conn.execute(
                text(
                    "INSERT INTO users (id, tenant_id, email, full_name, password_hash, is_email_verified) "
                    "VALUES (:id, :tid, 'target@aud.edu', 'Target', :pw, true)"
                ),
                {"id": str(uuid.uuid4()), "tid": str(tid), "pw": hash_password("CorrectPass123!")},
            )

        app = create_app(
            settings=settings.model_copy(
                update={
                    "app_env": "test",
                    "login_rate_limit_max_attempts": 20,
                    "audit_failed_login_max_per_window": 3,
                    "audit_failed_login_window_seconds": 60,
                }
            )
        )
        caplog.set_level(logging.INFO, logger="prepai.security")

        with TestClient(app) as client:
            # 1. Unknown tenant writes 0 audit_logs rows, logs to prepai.security
            r_unk = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": "completely-unknown-uni", "email": "x@y.com", "password": "BadPassword123!"},
            )
            assert r_unk.status_code == 401
            assert any(rec.name == "prepai.security" and "unknown_tenant" in rec.getMessage() for rec in caplog.records)

            # 2. Flood 8 failed logins against known tenant -> DB audit_logs capped at 3
            for _ in range(8):
                r_bad = client.post(
                    "/api/v1/auth/login",
                    json={"tenant_slug": slug, "email": "target@aud.edu", "password": "WrongPassword123!"},
                )
                assert r_bad.status_code == 401

        with migrator_engine.connect() as conn:
            set_tenant_context(conn, tid)
            count = conn.execute(
                text("SELECT count(*) FROM audit_logs WHERE action = 'login_failed'")
            ).scalar_one()
            assert count == 3
    finally:
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, tid)
            conn.execute(text("DELETE FROM audit_logs WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM users WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})
        migrator_engine.dispose()
