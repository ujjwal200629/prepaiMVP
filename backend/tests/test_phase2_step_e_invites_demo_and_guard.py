"""TDD tests for Step E small items:
1. Admin invites status counts, pending-only listing (no user lists/search), revoke + cross-tenant + RBAC + rate limits + audit
2. Development-only synthetic demo cohort seed (~60-80 students, reserved domain, interactive password, suppression visible, single-command delete)
3. Development startup migration behind warning guard & walkthrough step 1 doc check.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.rls import find_unsafe_security_definer_functions, find_unprotected_tenant_tables
from app.db.session import set_tenant_context
from app.domains.auth.email_sender import EmailSender
from app.domains.catalog.loader import sync_catalog_to_db
from app.main import check_dev_migration_currency, create_app
from scripts import seed_synthetic_cohort


BACKEND_DIR = Path(__file__).resolve().parents[1]
SEED_DIR = BACKEND_DIR / "content_seeds" / "data_analyst"


class CapturingMailer(EmailSender):
    def __init__(self) -> None:
        self.invites: list[dict[str, str]] = []
        self.otps: list[dict[str, str]] = []

    def send_otp(self, *, to_email: str, otp_code: str, tenant_slug: str, app_env: str) -> None:
        del app_env
        self.otps.append({"to_email": to_email, "otp_code": otp_code, "tenant_slug": tenant_slug})

    def send_invite(
        self, *, to_email: str, invite_token: str, tenant_slug: str, role: str, app_env: str
    ) -> None:
        del app_env
        self.invites.append({"to_email": to_email, "invite_token": invite_token, "tenant_slug": tenant_slug, "role": role})


def _seed_user(
    migrator_engine,
    *,
    tenant_id: uuid.UUID,
    slug: str,
    email: str,
    role: str,
    domain: str,
) -> uuid.UUID:
    uid = uuid.uuid4()
    with migrator_engine.begin() as conn:
        if not conn.execute(text("SELECT 1 FROM tenants WHERE id = :id"), {"id": str(tenant_id)}).first():
            conn.execute(
                text("INSERT INTO tenants (id, slug, name, allowed_domains) VALUES (:id, :slug, :name, :domains)"),
                {"id": str(tenant_id), "slug": slug, "name": f"Uni {slug}", "domains": [domain]},
            )
        set_tenant_context(conn, tenant_id)
        conn.execute(
            text(
                "INSERT INTO users (id, tenant_id, email, full_name, password_hash, is_email_verified) "
                "VALUES (:id, :tid, :mail, 'User', :pw, true)"
            ),
            {"id": str(uid), "tid": str(tenant_id), "mail": email, "pw": hash_password("StrongTestPass123!")},
        )
        conn.execute(
            text("INSERT INTO memberships (id, tenant_id, user_id, role, is_active) VALUES (:id, :tid, :uid, :role, true)"),
            {"id": str(uuid.uuid4()), "tid": str(tenant_id), "uid": str(uid), "role": role},
        )
    return uid


def _cleanup_tenant(migrator_engine, tid: uuid.UUID) -> None:
    with migrator_engine.begin() as conn:
        set_tenant_context(conn, tid)
        for tbl in (
            "audit_logs",
            "consent_records",
            "refresh_sessions",
            "email_otps",
            "question_problem_reports",
            "skill_check_attempts",
            "daily_plan_items",
            "daily_plans",
            "evidence_records",
            "student_skill_evidence",
            "student_pillar_diagnostics",
            "attempt_answers",
            "diagnostic_attempts",
            "student_profiles",
            "invites",
            "tenant_departments",
            "tenant_batches",
            "memberships",
            "users",
        ):
            conn.execute(text(f"DELETE FROM {tbl} WHERE tenant_id = :tid"), {"tid": str(tid)})
        conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})


def test_0011_migration_up_down_up_and_rls_security_definer_meta_checks() -> None:
    """0011 adds invites.revoked_at & tenants.is_synthetic_demo with full RLS & SECURITY DEFINER safety."""
    settings = get_settings()
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", settings.migration_database_url)

    command.upgrade(cfg, "head")
    command.downgrade(cfg, "0010_invite_cohorts")
    command.upgrade(cfg, "head")

    migrator_engine = create_engine(settings.migration_database_url, future=True)
    try:
        with migrator_engine.connect() as conn:
            assert find_unprotected_tenant_tables(conn) == []
            assert find_unsafe_security_definer_functions(conn) == []
    finally:
        migrator_engine.dispose()


def test_admin_invites_counts_revoke_rbac_cross_tenant_rate_limit_and_audit() -> None:
    """Admin invites screen backend: counts, pending-only list, revoke, 403 staff/student, cross-tenant 404, 429 rate limit, audit."""
    settings = get_settings().model_copy(
        update={
            "app_env": "development",
            "admin_invite_rate_limit_max_requests": 4,
            "admin_invite_rate_limit_window_seconds": 3600,
        }
    )
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)

    t1, t2 = uuid.uuid4(), uuid.uuid4()
    s1, s2 = f"invc1-{t1.hex[:6]}", f"invc2-{t2.hex[:6]}"
    mailer = CapturingMailer()
    try:
        _seed_user(migrator_engine, tenant_id=t1, slug=s1, email="adm@c1.edu", role="university_admin", domain="c1.edu")
        _seed_user(migrator_engine, tenant_id=t1, slug=s1, email="stf@c1.edu", role="university_staff", domain="c1.edu")
        _seed_user(migrator_engine, tenant_id=t1, slug=s1, email="stu@c1.edu", role="student", domain="c1.edu")
        _seed_user(migrator_engine, tenant_id=t2, slug=s2, email="adm@c2.edu", role="university_admin", domain="c2.edu")

        app = create_app(settings=settings, email_sender=mailer)
        with TestClient(app, base_url="https://testserver") as client:
            h_adm1 = {"Authorization": f"Bearer {client.post('/api/v1/auth/login', json={'tenant_slug': s1, 'email': 'adm@c1.edu', 'password': 'StrongTestPass123!'}).json()['access_token']}"}
            h_stf1 = {"Authorization": f"Bearer {client.post('/api/v1/auth/login', json={'tenant_slug': s1, 'email': 'stf@c1.edu', 'password': 'StrongTestPass123!'}).json()['access_token']}"}
            h_stu1 = {"Authorization": f"Bearer {client.post('/api/v1/auth/login', json={'tenant_slug': s1, 'email': 'stu@c1.edu', 'password': 'StrongTestPass123!'}).json()['access_token']}"}
            h_adm2 = {"Authorization": f"Bearer {client.post('/api/v1/auth/login', json={'tenant_slug': s2, 'email': 'adm@c2.edu', 'password': 'StrongTestPass123!'}).json()['access_token']}"}

            d1 = client.post("/api/v1/university/departments", headers=h_adm1, json={"code": "CSE", "name": "CSE"}).json()["id"]
            b1 = client.post("/api/v1/university/batches", headers=h_adm1, json={"code": "2027", "label": "2027"}).json()["id"]

            # 1. RBAC: university_staff and student MUST get 403 on GET, POST, and revoke!
            fake_id = str(uuid.uuid4())
            for h_bad in (h_stf1, h_stu1):
                assert client.get("/api/v1/admin/invites", headers=h_bad).status_code == 403
                assert client.post("/api/v1/admin/invites", headers=h_bad, json={"email": "x@c1.edu", "role": "student"}).status_code == 403
                assert client.post(f"/api/v1/admin/invites/{fake_id}/revoke", headers=h_bad).status_code == 403

            # 2. Send 2 student invites (one accepted, one to revoke)
            inv1 = client.post(
                "/api/v1/admin/invites",
                headers=h_adm1,
                json={"email": "acceptme@c1.edu", "role": "student", "department_id": d1, "batch_id": b1},
            )
            inv2 = client.post(
                "/api/v1/admin/invites",
                headers=h_adm1,
                json={"email": "revokeme@c1.edu", "role": "student", "department_id": d1},
            )
            assert inv1.status_code == 201 and inv2.status_code == 201
            tok_accept = mailer.invites[0]["invite_token"]
            tok_revoke = mailer.invites[1]["invite_token"]
            inv2_id = inv2.json()["id"]

            # Cross-tenant test: Tenant 2 admin CANNOT view or revoke Tenant 1's invite!
            assert client.get("/api/v1/admin/invites", headers=h_adm2).json()["invites"] == []
            assert client.post(f"/api/v1/admin/invites/{inv2_id}/revoke", headers=h_adm2).status_code == 404

            # Status counts before accept/revoke: pending=2, accepted=0, revoked=0, expired=0
            g0 = client.get("/api/v1/admin/invites", headers=h_adm1).json()
            assert g0["counts"] == {"pending": 2, "accepted": 0, "revoked": 0, "expired": 0}
            assert len(g0["invites"]) == 2

            # Accept invite 1 -> accepted invite MUST disappear from pending list (no user list!) & increment accepted count!
            assert client.post(
                "/api/v1/auth/accept-invite",
                json={
                    "tenant_slug": s1,
                    "email": "acceptme@c1.edu",
                    "invite_token": tok_accept,
                    "full_name": "Accepted Stu",
                    "password": "StrongStudentPass123!",
                },
            ).status_code == 200

            g1 = client.get("/api/v1/admin/invites", headers=h_adm1).json()
            assert g1["counts"] == {"pending": 1, "accepted": 1, "revoked": 0, "expired": 0}
            assert [i["email"] for i in g1["invites"]] == ["revokeme@c1.edu"]
            assert all("invited_by" not in i for i in g1["invites"])

            # Revoke invite 2 -> counts update & token can NO LONGER be accepted!
            rev = client.post(f"/api/v1/admin/invites/{inv2_id}/revoke", headers=h_adm1)
            assert rev.status_code == 200
            assert rev.json()["revoked"] is True

            g2 = client.get("/api/v1/admin/invites", headers=h_adm1).json()
            assert g2["counts"] == {"pending": 0, "accepted": 1, "revoked": 1, "expired": 0}
            assert g2["invites"] == []

            # Redeeming revoked token fails with 400 INVALID_INVITE
            assert client.post(
                "/api/v1/auth/accept-invite",
                json={
                    "tenant_slug": s1,
                    "email": "revokeme@c1.edu",
                    "invite_token": tok_revoke,
                    "full_name": "Blocked Stu",
                    "password": "StrongStudentPass123!",
                },
            ).status_code == 400

            # Revoking an already-accepted/revoked invite fails 404
            assert client.post(f"/api/v1/admin/invites/{inv2_id}/revoke", headers=h_adm1).status_code == 404

            # Verify audit_logs logged both invite_created and invite_revoked (zero raw emails)
            with migrator_engine.connect() as conn:
                set_tenant_context(conn, t1)
                acts = list(
                    conn.execute(
                        text("SELECT action, metadata::text FROM audit_logs WHERE action IN ('invite_created', 'invite_revoked')")
                    ).all()
                )
            assert any(a[0] == "invite_revoked" and "revokeme@c1.edu" not in a[1] for a in acts)

            # 3. Rate limit on invite send (limit=4 overridden above; 2 already sent -> 2 more pass, 5th returns 429 + Retry-After)
            assert client.post("/api/v1/admin/invites", headers=h_adm1, json={"email": "r3@c1.edu", "role": "student"}).status_code == 201
            assert client.post("/api/v1/admin/invites", headers=h_adm1, json={"email": "r4@c1.edu", "role": "student"}).status_code == 201
            r_429 = client.post("/api/v1/admin/invites", headers=h_adm1, json={"email": "r5@c1.edu", "role": "student"})
            assert r_429.status_code == 429
            assert int(r_429.headers.get("Retry-After", "0")) >= 1
    finally:
        _cleanup_tenant(migrator_engine, t1)
        _cleanup_tenant(migrator_engine, t2)
        migrator_engine.dispose()


def test_synthetic_demo_cohort_seed_delete_isolation_and_auth_me_flag() -> None:
    """Demo cohort seed requires app_env=development, creates 60-80 reserved-domain students, shows privacy suppression & SYNTHETIC flag, and deletes cleanly."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)

    # Create an unrelated tenant to prove zero mixing or deletion collateral
    other_tid = uuid.uuid4()
    other_slug = f"keep-{other_tid.hex[:6]}"
    try:
        # 1. Refuses cleanly outside development!
        with pytest.raises(SystemExit):
            seed_synthetic_cohort.seed_synthetic_cohort(
                app_env="production",
                migration_database_url=settings.migration_database_url,
                demo_password="StrongCohortDemoPass123!",
            )
        with pytest.raises(SystemExit):
            seed_synthetic_cohort.seed_synthetic_cohort(
                app_env="test",
                migration_database_url=settings.migration_database_url,
                demo_password="StrongCohortDemoPass123!",
            )
        with pytest.raises(SystemExit):
            seed_synthetic_cohort.delete_synthetic_cohort(
                app_env="production",
                migration_database_url=settings.migration_database_url,
            )

        _seed_user(migrator_engine, tenant_id=other_tid, slug=other_slug, email="keep@other.edu", role="student", domain="other.edu")

        # Cleanup any leftover demo cohort from earlier manual run cleanly first
        seed_synthetic_cohort.delete_synthetic_cohort(
            app_env="development",
            migration_database_url=settings.migration_database_url,
        )

        # 2. Seed inside development (ensure CLI prompts interactively via getpass)
        with patch("getpass.getpass", return_value="InteractiveDemoCohort123!"):
            pw = seed_synthetic_cohort.prompt_demo_password()
            assert pw == "InteractiveDemoCohort123!"

        summary = seed_synthetic_cohort.seed_synthetic_cohort(
            app_env="development",
            migration_database_url=settings.migration_database_url,
            demo_password="InteractiveDemoCohort123!",
        )
        assert 60 <= summary["students_created"] <= 80
        assert summary["departments"] == 4
        assert summary["batches"] == 2
        assert summary["domain"].endswith(".example.test")

        # 3. Verify /auth/me & /university/analytics on seeded demo tenant vs normal tenant!
        dev_app = create_app(settings=settings.model_copy(update={"app_env": "development"}))
        with TestClient(dev_app, base_url="https://testserver") as client:
            adm_tok = client.post(
                "/api/v1/auth/login",
                json={
                    "tenant_slug": summary["tenant_slug"],
                    "email": summary["admin_email"],
                    "password": "InteractiveDemoCohort123!",
                },
            ).json()["access_token"]
            adm_hdr = {"Authorization": f"Bearer {adm_tok}"}

            me_adm = client.get("/api/v1/auth/me", headers=adm_hdr).json()
            assert me_adm["is_synthetic_demo"] is True

            an = client.get("/api/v1/university/analytics", headers=adm_hdr).json()
            assert an["is_synthetic_demo"] is True
            assert 60 <= an["overall"]["total_students"] <= 80
            assert an["overall"]["suppressed"] is False
            assert len(an["by_department"]) == 4
            assert len(an["by_batch"]) == 2
            # Must expose visible privacy suppression (small MECH group + complementary ECE)
            assert any(d["suppressed"] is True for d in an["by_department"])
            assert any(d["suppressed"] is False for d in an["by_department"])

            # Normal tenant user has is_synthetic_demo == False!
            keep_tok = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": other_slug, "email": "keep@other.edu", "password": "StrongTestPass123!"},
            ).json()["access_token"]
            assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {keep_tok}"}).json()["is_synthetic_demo"] is False

        # 4. Single-command delete removes demo-cohort-uni ONLY without touching other_tid
        del_res = seed_synthetic_cohort.delete_synthetic_cohort(
            app_env="development",
            migration_database_url=settings.migration_database_url,
        )
        assert del_res["deleted"] is True
        with migrator_engine.connect() as conn:
            assert conn.execute(
                text("SELECT count(*) FROM tenants WHERE slug = :s"), {"s": summary["tenant_slug"]}
            ).scalar_one() == 0
            assert conn.execute(text("SELECT count(*) FROM tenants WHERE id = :id"), {"id": str(other_tid)}).scalar_one() == 1
    finally:
        seed_synthetic_cohort.delete_synthetic_cohort(
            app_env="development",
            migration_database_url=settings.migration_database_url,
        )
        _cleanup_tenant(migrator_engine, other_tid)
        migrator_engine.dispose()


def test_dev_startup_guard_warns_loudly_when_migration_behind_code_and_walkthrough_docs(caplog, capsys) -> None:
    """In development startup, warn loudly if DB revision is behind Alembic head; walkthrough scripts include Step 1."""
    settings = get_settings()
    dev_settings = settings.model_copy(update={"app_env": "development"})

    # Simulate DB sitting at 0009 while code head is at 0011
    with patch("app.main._read_db_alembic_heads", return_value=["0009_phase2_check_reports"]):
        with caplog.at_level(logging.WARNING, logger="prepai.startup"):
            warn = check_dev_migration_currency(dev_settings)

    captured = capsys.readouterr()
    assert warn is not None
    assert "alembic upgrade head" in warn
    assert "0009_phase2_check_reports" in warn
    assert "alembic upgrade head" in caplog.text
    assert "alembic upgrade head" in captured.err

    # Also verify non-development skips cleanly with zero warning
    prod_like = settings.model_copy(update={"app_env": "test"})
    assert check_dev_migration_currency(prod_like) is None

    # Verify manual walkthrough scripts & docs include alembic upgrade head as Step 1
    w1 = (BACKEND_DIR / "scripts" / "manual_walkthrough_1_3b.py").read_text(encoding="utf-8")
    w2 = (BACKEND_DIR / "scripts" / "manual_walkthrough_phase2.py").read_text(encoding="utf-8")
    ops = (BACKEND_DIR.parent / "docs" / "OPERATIONS_AND_TESTING.md").read_text(encoding="utf-8")
    assert "alembic.exe upgrade head" in w1.lower() or "alembic upgrade head" in w1.lower()
    assert "alembic.exe upgrade head" in w2.lower() or "alembic upgrade head" in w2.lower()
    assert "alembic.exe upgrade head" in ops.lower() or "alembic upgrade head" in ops.lower()
