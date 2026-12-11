"""Slice 1.3a TDD tests: self-registration domain allowlist, equalized timing, OTP verification, and EmailSender."""

from __future__ import annotations

import logging
import time
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.core.config import get_settings
from app.db.session import set_tenant_context
from app.domains.auth.email_sender import ConsoleEmailSender
from app.main import create_app


def test_register_allowlisted_domain_and_otp_logging_rules(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Allowlisted domain registers unverified student, emits SIMULATED OTP in dev only, never outside dev."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    tid = uuid.uuid4()
    slug = f"reg-{tid.hex[:8]}"
    email = f"priya@{slug}.edu.in"

    try:
        with migrator_engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO tenants (id, slug, name, allowed_domains) "
                    "VALUES (:id, :slug, :name, :domains)"
                ),
                {"id": str(tid), "slug": slug, "name": "Reg Uni", "domains": [f"{slug}.edu.in"]},
            )

        # 1. Outside development (APP_ENV=test), raw OTP must NEVER appear in logs
        sent_messages: list[tuple[str, str]] = []

        class SpyConsoleSender(ConsoleEmailSender):
            def send_otp(self, *, to_email: str, otp_code: str, tenant_slug: str, app_env: str) -> None:
                sent_messages.append((to_email, otp_code))
                super().send_otp(to_email=to_email, otp_code=otp_code, tenant_slug=tenant_slug, app_env=app_env)

        test_app = create_app(
            settings=settings.model_copy(update={"app_env": "test"}),
            email_sender=SpyConsoleSender(),
        )
        caplog.set_level(logging.INFO)
        with TestClient(test_app) as client:
            resp = client.post(
                "/api/v1/auth/register",
                json={
                    "tenant_slug": slug,
                    "email": email,
                    "full_name": "Priya Sharma",
                    "password": "StrongStudentPassword123!",
                },
            )
        assert resp.status_code == 202
        assert resp.json() == {"message": "If eligible, a verification code has been sent."}
        assert len(sent_messages) == 1
        otp_code = sent_messages[0][1]
        assert len(otp_code) == 6 and otp_code.isdigit()
        assert otp_code not in caplog.text

        # 2. Development mode logs OTP clearly labelled SIMULATED
        caplog.clear()
        dev_app = create_app(
            settings=settings.model_copy(update={"app_env": "development"}),
            email_sender=ConsoleEmailSender(),
        )
        with TestClient(dev_app) as client:
            resp2 = client.post(
                "/api/v1/auth/register",
                json={
                    "tenant_slug": slug,
                    "email": f"amit@{slug}.edu.in",
                    "full_name": "Amit",
                    "password": "StrongStudentPassword123!",
                },
            )
        assert resp2.status_code == 202
        assert "SIMULATED" in caplog.text
    finally:
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, tid)
            conn.execute(text("DELETE FROM audit_logs WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM email_otps WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM memberships WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM users WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})
        migrator_engine.dispose()


def test_register_no_enumeration_equalized_timing_and_password_policy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """New user, existing user, disallowed domain, unknown tenant, and platform tenant return identical 202 with equal Argon2id+HMAC work (best-effort)."""
    import app.domains.auth.service as auth_service_mod

    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    tid = uuid.uuid4()
    slug = f"tim-{tid.hex[:8]}"
    allowed_email = f"student@{slug}.edu.in"

    try:
        with migrator_engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO tenants (id, slug, name, allowed_domains) "
                    "VALUES (:id, :slug, :name, :domains)"
                ),
                {"id": str(tid), "slug": slug, "name": "Timing Uni", "domains": [f"{slug}.edu.in"]},
            )

        app = create_app(settings=settings.model_copy(update={"app_env": "test"}))
        with TestClient(app) as client:
            # Short password rejected by schema policy (< 12 chars)
            short_resp = client.post(
                "/api/v1/auth/register",
                json={
                    "tenant_slug": slug,
                    "email": allowed_email,
                    "full_name": "Short",
                    "password": "TooShort12!",
                },
            )
            assert short_resp.status_code == 422

            hash_calls: list[str] = []
            otp_hmac_calls: list[str] = []
            orig_hash_pw = auth_service_mod.hash_password
            orig_hash_otp = auth_service_mod.hash_otp_code

            def spy_hash_pw(pw: str) -> str:
                hash_calls.append("hash")
                return orig_hash_pw(pw)

            def spy_hash_otp(**kwargs) -> str:
                otp_hmac_calls.append("hmac")
                return orig_hash_otp(**kwargs)

            monkeypatch.setattr(auth_service_mod, "hash_password", spy_hash_pw)
            monkeypatch.setattr(auth_service_mod, "hash_otp_code", spy_hash_otp)

            cases = [
                (slug, allowed_email),                      # new valid user
                (slug, allowed_email),                      # existing user
                (slug, "outsider@gmail.com"),               # disallowed domain
                ("missing-tenant-slug", allowed_email),     # unknown tenant
                ("prepai-platform", "intruder@prepai.in"),  # reserved platform tenant
            ]
            payloads: list[dict[str, str]] = []
            for idx, (t_slug, mail) in enumerate(cases):
                before_pw = len(hash_calls)
                before_hmac = len(otp_hmac_calls)
                r = client.post(
                    "/api/v1/auth/register",
                    json={
                        "tenant_slug": t_slug,
                        "email": mail,
                        "full_name": "Candidate",
                        "password": "StrongStudentPassword123!",
                    },
                )
                assert r.status_code == 202
                payloads.append(r.json())
                assert len(hash_calls) - before_pw == 1, f"Case {idx} skipped Argon2id work"
                assert len(otp_hmac_calls) - before_hmac >= 1, f"Case {idx} skipped OTP HMAC work"

            assert all(p == {"message": "If eligible, a verification code has been sent."} for p in payloads)

        # Disallowed email must not be inserted
        with migrator_engine.connect() as conn:
            set_tenant_context(conn, tid)
            emails = conn.execute(text("SELECT email FROM users")).scalars().all()
            assert emails == [allowed_email]
    finally:
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, tid)
            conn.execute(text("DELETE FROM audit_logs WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM email_otps WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM memberships WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM users WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})
        migrator_engine.dispose()


def test_verify_otp_single_use_attempt_limit_expiry_and_generic_errors() -> None:
    """OTP verification enforces single-use, 5-attempt lockout, expiry, and zero user enumeration."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    tid = uuid.uuid4()
    slug = f"otp-{tid.hex[:8]}"
    email = f"verify@{slug}.edu.in"
    captured: list[str] = []

    class CaptureSender(ConsoleEmailSender):
        def send_otp(self, *, to_email: str, otp_code: str, tenant_slug: str, app_env: str) -> None:
            captured.append(otp_code)

    try:
        with migrator_engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO tenants (id, slug, name, allowed_domains) "
                    "VALUES (:id, :slug, :name, :domains)"
                ),
                {"id": str(tid), "slug": slug, "name": "OTP Uni", "domains": [f"{slug}.edu.in"]},
            )

        app = create_app(
            settings=settings.model_copy(update={"app_env": "test"}),
            email_sender=CaptureSender(),
        )
        with TestClient(app) as client:
            client.post(
                "/api/v1/auth/register",
                json={
                    "tenant_slug": slug,
                    "email": email,
                    "full_name": "OTP User",
                    "password": "StrongStudentPassword123!",
                },
            )
            real_otp = captured[-1]

            # 1. Generic error identical across unknown tenant, unknown email, and wrong OTP
            errs: list[tuple[str, str]] = []
            for s, m, c in (
                ("no-such-uni", email, real_otp),
                (slug, f"nobody@{slug}.edu.in", real_otp),
                (slug, email, "000000"),
            ):
                r = client.post(
                    "/api/v1/auth/verify-otp",
                    json={"tenant_slug": s, "email": m, "otp_code": c},
                )
                assert r.status_code == 400
                body = r.json()["error"]
                errs.append((body["code"], body["message"]))
            assert len(set(errs)) == 1
            assert errs[0] == ("INVALID_OTP", "Invalid or expired verification code.")

            # 2. Exhaust remaining 4 attempts -> 5th failure locks OTP even for real code
            for _ in range(4):
                r = client.post(
                    "/api/v1/auth/verify-otp",
                    json={"tenant_slug": slug, "email": email, "otp_code": "111111"},
                )
                assert r.status_code == 400

            locked = client.post(
                "/api/v1/auth/verify-otp",
                json={"tenant_slug": slug, "email": email, "otp_code": real_otp},
            )
            assert locked.status_code == 400

            # 3. Re-register triggers fresh OTP (invalidating prior) -> verify succeeds once -> replay fails
            client.post(
                "/api/v1/auth/register",
                json={
                    "tenant_slug": slug,
                    "email": email,
                    "full_name": "OTP User",
                    "password": "StrongStudentPassword123!",
                },
            )
            fresh_otp = captured[-1]
            ok = client.post(
                "/api/v1/auth/verify-otp",
                json={"tenant_slug": slug, "email": email, "otp_code": fresh_otp},
            )
            assert ok.status_code == 200
            assert ok.json() == {"verified": True}

            replay = client.post(
                "/api/v1/auth/verify-otp",
                json={"tenant_slug": slug, "email": email, "otp_code": fresh_otp},
            )
            assert replay.status_code == 400

            # 4. Expired OTP fails even if code matches
            client.post(
                "/api/v1/auth/register",
                json={
                    "tenant_slug": slug,
                    "email": f"exp@{slug}.edu.in",
                    "full_name": "Exp User",
                    "password": "StrongStudentPassword123!",
                },
            )
            exp_otp = captured[-1]
            with migrator_engine.begin() as conn:
                set_tenant_context(conn, tid)
                conn.execute(
                    text("UPDATE email_otps SET expires_at = :past"),
                    {"past": datetime.now(timezone.utc) - timedelta(minutes=1)},
                )
            exp_resp = client.post(
                "/api/v1/auth/verify-otp",
                json={"tenant_slug": slug, "email": f"exp@{slug}.edu.in", "otp_code": exp_otp},
            )
            assert exp_resp.status_code == 400
    finally:
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, tid)
            conn.execute(text("DELETE FROM audit_logs WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM email_otps WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM memberships WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM users WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})
        migrator_engine.dispose()
