"""Slice 1.3b TDD tests: CSRF on cookie endpoints, RateLimiter w/ backoff, and anti-spoofing proxy trust."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import set_tenant_context
from app.main import create_app
from scripts.bootstrap_super_admin import bootstrap_super_admin


def _seed_student(migrator_engine, *, tenant_id: uuid.UUID, slug: str, email: str, pw: str) -> uuid.UUID:
    uid = uuid.uuid4()
    with migrator_engine.begin() as conn:
        conn.execute(
            text("INSERT INTO tenants (id, slug, name) VALUES (:id, :slug, :name)"),
            {"id": str(tenant_id), "slug": slug, "name": f"Uni {slug}"},
        )
        set_tenant_context(conn, tenant_id)
        conn.execute(
            text(
                "INSERT INTO users (id, tenant_id, email, full_name, password_hash, is_email_verified) "
                "VALUES (:id, :tid, :email, 'Student', :pw, true)"
            ),
            {"id": str(uid), "tid": str(tenant_id), "email": email, "pw": hash_password(pw)},
        )
        conn.execute(
            text(
                "INSERT INTO memberships (id, tenant_id, user_id, role) "
                "VALUES (:id, :tid, :uid, 'student')"
            ),
            {"id": str(uuid.uuid4()), "tid": str(tenant_id), "uid": str(uid)},
        )
    return uid


def test_csrf_enforced_on_cookie_endpoints_and_missing_origin_rejected() -> None:
    """Cookie endpoints (/refresh, /logout) reject missing Origin, bad Origin, missing/invalid/unsigned CSRF; header routes need none."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    tid = uuid.uuid4()
    slug = f"csrf-{tid.hex[:8]}"

    try:
        _seed_student(
            migrator_engine,
            tenant_id=tid,
            slug=slug,
            email="csrf@uni.edu",
            pw="StrongStudentPassword123!",
        )
        app = create_app(settings=settings.model_copy(update={"app_env": "test"}))
        with TestClient(app, base_url="https://testserver") as client:
            csrf_res = client.get("/api/v1/auth/csrf")
            assert csrf_res.status_code == 200
            assert "csrf_token" in csrf_res.json()
            assert "prepai_csrf" in csrf_res.cookies

            login = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "csrf@uni.edu", "password": "StrongStudentPassword123!"},
            )
            assert login.status_code == 200
            access_jwt = login.json()["access_token"]
            refresh_tok = login.cookies["prepai_refresh"]
            csrf_tok = login.cookies["prepai_csrf"]

            # 1. Missing Origin rejected even with valid CSRF cookie & header
            r_no_origin = client.post(
                "/api/v1/auth/refresh",
                headers={
                    "Cookie": f"prepai_refresh={refresh_tok}; prepai_csrf={csrf_tok}",
                    "X-CSRF-Token": csrf_tok,
                },
            )
            assert r_no_origin.status_code == 403

            # 2. Unlisted Origin rejected
            r_bad_origin = client.post(
                "/api/v1/auth/refresh",
                headers={
                    "Origin": "https://evil.example.com",
                    "Cookie": f"prepai_refresh={refresh_tok}; prepai_csrf={csrf_tok}",
                    "X-CSRF-Token": csrf_tok,
                },
            )
            assert r_bad_origin.status_code == 403

            # 3. Missing CSRF header or cookie rejected
            assert (
                client.post(
                    "/api/v1/auth/refresh",
                    headers={
                        "Origin": "http://localhost:3000",
                        "Cookie": f"prepai_refresh={refresh_tok}; prepai_csrf={csrf_tok}",
                    },
                ).status_code
                == 403
            )
            assert (
                client.post(
                    "/api/v1/auth/refresh",
                    headers={
                        "Origin": "http://localhost:3000",
                        "Cookie": f"prepai_refresh={refresh_tok}",
                        "X-CSRF-Token": csrf_tok,
                    },
                ).status_code
                == 403
            )

            # 4. Unsigned forged CSRF cookie matching forged header rejected
            assert (
                client.post(
                    "/api/v1/auth/refresh",
                    headers={
                        "Origin": "http://localhost:3000",
                        "Cookie": f"prepai_refresh={refresh_tok}; prepai_csrf=unsigned-forged-token",
                        "X-CSRF-Token": "unsigned-forged-token",
                    },
                ).status_code
                == 403
            )

            # 5. Logout also enforces Origin + signed CSRF
            assert (
                client.post(
                    "/api/v1/auth/logout",
                    headers={"Cookie": f"prepai_refresh={refresh_tok}; prepai_csrf={csrf_tok}", "X-CSRF-Token": csrf_tok},
                ).status_code
                == 403
            )

            # 6. Header-authenticated endpoint works with NO Origin and NO CSRF cookie/header
            consent_ok = client.post(
                "/api/v1/student/consent",
                headers={"Authorization": f"Bearer {access_jwt}"},
                json={"purpose": "core_analytics", "granted": True},
            )
            assert consent_ok.status_code == 201
    finally:
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, tid)
            conn.execute(text("DELETE FROM audit_logs WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM consent_records WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM refresh_sessions WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM memberships WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM users WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})
        migrator_engine.dispose()


def test_rate_limiter_per_ip_per_account_backoff_and_xff_spoof_ignored() -> None:
    """Rate limiter blocks with 429 + growing Retry-After, ignores spoofed X-Forwarded-For by default, and enforces stricter platform limits."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    tid = uuid.uuid4()
    slug = f"rl-{tid.hex[:8]}"
    sa_email = f"sa-rl-{uuid.uuid4().hex[:8]}@prepai.local"
    platform_tid = None
    sa_uid = None

    try:
        _seed_student(
            migrator_engine,
            tenant_id=tid,
            slug=slug,
            email="victim@uni.edu",
            pw="StrongStudentPassword123!",
        )
        platform_tid, sa_uid = bootstrap_super_admin(
            migration_database_url=settings.migration_database_url,
            email=sa_email,
            full_name="RL Super",
            password="VeryStrongSuperAdminPassword123!",
        )

        app = create_app(
            settings=settings.model_copy(
                update={
                    "app_env": "test",
                    "trust_proxy_headers": False,
                    "login_rate_limit_max_attempts": 3,
                    "login_rate_limit_window_seconds": 60,
                    "platform_login_rate_limit_max_attempts": 2,
                    "platform_login_rate_limit_window_seconds": 300,
                }
            )
        )
        with TestClient(app, base_url="https://testserver") as client:
            # 1. Spoofing X-Forwarded-For across 3 attempts still trips per-IP limit (3) on 4th attempt
            for i in range(3):
                r = client.post(
                    "/api/v1/auth/login",
                    headers={"X-Forwarded-For": f"203.0.113.{i + 1}"},
                    json={"tenant_slug": slug, "email": f"other{i}@uni.edu", "password": "WrongPassword123!"},
                )
                assert r.status_code == 401

            r_blocked_1 = client.post(
                "/api/v1/auth/login",
                headers={"X-Forwarded-For": "203.0.113.99"},
                json={"tenant_slug": slug, "email": "victim@uni.edu", "password": "StrongStudentPassword123!"},
            )
            assert r_blocked_1.status_code == 429
            retry_1 = int(r_blocked_1.headers["Retry-After"])
            assert retry_1 >= 1

            # Exponential backoff increases Retry-After on subsequent blocked hit
            r_blocked_2 = client.post(
                "/api/v1/auth/login",
                headers={"X-Forwarded-For": "203.0.113.100"},
                json={"tenant_slug": slug, "email": "victim@uni.edu", "password": "StrongStudentPassword123!"},
            )
            assert r_blocked_2.status_code == 429
            assert int(r_blocked_2.headers["Retry-After"]) >= retry_1

        # 2. Fresh app testing per-account throttle (even if trust_proxy_headers=True and IPs differ) + no hard lockout
        app_acct = create_app(
            settings=settings.model_copy(
                update={
                    "app_env": "test",
                    "trust_proxy_headers": True,
                    "login_rate_limit_max_attempts": 3,
                    "login_rate_limit_window_seconds": 60,
                    "platform_login_rate_limit_max_attempts": 2,
                    "platform_login_rate_limit_window_seconds": 300,
                }
            )
        )
        with TestClient(app_acct, base_url="https://testserver") as client2:
            for i in range(3):
                r = client2.post(
                    "/api/v1/auth/login",
                    headers={"X-Forwarded-For": f"198.51.100.{i + 1}"},
                    json={"tenant_slug": slug, "email": "victim@uni.edu", "password": "WrongPassword123!"},
                )
                assert r.status_code == 401

            r_acct_429 = client2.post(
                "/api/v1/auth/login",
                headers={"X-Forwarded-For": "198.51.100.55"},
                json={"tenant_slug": slug, "email": "victim@uni.edu", "password": "StrongStudentPassword123!"},
            )
            assert r_acct_429.status_code == 429

            # Stricter platform tenant limit (2) blocks on 3rd attempt
            for i in range(2):
                r_p = client2.post(
                    "/api/v1/auth/login",
                    headers={"X-Forwarded-For": f"192.0.2.{i + 1}"},
                    json={"tenant_slug": "prepai-platform", "email": sa_email, "password": "WrongPassword123!"},
                )
                assert r_p.status_code == 401
            r_p_429 = client2.post(
                "/api/v1/auth/login",
                headers={"X-Forwarded-For": "192.0.2.99"},
                json={"tenant_slug": "prepai-platform", "email": sa_email, "password": "VeryStrongSuperAdminPassword123!"},
            )
            assert r_p_429.status_code == 429
    finally:
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, tid)
            conn.execute(text("DELETE FROM audit_logs WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM memberships WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM users WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})
            if platform_tid and sa_uid:
                set_tenant_context(conn, platform_tid)
                conn.execute(text("DELETE FROM audit_logs WHERE actor_id = :uid"), {"uid": str(sa_uid)})
                conn.execute(text("DELETE FROM memberships WHERE user_id = :uid"), {"uid": str(sa_uid)})
                conn.execute(text("DELETE FROM users WHERE id = :uid"), {"uid": str(sa_uid)})
        migrator_engine.dispose()


def test_in_memory_rate_limiter_enforces_max_keys_and_lru_eviction() -> None:
    """InMemoryRateLimiter bounds tracked keys and streaks to max_keys via LRU eviction."""
    from app.core.rate_limit import InMemoryRateLimiter

    limiter = InMemoryRateLimiter(max_keys=3)
    assert limiter.check_and_consume("k1", limit=2, window_seconds=60).allowed is True
    assert limiter.check_and_consume("k2", limit=1, window_seconds=60).allowed is True
    assert limiter.check_and_consume("k2", limit=1, window_seconds=60).allowed is False  # populates streak
    assert limiter.check_and_consume("k3", limit=2, window_seconds=60).allowed is True
    # Touch k1 so k2 becomes least-recently-used before adding k4
    assert limiter.check_and_consume("k1", limit=2, window_seconds=60).allowed is True
    assert limiter.check_and_consume("k4", limit=2, window_seconds=60).allowed is True

    assert len(limiter._hits) == 3
    assert "k2" not in limiter._hits
    assert "k2" not in limiter._excess_streaks
    assert "k1" in limiter._hits

    for i in range(10):
        limiter.check_and_consume(f"overflow-{i}", limit=1, window_seconds=60)
        limiter.check_and_consume(f"overflow-{i}", limit=1, window_seconds=60)
    assert len(limiter._hits) <= 3
    assert len(limiter._excess_streaks) <= 3
