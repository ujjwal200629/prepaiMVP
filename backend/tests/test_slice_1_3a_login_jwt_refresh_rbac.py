"""Slice 1.3a TDD tests: login, JWT pinning, refresh rotation/grace/reuse, logout, and RBAC."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import set_tenant_context
from app.main import create_app
from scripts.bootstrap_super_admin import bootstrap_super_admin


def _seed_verified_user(
    migrator_engine,
    *,
    tenant_id: uuid.UUID,
    slug: str,
    email: str,
    password: str,
    role: str = "student",
    verified: bool = True,
) -> uuid.UUID:
    uid = uuid.uuid4()
    with migrator_engine.begin() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM tenants WHERE id = :id"), {"id": str(tenant_id)}
        ).first()
        if not exists:
            conn.execute(
                text("INSERT INTO tenants (id, slug, name) VALUES (:id, :slug, :name)"),
                {"id": str(tenant_id), "slug": slug, "name": f"Uni {slug}"},
            )
        set_tenant_context(conn, tenant_id)
        conn.execute(
            text(
                "INSERT INTO users (id, tenant_id, email, full_name, password_hash, is_email_verified) "
                "VALUES (:id, :tid, :email, 'Test User', :pw, :verified)"
            ),
            {
                "id": str(uid),
                "tid": str(tenant_id),
                "email": email,
                "pw": hash_password(password),
                "verified": verified,
            },
        )
        conn.execute(
            text(
                "INSERT INTO memberships (id, tenant_id, user_id, role) "
                "VALUES (:id, :tid, :uid, :role)"
            ),
            {"id": str(uuid.uuid4()), "tid": str(tenant_id), "uid": str(uid), "role": role},
        )
    return uid


def test_login_memory_jwt_httponly_cookie_and_generic_errors() -> None:
    """Login returns in-memory JWT, sets narrow HttpOnly SameSite cookie, and avoids enumeration."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    tid = uuid.uuid4()
    slug = f"lgn-{tid.hex[:8]}"

    try:
        _seed_verified_user(
            migrator_engine,
            tenant_id=tid,
            slug=slug,
            email="verified@uni.edu",
            password="StrongStudentPassword123!",
            verified=True,
        )
        _seed_verified_user(
            migrator_engine,
            tenant_id=tid,
            slug=slug,
            email="unverified@uni.edu",
            password="StrongStudentPassword123!",
            verified=False,
        )

        # Production/test env enforces Secure cookie flag; development allows HTTP local cookie
        prod_app = create_app(settings=settings.model_copy(update={"app_env": "production"}))
        with TestClient(prod_app) as client:
            # Generic 401 across unknown tenant, unknown email, wrong password, unverified email
            err_shapes: set[tuple[str, str]] = set()
            for s, m, p in (
                ("unknown-slug", "verified@uni.edu", "StrongStudentPassword123!"),
                (slug, "missing@uni.edu", "StrongStudentPassword123!"),
                (slug, "verified@uni.edu", "WrongStudentPassword123!"),
                (slug, "unverified@uni.edu", "StrongStudentPassword123!"),
            ):
                r = client.post("/api/v1/auth/login", json={"tenant_slug": s, "email": m, "password": p})
                assert r.status_code == 401
                err_shapes.add((r.json()["error"]["code"], r.json()["error"]["message"]))
            assert err_shapes == {("INVALID_CREDENTIALS", "Invalid credentials.")}

            # Successful login
            ok = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "verified@uni.edu", "password": "StrongStudentPassword123!"},
            )
            assert ok.status_code == 200
            data = ok.json()
            assert data["token_type"] == "bearer"
            assert data["expires_in"] == 900
            claims = jwt.decode(
                data["access_token"],
                settings.jwt_secret_key,
                algorithms=["HS256"],
                audience="prepai-clients",
                issuer="prepai-api",
            )
            assert claims["role"] == "student"
            assert claims["tenant_id"] == str(tid)
            assert claims["iss"] == "prepai-api"
            assert claims["aud"] == "prepai-clients"
            assert claims["jti"]
            assert claims["exp"] - claims["iat"] == 900

            cookie_hdr = ok.headers["set-cookie"].lower()
            assert "prepai_refresh=" in cookie_hdr
            assert "httponly" in cookie_hdr
            assert "samesite=lax" in cookie_hdr
            assert "path=/api/v1/auth" in cookie_hdr
            assert "secure" in cookie_hdr
    finally:
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, tid)
            conn.execute(text("DELETE FROM audit_logs WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM refresh_sessions WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM memberships WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM users WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})
        migrator_engine.dispose()


def test_super_admin_login_via_platform_tenant_shorter_lifetimes() -> None:
    """super_admin authenticates on prepai-platform with shorter access (10m) and refresh (8h) TTLs."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    email = f"sa-{uuid.uuid4().hex[:8]}@prepai.local"
    platform_tid = None
    sa_uid = None

    try:
        platform_tid, sa_uid = bootstrap_super_admin(
            migration_database_url=settings.migration_database_url,
            email=email,
            full_name="Platform Super",
            password="VeryStrongSuperAdminPassword123!",
        )
        app = create_app(settings=settings.model_copy(update={"app_env": "test"}))
        with TestClient(app) as client:
            r = client.post(
                "/api/v1/auth/login",
                json={
                    "tenant_slug": "prepai-platform",
                    "email": email,
                    "password": "VeryStrongSuperAdminPassword123!",
                },
            )
            assert r.status_code == 200
            body = r.json()
            assert body["expires_in"] == 600
            claims = jwt.decode(
                body["access_token"],
                settings.jwt_secret_key,
                algorithms=["HS256"],
                audience="prepai-clients",
                issuer="prepai-api",
            )
            assert claims["role"] == "super_admin"
            assert claims["exp"] - claims["iat"] == 600

        with migrator_engine.connect() as conn:
            set_tenant_context(conn, platform_tid)
            row = conn.execute(
                text("SELECT expires_at, created_at FROM refresh_sessions WHERE user_id = :uid"),
                {"uid": str(sa_uid)},
            ).mappings().one()
            delta_hours = (row["expires_at"] - row["created_at"]).total_seconds() / 3600
            assert 7.9 <= delta_hours <= 8.1
    finally:
        with migrator_engine.begin() as conn:
            if platform_tid and sa_uid:
                set_tenant_context(conn, platform_tid)
                conn.execute(text("DELETE FROM audit_logs WHERE actor_id = :uid"), {"uid": str(sa_uid)})
                conn.execute(text("DELETE FROM refresh_sessions WHERE user_id = :uid"), {"uid": str(sa_uid)})
                conn.execute(text("DELETE FROM memberships WHERE user_id = :uid"), {"uid": str(sa_uid)})
                conn.execute(text("DELETE FROM users WHERE id = :uid"), {"uid": str(sa_uid)})
        migrator_engine.dispose()


def test_jwt_algorithm_pinning_rejects_alg_none_and_tampered_tokens() -> None:
    """Protected routes reject alg=none or invalid-signature JWTs."""
    settings = get_settings()
    app = create_app(settings=settings.model_copy(update={"app_env": "test"}))
    forged_none = jwt.encode({"sub": str(uuid.uuid4()), "tenant_id": str(uuid.uuid4()), "role": "super_admin"}, key=None, algorithm=None)  # type: ignore[arg-type]
    forged_wrong_key = jwt.encode(
        {"sub": str(uuid.uuid4()), "tenant_id": str(uuid.uuid4()), "role": "student"},
        "wrong-secret-key-at-least-32-bytes-long",
        algorithm="HS256",
    )

    with TestClient(app) as client:
        for tok in (forged_none, forged_wrong_key, "not-a-jwt"):
            r = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tok}"})
            assert r.status_code == 401


def test_refresh_rotation_grace_window_reuse_family_revocation_and_logout() -> None:
    """Grace window (~10s) allows concurrent-tab refresh without false revocation; post-window reuse revokes family."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    tid = uuid.uuid4()
    slug = f"ref-{tid.hex[:8]}"

    try:
        uid = _seed_verified_user(
            migrator_engine,
            tenant_id=tid,
            slug=slug,
            email="refresh@uni.edu",
            password="StrongStudentPassword123!",
        )
        app = create_app(settings=settings.model_copy(update={"app_env": "test"}))

        with TestClient(app, base_url="https://testserver") as client:
            login_resp = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "refresh@uni.edu", "password": "StrongStudentPassword123!"},
            )
            token_s1 = login_resp.cookies["prepai_refresh"]
            csrf_1 = login_resp.cookies["prepai_csrf"]

            # 1. Tab 1 rotates S1 -> S2
            r_tab1 = client.post(
                "/api/v1/auth/refresh",
                headers={
                    "Origin": "http://localhost:3000",
                    "Cookie": f"prepai_refresh={token_s1}; prepai_csrf={csrf_1}",
                    "X-CSRF-Token": csrf_1,
                },
            )
            assert r_tab1.status_code == 200
            token_s2 = r_tab1.cookies["prepai_refresh"]
            csrf_2 = r_tab1.cookies["prepai_csrf"]
            assert token_s2 != token_s1

            # 2. Tab 2 sends S1 within 10s grace window -> succeeds without revoking S2!
            r_tab2 = client.post(
                "/api/v1/auth/refresh",
                headers={
                    "Origin": "http://localhost:3000",
                    "Cookie": f"prepai_refresh={token_s1}; prepai_csrf={csrf_2}",
                    "X-CSRF-Token": csrf_2,
                },
            )
            assert r_tab2.status_code == 200
            token_s_grace = r_tab2.cookies["prepai_refresh"]
            csrf_3 = r_tab2.cookies["prepai_csrf"]

            # Verify S2 is still valid after grace hit
            r_s2_ok = client.post(
                "/api/v1/auth/refresh",
                headers={
                    "Origin": "http://localhost:3000",
                    "Cookie": f"prepai_refresh={token_s2}; prepai_csrf={csrf_3}",
                    "X-CSRF-Token": csrf_3,
                },
            )
            assert r_s2_ok.status_code == 200
            token_s3 = r_s2_ok.cookies["prepai_refresh"]
            csrf_4 = r_s2_ok.cookies["prepai_csrf"]

            # 3. Real reuse after grace window revokes entire family!
            with migrator_engine.begin() as conn:
                set_tenant_context(conn, tid)
                conn.execute(
                    text("UPDATE refresh_sessions SET revoked_at = :past WHERE revoked_reason LIKE 'rotated%'"),
                    {"past": datetime.now(timezone.utc) - timedelta(seconds=30)},
                )
            replay = client.post(
                "/api/v1/auth/refresh",
                headers={
                    "Origin": "http://localhost:3000",
                    "Cookie": f"prepai_refresh={token_s1}; prepai_csrf={csrf_4}",
                    "X-CSRF-Token": csrf_4,
                },
            )
            assert replay.status_code == 401

            # Family revoked: neither token_s3 nor token_s_grace works anymore
            assert (
                client.post(
                    "/api/v1/auth/refresh",
                    headers={
                        "Origin": "http://localhost:3000",
                        "Cookie": f"prepai_refresh={token_s3}; prepai_csrf={csrf_4}",
                        "X-CSRF-Token": csrf_4,
                    },
                ).status_code
                == 401
            )
            assert (
                client.post(
                    "/api/v1/auth/refresh",
                    headers={
                        "Origin": "http://localhost:3000",
                        "Cookie": f"prepai_refresh={token_s_grace}; prepai_csrf={csrf_4}",
                        "X-CSRF-Token": csrf_4,
                    },
                ).status_code
                == 401
            )

        with migrator_engine.connect() as conn:
            set_tenant_context(conn, tid)
            actions = conn.execute(
                text("SELECT action FROM audit_logs WHERE actor_id = :uid"),
                {"uid": str(uid)},
            ).scalars().all()
            assert "refresh_token_reuse_detected" in actions

        # 4. Logout revokes active session
        with TestClient(app, base_url="https://testserver") as client2:
            login2 = client2.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "refresh@uni.edu", "password": "StrongStudentPassword123!"},
            )
            tok = login2.cookies["prepai_refresh"]
            csrf_out = login2.cookies["prepai_csrf"]
            out = client2.post(
                "/api/v1/auth/logout",
                headers={
                    "Origin": "http://localhost:3000",
                    "Cookie": f"prepai_refresh={tok}; prepai_csrf={csrf_out}",
                    "X-CSRF-Token": csrf_out,
                },
            )
            assert out.status_code == 200
            assert (
                client2.post(
                    "/api/v1/auth/refresh",
                    headers={
                        "Origin": "http://localhost:3000",
                        "Cookie": f"prepai_refresh={tok}; prepai_csrf={csrf_out}",
                        "X-CSRF-Token": csrf_out,
                    },
                ).status_code
                == 401
            )
    finally:
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, tid)
            conn.execute(text("DELETE FROM audit_logs WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM refresh_sessions WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM memberships WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM users WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})
        migrator_engine.dispose()


def test_rbac_dependencies_and_active_membership_recheck() -> None:
    """RBAC enforces roles and deactivating membership immediately blocks valid JWT and refresh token."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    tid = uuid.uuid4()
    slug = f"rbac-{tid.hex[:8]}"

    try:
        student_uid = _seed_verified_user(
            migrator_engine,
            tenant_id=tid,
            slug=slug,
            email="stu@uni.edu",
            password="StrongStudentPassword123!",
            role="student",
        )
        _seed_verified_user(
            migrator_engine,
            tenant_id=tid,
            slug=slug,
            email="tpo@uni.edu",
            password="StrongStudentPassword123!",
            role="university_admin",
        )

        app = create_app(settings=settings.model_copy(update={"app_env": "test"}))
        with TestClient(app) as client:
            stu_login = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "stu@uni.edu", "password": "StrongStudentPassword123!"},
            ).json()
            stu_jwt = stu_login["access_token"]
            stu_refresh = client.cookies["prepai_refresh"]

            assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {stu_jwt}"}).status_code == 200
            assert client.get("/api/v1/university/overview", headers={"Authorization": f"Bearer {stu_jwt}"}).status_code == 403
            assert client.get("/api/v1/admin/tenants", headers={"Authorization": f"Bearer {stu_jwt}"}).status_code == 403

            tpo_login = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "tpo@uni.edu", "password": "StrongStudentPassword123!"},
            ).json()
            tpo_jwt = tpo_login["access_token"]
            assert client.get("/api/v1/university/overview", headers={"Authorization": f"Bearer {tpo_jwt}"}).status_code == 200
            assert client.get("/api/v1/admin/tenants", headers={"Authorization": f"Bearer {tpo_jwt}"}).status_code == 403

            # Deactivate student membership -> BOTH active JWT and refresh token fail immediately
            with migrator_engine.begin() as conn:
                set_tenant_context(conn, tid)
                conn.execute(
                    text("UPDATE memberships SET is_active = false WHERE user_id = :uid"),
                    {"uid": str(student_uid)},
                )
            assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {stu_jwt}"}).status_code == 401
            csrf = stu_login["csrf_token"] if "csrf_token" in stu_login else client.cookies.get("prepai_csrf", "")
            assert (
                client.post(
                    "/api/v1/auth/refresh",
                    headers={
                        "Origin": "http://localhost:3000",
                        "Cookie": f"prepai_refresh={stu_refresh}; prepai_csrf={csrf}",
                        "X-CSRF-Token": csrf,
                    },
                ).status_code
                == 401
            )
    finally:
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, tid)
            conn.execute(text("DELETE FROM audit_logs WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM refresh_sessions WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM memberships WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM users WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})
        migrator_engine.dispose()


def test_jwt_requires_iss_aud_exp_iat_jti_claims() -> None:
    """JWT decoder must reject tokens missing iss/aud/exp/iat/jti or mismatched issuer/audience."""
    settings = get_settings()
    app = create_app(settings=settings.model_copy(update={"app_env": "test"}))
    now = datetime.now(timezone.utc)
    base_claims = {
        "sub": str(uuid.uuid4()),
        "tenant_id": str(uuid.uuid4()),
        "role": "student",
        "iss": "prepai-api",
        "aud": "prepai-clients",
        "jti": str(uuid.uuid4()),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=15)).timestamp()),
    }
    bad_variants = []
    for drop_key in ("iss", "aud", "jti", "iat", "exp"):
        c = dict(base_claims)
        c.pop(drop_key)
        bad_variants.append(jwt.encode(c, settings.jwt_secret_key, algorithm="HS256"))
    bad_variants.append(jwt.encode({**base_claims, "iss": "wrong-issuer"}, settings.jwt_secret_key, algorithm="HS256"))
    bad_variants.append(jwt.encode({**base_claims, "aud": "wrong-audience"}, settings.jwt_secret_key, algorithm="HS256"))

    with TestClient(app) as client:
        for tok in bad_variants:
            assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tok}"}).status_code == 401


def test_refresh_grace_window_single_use_and_second_use_inside_window_revokes_family() -> None:
    """Old rotated token works ONCE in 10s grace window; 2nd use inside window issues no child and revokes family."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    tid = uuid.uuid4()
    slug = f"gr2-{tid.hex[:8]}"

    try:
        _seed_verified_user(
            migrator_engine,
            tenant_id=tid,
            slug=slug,
            email="grace2@uni.edu",
            password="StrongStudentPassword123!",
        )
        app = create_app(settings=settings.model_copy(update={"app_env": "test"}))
        with TestClient(app, base_url="https://testserver") as client:
            login_resp = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "grace2@uni.edu", "password": "StrongStudentPassword123!"},
            )
            token_s1 = login_resp.cookies["prepai_refresh"]
            csrf_1 = login_resp.cookies["prepai_csrf"]

            # Rotate S1 -> S2
            r1 = client.post(
                "/api/v1/auth/refresh",
                headers={
                    "Origin": "http://localhost:3000",
                    "Cookie": f"prepai_refresh={token_s1}; prepai_csrf={csrf_1}",
                    "X-CSRF-Token": csrf_1,
                },
            )
            assert r1.status_code == 200
            token_s2 = r1.cookies["prepai_refresh"]
            csrf_2 = r1.cookies["prepai_csrf"]

            # 1st replay of S1 inside 10s grace window -> allowed once
            r_grace = client.post(
                "/api/v1/auth/refresh",
                headers={
                    "Origin": "http://localhost:3000",
                    "Cookie": f"prepai_refresh={token_s1}; prepai_csrf={csrf_2}",
                    "X-CSRF-Token": csrf_2,
                },
            )
            assert r_grace.status_code == 200
            token_s_grace = r_grace.cookies["prepai_refresh"]
            csrf_3 = r_grace.cookies["prepai_csrf"]

            with migrator_engine.connect() as conn:
                set_tenant_context(conn, tid)
                count_before = conn.execute(text("SELECT count(*) FROM refresh_sessions")).scalar_one()

            # 2nd replay of S1 STILL inside 10s grace window -> DENIED, no new session, family revoked!
            r_second_replay = client.post(
                "/api/v1/auth/refresh",
                headers={
                    "Origin": "http://localhost:3000",
                    "Cookie": f"prepai_refresh={token_s1}; prepai_csrf={csrf_3}",
                    "X-CSRF-Token": csrf_3,
                },
            )
            assert r_second_replay.status_code == 401

            with migrator_engine.connect() as conn:
                set_tenant_context(conn, tid)
                count_after = conn.execute(text("SELECT count(*) FROM refresh_sessions")).scalar_one()
                assert count_after == count_before

            # S2 and S_grace must both be revoked
            assert (
                client.post(
                    "/api/v1/auth/refresh",
                    headers={
                        "Origin": "http://localhost:3000",
                        "Cookie": f"prepai_refresh={token_s2}; prepai_csrf={csrf_3}",
                        "X-CSRF-Token": csrf_3,
                    },
                ).status_code
                == 401
            )
            assert (
                client.post(
                    "/api/v1/auth/refresh",
                    headers={
                        "Origin": "http://localhost:3000",
                        "Cookie": f"prepai_refresh={token_s_grace}; prepai_csrf={csrf_3}",
                        "X-CSRF-Token": csrf_3,
                    },
                ).status_code
                == 401
            )
    finally:
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, tid)
            conn.execute(text("DELETE FROM audit_logs WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM refresh_sessions WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM memberships WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM users WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})
        migrator_engine.dispose()


def test_super_admin_blocked_in_production_without_mfa_and_admin_tenants_uses_platform_role() -> None:
    """Production super_admin login blocks without MFA; /admin/tenants runs as audited prepai_platform."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    email = f"sa-prod-{uuid.uuid4().hex[:8]}@prepai.local"
    platform_tid = None
    sa_uid = None

    try:
        platform_tid, sa_uid = bootstrap_super_admin(
            migration_database_url=settings.migration_database_url,
            email=email,
            full_name="Prod Super",
            password="VeryStrongSuperAdminPassword123!",
        )

        # 1. Production blocks super_admin login by default with identical generic error
        prod_app = create_app(
            settings=settings.model_copy(
                update={
                    "app_env": "production",
                    "allow_super_admin_login_without_mfa_in_prod": False,
                }
            )
        )
        with TestClient(prod_app, base_url="https://testserver") as pclient:
            r_blocked = pclient.post(
                "/api/v1/auth/login",
                json={
                    "tenant_slug": "prepai-platform",
                    "email": email,
                    "password": "VeryStrongSuperAdminPassword123!",
                },
            )
            r_unk = pclient.post(
                "/api/v1/auth/login",
                json={
                    "tenant_slug": "nonexistent-tenant-xyz",
                    "email": email,
                    "password": "VeryStrongSuperAdminPassword123!",
                },
            )
            assert r_blocked.status_code == 401
            assert r_unk.status_code == 401
            assert (r_blocked.json()["error"]["code"], r_blocked.json()["error"]["message"]) == (
                r_unk.json()["error"]["code"],
                r_unk.json()["error"]["message"],
            )

        # 2. When permitted in test/dev, /admin/tenants queries via prepai_platform and writes audit log
        test_app = create_app(settings=settings.model_copy(update={"app_env": "test"}))
        with TestClient(test_app, base_url="https://testserver") as tclient:
            sa_tok = tclient.post(
                "/api/v1/auth/login",
                json={
                    "tenant_slug": "prepai-platform",
                    "email": email,
                    "password": "VeryStrongSuperAdminPassword123!",
                },
            ).json()["access_token"]
            res = tclient.get("/api/v1/admin/tenants", headers={"Authorization": f"Bearer {sa_tok}"})
            assert res.status_code == 200
            body = res.json()
            assert body["db_role"] == "prepai_platform"
            assert body["simulated"] is True
            assert any(t["slug"] == "prepai-platform" for t in body["tenants"])

        with migrator_engine.connect() as conn:
            set_tenant_context(conn, platform_tid)
            actions = conn.execute(
                text("SELECT action FROM audit_logs WHERE actor_id = :uid"),
                {"uid": str(sa_uid)},
            ).scalars().all()
            assert "list_tenants" in actions
    finally:
        with migrator_engine.begin() as conn:
            if platform_tid and sa_uid:
                set_tenant_context(conn, platform_tid)
                conn.execute(text("DELETE FROM audit_logs WHERE actor_id = :uid"), {"uid": str(sa_uid)})
                conn.execute(text("DELETE FROM refresh_sessions WHERE user_id = :uid"), {"uid": str(sa_uid)})
                conn.execute(text("DELETE FROM memberships WHERE user_id = :uid"), {"uid": str(sa_uid)})
                conn.execute(text("DELETE FROM users WHERE id = :uid"), {"uid": str(sa_uid)})
        migrator_engine.dispose()
