"""Slice 1.3b TDD tests: 0005 migration, hashed email-bound invites, and append-only consent API + gate."""

from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.rls import find_unsafe_security_definer_functions, find_unprotected_tenant_tables
from app.db.session import set_tenant_context
from app.domains.auth.email_sender import ConsoleEmailSender
from app.main import create_app


BACKEND_DIR = Path(__file__).resolve().parents[1]


def _seed_user(migrator_engine, *, tenant_id: uuid.UUID, slug: str, email: str, pw: str, role: str) -> uuid.UUID:
    uid = uuid.uuid4()
    with migrator_engine.begin() as conn:
        if not conn.execute(text("SELECT 1 FROM tenants WHERE id = :id"), {"id": str(tenant_id)}).first():
            conn.execute(
                text("INSERT INTO tenants (id, slug, name) VALUES (:id, :slug, :name)"),
                {"id": str(tenant_id), "slug": slug, "name": f"Uni {slug}"},
            )
        set_tenant_context(conn, tenant_id)
        conn.execute(
            text(
                "INSERT INTO users (id, tenant_id, email, full_name, password_hash, is_email_verified) "
                "VALUES (:id, :tid, :email, 'Seed User', :pw, true)"
            ),
            {"id": str(uid), "tid": str(tenant_id), "email": email, "pw": hash_password(pw)},
        )
        conn.execute(
            text(
                "INSERT INTO memberships (id, tenant_id, user_id, role) "
                "VALUES (:id, :tid, :uid, :role)"
            ),
            {"id": str(uuid.uuid4()), "tid": str(tenant_id), "uid": str(uid), "role": role},
        )
    return uid


def test_0005_migration_up_down_up_and_meta_checks() -> None:
    """0005 upgrades/downgrades cleanly and maintains RLS + SECURITY DEFINER meta-invariants."""
    settings = get_settings()
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", settings.migration_database_url)

    command.upgrade(cfg, "head")
    command.downgrade(cfg, "0004_slice_1_3a_auth")
    command.upgrade(cfg, "head")

    migrator_engine = create_engine(settings.migration_database_url, future=True)
    try:
        with migrator_engine.connect() as conn:
            assert find_unprotected_tenant_tables(conn) == []
            assert find_unsafe_security_definer_functions(conn) == []
    finally:
        migrator_engine.dispose()


def test_invites_hashed_email_bound_single_use_expiry_never_super_admin_and_requires_otp() -> None:
    """university_admin invites >=128-bit hashed tokens, rejects super_admin, binds to email, and requires OTP."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    t1, t2 = uuid.uuid4(), uuid.uuid4()
    slug1, slug2 = f"inv1-{t1.hex[:8]}", f"inv2-{t2.hex[:8]}"

    invites_sent: list[tuple[str, str]] = []
    otps_sent: list[tuple[str, str]] = []

    class CaptureSender(ConsoleEmailSender):
        def send_invite(self, *, to_email: str, invite_token: str, tenant_slug: str, role: str, app_env: str) -> None:
            invites_sent.append((to_email, invite_token))

        def send_otp(self, *, to_email: str, otp_code: str, tenant_slug: str, app_env: str) -> None:
            otps_sent.append((to_email, otp_code))

    try:
        _seed_user(migrator_engine, tenant_id=t1, slug=slug1, email="tpo@u1.edu", pw="StrongPass1234!", role="university_admin")
        _seed_user(migrator_engine, tenant_id=t1, slug=slug1, email="stu@u1.edu", pw="StrongPass1234!", role="student")
        _seed_user(migrator_engine, tenant_id=t2, slug=slug2, email="tpo@u2.edu", pw="StrongPass1234!", role="university_admin")

        app = create_app(
            settings=settings.model_copy(update={"app_env": "test"}),
            email_sender=CaptureSender(),
        )
        with TestClient(app, base_url="https://testserver") as client:
            stu_jwt = client.post("/api/v1/auth/login", json={"tenant_slug": slug1, "email": "stu@u1.edu", "password": "StrongPass1234!"}).json()["access_token"]
            tpo1_jwt = client.post("/api/v1/auth/login", json={"tenant_slug": slug1, "email": "tpo@u1.edu", "password": "StrongPass1234!"}).json()["access_token"]
            tpo2_jwt = client.post("/api/v1/auth/login", json={"tenant_slug": slug2, "email": "tpo@u2.edu", "password": "StrongPass1234!"}).json()["access_token"]

            # Student cannot invite; super_admin role rejected
            assert (
                client.post(
                    "/api/v1/admin/invites",
                    headers={"Authorization": f"Bearer {stu_jwt}"},
                    json={"email": "new@u1.edu", "role": "university_staff"},
                ).status_code
                == 403
            )
            assert (
                client.post(
                    "/api/v1/admin/invites",
                    headers={"Authorization": f"Bearer {tpo1_jwt}"},
                    json={"email": "bad@u1.edu", "role": "super_admin"},
                ).status_code
                == 422
            )

            # Valid invite created
            inv_resp = client.post(
                "/api/v1/admin/invites",
                headers={"Authorization": f"Bearer {tpo1_jwt}"},
                json={"email": "Staff@External.com", "role": "university_staff"},
            )
            assert inv_resp.status_code == 201
            assert len(invites_sent) == 1
            raw_token = invites_sent[0][1]
            # >= 128-bit entropy token (base64url >= 22 chars)
            assert len(raw_token) >= 22

            # Raw token never stored in DB
            with migrator_engine.connect() as conn:
                set_tenant_context(conn, t1)
                stored_hash = conn.execute(text("SELECT token_hash FROM invites")).scalar_one()
                assert stored_hash != raw_token and len(stored_hash) == 64

            # Weak password rejected
            assert (
                client.post(
                    "/api/v1/auth/accept-invite",
                    json={"tenant_slug": slug1, "email": "staff@external.com", "invite_token": raw_token, "full_name": "Staff", "password": "short"},
                ).status_code
                == 422
            )

            # Wrong email (email-binding check) and wrong tenant fail without consuming invite
            assert (
                client.post(
                    "/api/v1/auth/accept-invite",
                    json={"tenant_slug": slug1, "email": "attacker@external.com", "invite_token": raw_token, "full_name": "Attacker", "password": "StrongStaffPassword123!"},
                ).status_code
                == 400
            )
            assert (
                client.post(
                    "/api/v1/auth/accept-invite",
                    json={"tenant_slug": slug2, "email": "staff@external.com", "invite_token": raw_token, "full_name": "Staff", "password": "StrongStaffPassword123!"},
                ).status_code
                == 400
            )

            # Tenant 2 admin cannot view Tenant 1 invites
            assert client.get("/api/v1/admin/invites", headers={"Authorization": f"Bearer {tpo2_jwt}"}).json()["invites"] == []

            # Verify Tenant 2 rejected attempt left Tenant 1 invite unaccepted and Tenant 2 created zero users
            with migrator_engine.connect() as conn:
                set_tenant_context(conn, t1)
                assert conn.execute(text("SELECT accepted_at FROM invites WHERE lower(email) = 'staff@external.com'")).scalar_one() is None
                set_tenant_context(conn, t2)
                assert conn.execute(text("SELECT count(*) FROM users WHERE lower(email) = 'staff@external.com'")).scalar_one() == 0

            # Valid acceptance creates unverified user + dispatches OTP; login blocked until OTP verified
            acc = client.post(
                "/api/v1/auth/accept-invite",
                json={"tenant_slug": slug1, "email": "staff@external.com", "invite_token": raw_token, "full_name": "Staff Member", "password": "StrongStaffPassword123!"},
            )
            assert acc.status_code == 200
            assert len(otps_sent) == 1

            # Single-use: second acceptance fails
            assert (
                client.post(
                    "/api/v1/auth/accept-invite",
                    json={"tenant_slug": slug1, "email": "staff@external.com", "invite_token": raw_token, "full_name": "Staff Member", "password": "StrongStaffPassword123!"},
                ).status_code
                == 400
            )

            # Login blocked before OTP verification -> succeeds after OTP verification with university_staff role
            assert client.post("/api/v1/auth/login", json={"tenant_slug": slug1, "email": "staff@external.com", "password": "StrongStaffPassword123!"}).status_code == 401
            assert client.post("/api/v1/auth/verify-otp", json={"tenant_slug": slug1, "email": "staff@external.com", "otp_code": otps_sent[0][1]}).status_code == 200
            staff_login = client.post("/api/v1/auth/login", json={"tenant_slug": slug1, "email": "staff@external.com", "password": "StrongStaffPassword123!"})
            assert staff_login.status_code == 200
            assert client.get("/api/v1/university/overview", headers={"Authorization": f"Bearer {staff_login.json()['access_token']}"}).status_code == 200

            # Expired invite fails
            client.post(
                "/api/v1/admin/invites",
                headers={"Authorization": f"Bearer {tpo1_jwt}"},
                json={"email": "expired@u1.edu", "role": "student"},
            )
            exp_tok = invites_sent[-1][1]
            with migrator_engine.begin() as conn:
                set_tenant_context(conn, t1)
                conn.execute(
                    text("UPDATE invites SET expires_at = :past WHERE email = 'expired@u1.edu'"),
                    {"past": datetime.now(timezone.utc) - timedelta(minutes=5)},
                )
            assert (
                client.post(
                    "/api/v1/auth/accept-invite",
                    json={"tenant_slug": slug1, "email": "expired@u1.edu", "invite_token": exp_tok, "full_name": "Exp", "password": "StrongStaffPassword123!"},
                ).status_code
                == 400
            )
    finally:
        with migrator_engine.begin() as conn:
            for tid in (t1, t2):
                set_tenant_context(conn, tid)
                for tbl in ("audit_logs", "invites", "email_otps", "refresh_sessions", "memberships", "users"):
                    conn.execute(text(f"DELETE FROM {tbl} WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM tenants WHERE id IN (:a, :b)"), {"a": str(t1), "b": str(t2)})
        migrator_engine.dispose()


def test_consent_api_append_only_policy_hash_onboarding_gate_and_withdrawal() -> None:
    """Consent API records policy_version + policy_text_sha256, gates dashboard (403 CONSENT_REQUIRED), and re-blocks on withdrawal."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    tid = uuid.uuid4()
    slug = f"con-{tid.hex[:8]}"

    try:
        uid = _seed_user(migrator_engine, tenant_id=tid, slug=slug, email="priya@con.edu", pw="StrongPass1234!", role="student")
        app = create_app(settings=settings.model_copy(update={"app_env": "test"}))

        with TestClient(app, base_url="https://testserver") as client:
            tok = client.post("/api/v1/auth/login", json={"tenant_slug": slug, "email": "priya@con.edu", "password": "StrongPass1234!"}).json()["access_token"]
            hdr = {"Authorization": f"Bearer {tok}"}

            # 1. Protected dashboard blocked before required onboarding consents
            blocked = client.get("/api/v1/student/dashboard", headers=hdr)
            assert blocked.status_code == 403
            assert blocked.json()["error"]["code"] == "CONSENT_REQUIRED"

            # 2. Consent screen endpoint accessible; only core_analytics is required, tenant_visibility is optional
            status_0 = client.get("/api/v1/student/consent", headers=hdr)
            assert status_0.status_code == 200
            policies = status_0.json()["policies"]
            assert policies["core_analytics"]["required"] is True
            assert policies["tenant_visibility"]["required"] is False

            # 3. Granting optional tenant_visibility alone leaves dashboard blocked
            g_opt = client.post("/api/v1/student/consent", headers=hdr, json={"purpose": "tenant_visibility", "granted": True})
            assert g_opt.status_code == 201
            assert client.get("/api/v1/student/dashboard", headers=hdr).status_code == 403

            # 4. Granting required core_analytics unlocks dashboard
            g1 = client.post("/api/v1/student/consent", headers=hdr, json={"purpose": "core_analytics", "granted": True})
            assert g1.status_code == 201
            ok_dash = client.get("/api/v1/student/dashboard", headers=hdr)
            assert ok_dash.status_code == 200
            assert ok_dash.json()["simulated"] is False

            # 5. Withdrawing optional tenant_visibility keeps dashboard unlocked
            w_opt = client.post("/api/v1/student/consent", headers=hdr, json={"purpose": "tenant_visibility", "granted": False})
            assert w_opt.status_code == 201
            assert client.get("/api/v1/student/dashboard", headers=hdr).status_code == 200

            # 6. Withdrawing required core_analytics appends a new row and re-blocks dashboard without deleting history
            w_req = client.post("/api/v1/student/consent", headers=hdr, json={"purpose": "core_analytics", "granted": False})
            assert w_req.status_code == 201
            reblocked = client.get("/api/v1/student/dashboard", headers=hdr)
            assert reblocked.status_code == 403
            assert reblocked.json()["error"]["code"] == "CONSENT_REQUIRED"

            # Verify append-only history and exact SHA-256 policy hash stored
            hist = client.get("/api/v1/student/consent", headers=hdr).json()["history"]
            assert len(hist) == 4
            expected_tv_hash = hashlib.sha256(policies["tenant_visibility"]["text"].encode("utf-8")).hexdigest()
            assert all(
                row["policy_text_sha256"] == expected_tv_hash
                for row in hist
                if row["purpose"] == "tenant_visibility"
            )
    finally:
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, tid)
            for tbl in ("audit_logs", "consent_records", "refresh_sessions", "memberships", "users"):
                conn.execute(text(f"DELETE FROM {tbl} WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})
        migrator_engine.dispose()
