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
            claims = jwt.decode(data["access_token"], settings.jwt_secret_key, algorithms=["HS256"])
            assert claims["role"] == "student"
            assert claims["tenant_id"] == str(tid)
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
            claims = jwt.decode(body["access_token"], settings.jwt_secret_key, algorithms=["HS256"])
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

            # 1. Tab 1 rotates S1 -> S2
            r_tab1 = client.post("/api/v1/auth/refresh", headers={"Cookie": f"prepai_refresh={token_s1}"})
            assert r_tab1.status_code == 200
            token_s2 = r_tab1.cookies["prepai_refresh"]
            assert token_s2 != token_s1

            # 2. Tab 2 sends S1 within 10s grace window -> succeeds without revoking S2!
            r_tab2 = client.post("/api/v1/auth/refresh", headers={"Cookie": f"prepai_refresh={token_s1}"})
            assert r_tab2.status_code == 200
            token_s_grace = r_tab2.cookies["prepai_refresh"]

            # Verify S2 is still valid after grace hit
            r_s2_ok = client.post("/api/v1/auth/refresh", headers={"Cookie": f"prepai_refresh={token_s2}"})
            assert r_s2_ok.status_code == 200
            token_s3 = r_s2_ok.cookies["prepai_refresh"]

            # 3. Real reuse after grace window (or second replay of S1) revokes entire family!
            with migrator_engine.begin() as conn:
                set_tenant_context(conn, tid)
                conn.execute(
                    text("UPDATE refresh_sessions SET revoked_at = :past WHERE revoked_reason LIKE 'rotated%'"),
                    {"past": datetime.now(timezone.utc) - timedelta(seconds=30)},
                )
            replay = client.post("/api/v1/auth/refresh", headers={"Cookie": f"prepai_refresh={token_s1}"})
            assert replay.status_code == 401

            # Family revoked: neither token_s3 nor token_s_grace works anymore
            assert client.post("/api/v1/auth/refresh", headers={"Cookie": f"prepai_refresh={token_s3}"}).status_code == 401
            assert client.post("/api/v1/auth/refresh", headers={"Cookie": f"prepai_refresh={token_s_grace}"}).status_code == 401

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
            out = client2.post("/api/v1/auth/logout", headers={"Cookie": f"prepai_refresh={tok}"})
            assert out.status_code == 200
            assert client2.post("/api/v1/auth/refresh", headers={"Cookie": f"prepai_refresh={tok}"}).status_code == 401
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
            assert client.post("/api/v1/auth/refresh", headers={"Cookie": f"prepai_refresh={stu_refresh}"}).status_code == 401
    finally:
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, tid)
            conn.execute(text("DELETE FROM audit_logs WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM refresh_sessions WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM memberships WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM users WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})
        migrator_engine.dispose()
