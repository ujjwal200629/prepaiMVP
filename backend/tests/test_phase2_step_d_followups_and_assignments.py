"""Phase 2 Step D follow-up & student cohort assignment TDD tests (Options A & B)."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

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
from app.main import app as module_app
from app.main import create_app


BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = BACKEND_DIR.parent
SEED_DIR = BACKEND_DIR / "content_seeds" / "data_analyst"


class CapturingEmailSender(EmailSender):
    """Capture sent OTPs and invite tokens strictly in memory during tests."""

    def __init__(self) -> None:
        self.otps: list[dict[str, str]] = []
        self.invites: list[dict[str, str]] = []

    def send_otp(self, *, to_email: str, otp_code: str, tenant_slug: str, app_env: str) -> None:
        del app_env
        self.otps.append({"to_email": to_email, "otp_code": otp_code, "tenant_slug": tenant_slug})

    def send_invite(
        self, *, to_email: str, invite_token: str, tenant_slug: str, role: str, app_env: str
    ) -> None:
        del app_env
        self.invites.append(
            {"to_email": to_email, "invite_token": invite_token, "tenant_slug": tenant_slug, "role": role}
        )


def _seed_tenant_user(
    migrator_engine,
    *,
    tenant_id: uuid.UUID,
    slug: str,
    email: str,
    role: str,
    allowed_domains: list[str],
    verified: bool = True,
) -> uuid.UUID:
    uid = uuid.uuid4()
    with migrator_engine.begin() as conn:
        if not conn.execute(text("SELECT 1 FROM tenants WHERE id = :id"), {"id": str(tenant_id)}).first():
            conn.execute(
                text(
                    "INSERT INTO tenants (id, slug, name, allowed_domains) VALUES (:id, :slug, :name, :domains)"
                ),
                {
                    "id": str(tenant_id),
                    "slug": slug,
                    "name": f"Uni {slug}",
                    "domains": allowed_domains,
                },
            )
        set_tenant_context(conn, tenant_id)
        conn.execute(
            text(
                "INSERT INTO users (id, tenant_id, email, full_name, password_hash, is_email_verified) "
                "VALUES (:id, :tid, :mail, 'Test User', :pw, :ver)"
            ),
            {
                "id": str(uid),
                "tid": str(tenant_id),
                "mail": email,
                "pw": hash_password("StrongTestPass123!"),
                "ver": verified,
            },
        )
        conn.execute(
            text(
                "INSERT INTO memberships (id, tenant_id, user_id, role, is_active) VALUES (:id, :tid, :uid, :role, true)"
            ),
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


def test_0010_migration_up_down_up_and_rls_security_definer_meta_checks() -> None:
    """0010 upgrades/downgrades cleanly and keeps 100% RLS + SECURITY DEFINER + same-tenant invite FKs."""
    settings = get_settings()
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", settings.migration_database_url)

    command.upgrade(cfg, "head")
    command.downgrade(cfg, "0009_phase2_check_reports")
    command.upgrade(cfg, "head")

    migrator_engine = create_engine(settings.migration_database_url, future=True)
    try:
        with migrator_engine.connect() as conn:
            assert find_unprotected_tenant_tables(conn) == []
            assert find_unsafe_security_definer_functions(conn) == []
    finally:
        migrator_engine.dispose()


def test_uvicorn_factory_and_app_alias_match_and_docs_consistent() -> None:
    """Confirm app.main:create_app --factory matches app.main:app and docs match the canonical command."""
    factory_app = create_app()
    alias_paths = set(module_app.openapi()["paths"].keys())
    factory_paths = set(factory_app.openapi()["paths"].keys())
    assert alias_paths == factory_paths
    assert "/api/v1/university/assignments/by-email" in factory_paths

    readme_text = (ROOT_DIR / "README.md").read_text(encoding="utf-8")
    ops_text = (ROOT_DIR / "docs" / "OPERATIONS_AND_TESTING.md").read_text(encoding="utf-8")
    assert "app.main:create_app --factory" in readme_text
    assert "app.main:create_app --factory" in ops_text


def test_cooldowns_and_round_reset_use_server_clock_only() -> None:
    """Client-supplied timestamps or HTTP Date headers cannot shorten or bypass diagnostic or Stage 2 cooldowns."""
    settings = get_settings().model_copy(update={"app_env": "development"})
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)

    tid = uuid.uuid4()
    slug = f"clk-{tid.hex[:8]}"
    try:
        _seed_tenant_user(
            migrator_engine,
            tenant_id=tid,
            slug=slug,
            email="stu@clk.edu",
            role="student",
            allowed_domains=["clk.edu"],
        )
        app = create_app(settings=settings)
        with TestClient(app, base_url="https://testserver") as client:
            tok = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "stu@clk.edu", "password": "StrongTestPass123!"},
            ).json()["access_token"]
            hdr = {"Authorization": f"Bearer {tok}"}
            assert client.post("/api/v1/student/consent", headers=hdr, json={"purpose": "core_analytics", "granted": True}).status_code == 201

            # 1. Diagnostic 14-day cooldown: submit attempt, then spoof future Date/body/query on start -> still 409!
            start1 = client.post("/api/v1/student/diagnostic/start", headers=hdr)
            assert start1.status_code == 200
            aid = start1.json()["attempt_id"]
            q0 = start1.json()["questions"][0]
            spoof_headers = {**hdr, "Date": "Tue, 01 Jan 2099 00:00:00 GMT"}
            sub = client.post(
                f"/api/v1/student/diagnostic/{aid}/submit",
                headers=spoof_headers,
                json={
                    "answers": {q0["question_id"]: q0["options"][0]["key"]},
                    "submitted_at": "2020-01-01T00:00:00Z",
                    "now": "2099-01-01T00:00:00Z",
                },
            )
            assert sub.status_code == 200

            retake = client.post(
                "/api/v1/student/diagnostic/start?now=2099-01-01T00:00:00Z",
                headers=spoof_headers,
                json={"now": "2099-01-01T00:00:00Z", "cooldown_until": "2020-01-01T00:00:00Z"},
            )
            assert retake.status_code == 409
            assert retake.json()["error"]["code"] == "RETAKE_COOLDOWN_ACTIVE"
            assert int(retake.json()["error"]["retry_after_seconds"]) > 13 * 86400

            # 2. Stage 2 24h cooldown & round reset: fail 3 checks, then send future Date/body/query -> still 409!
            with migrator_engine.connect() as conn:
                sid = str(conn.execute(text("SELECT id FROM skills WHERE slug = 'sql_select_where'")).scalar_one())

            chk_get = client.get(f"/api/v1/student/skills/{sid}/check-item", headers=hdr).json()
            cid = chk_get["check_item"]["check_item_id"]
            with migrator_engine.connect() as conn:
                correct = conn.execute(
                    text("SELECT correct_option_key FROM skill_check_items WHERE id = :id"), {"id": cid}
                ).scalar_one()
            wrong = "b" if correct != "b" else "c"

            server_before = datetime.now(timezone.utc)
            for idx in range(3):
                r_fail = client.post(
                    f"/api/v1/student/skills/{sid}/complete-learning",
                    headers=spoof_headers,
                    json={
                        "check_item_id": cid,
                        "selected_option_key": wrong,
                        "attempted_at": "2020-01-01T00:00:00Z" if idx < 2 else "2099-01-01T00:00:00Z",
                        "now": "2099-01-01T00:00:00Z",
                    },
                )
                assert r_fail.status_code == 200 and r_fail.json()["passed"] is False

            blocked_get = client.get(
                f"/api/v1/student/skills/{sid}/check-item?now=2099-01-01T00:00:00Z",
                headers=spoof_headers,
            )
            assert blocked_get.status_code == 409
            assert blocked_get.json()["error"]["code"] == "LEARNING_CHECK_COOLDOWN_ACTIVE"
            assert int(blocked_get.json()["error"]["retry_after_seconds"]) >= 23 * 3600

            blocked_post = client.post(
                f"/api/v1/student/skills/{sid}/complete-learning?now=2099-01-01T00:00:00Z",
                headers=spoof_headers,
                json={"check_item_id": cid, "selected_option_key": correct, "attempted_at": "2099-01-01T00:00:00Z"},
            )
            assert blocked_post.status_code == 409
            next_at = datetime.fromisoformat(blocked_post.json()["error"]["next_allowed_at"])
            assert (next_at - server_before).total_seconds() >= 23 * 3600

            rm = client.get("/api/v1/student/roadmap?now=2099-01-01T00:00:00Z", headers=spoof_headers).json()
            target_skill = next(s for s in rm["skills"] if s["skill_id"] == sid)
            assert target_skill["check_status"]["in_cooldown"] is True
            assert target_skill["check_status"]["retry_after_seconds"] >= 23 * 3600
    finally:
        _cleanup_tenant(migrator_engine, tid)
        migrator_engine.dispose()


def test_completion_denominator_unassigned_only_in_overall_and_stage2_excluded_from_university() -> None:
    """Denominator = active verified students (even unstarted); unassigned only in overall; Stage 2 never affects analytics."""
    settings = get_settings().model_copy(update={"app_env": "development"})
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)

    tid = uuid.uuid4()
    slug = f"denom-{tid.hex[:6]}"
    try:
        _seed_tenant_user(
            migrator_engine, tenant_id=tid, slug=slug, email="tpo@den.edu", role="university_admin", allowed_domains=["den.edu"]
        )
        # 8 CSE students (only 5 will submit diagnostics -> 3 unstarted! Denominator MUST include all 8!)
        cse_uids = [
            _seed_tenant_user(
                migrator_engine, tenant_id=tid, slug=slug, email=f"cse{i}@den.edu", role="student", allowed_domains=["den.edu"]
            )
            for i in range(8)
        ]
        # 2 unassigned verified students (no department, no batch)
        unassigned_uids = [
            _seed_tenant_user(
                migrator_engine, tenant_id=tid, slug=slug, email=f"una{i}@den.edu", role="student", allowed_domains=["den.edu"]
            )
            for i in range(2)
        ]
        # 1 unverified OTP-pending signup -> MUST NOT inflate enrollment denominator!
        _seed_tenant_user(
            migrator_engine,
            tenant_id=tid,
            slug=slug,
            email="pending@den.edu",
            role="student",
            allowed_domains=["den.edu"],
            verified=False,
        )

        app = create_app(settings=settings)
        with TestClient(app, base_url="https://testserver") as client:
            adm_tok = client.post(
                "/api/v1/auth/login", json={"tenant_slug": slug, "email": "tpo@den.edu", "password": "StrongTestPass123!"}
            ).json()["access_token"]
            hdr = {"Authorization": f"Bearer {adm_tok}"}

            d_cse = client.post("/api/v1/university/departments", headers=hdr, json={"code": "CSE", "name": "CSE"}).json()["id"]
            b_2027 = client.post("/api/v1/university/batches", headers=hdr, json={"code": "2027", "label": "2027"}).json()["id"]

            for uid in cse_uids:
                assert client.patch(
                    "/api/v1/university/assignments",
                    headers=hdr,
                    json={"student_user_id": str(uid), "department_id": d_cse, "batch_id": b_2027},
                ).status_code == 200

            # Step 1: Promote 6 CSE students on Stage 2 short checks WITHOUT any submitted diagnostic!
            with migrator_engine.begin() as conn:
                set_tenant_context(conn, tid)
                skill_ids = list(conn.execute(text("SELECT id FROM skills ORDER BY slug LIMIT 2")).scalars().all())
                for suid in cse_uids[:6]:
                    for sid in skill_ids:
                        conn.execute(
                            text(
                                "INSERT INTO student_skill_evidence (id, tenant_id, student_id, skill_id, stage, stage2_method, confidence, source_type) "
                                "VALUES (:id, :tid, :uid, :sid, 'learning_completed', 'check_passed', 0.350, 'learning_check')"
                            ),
                            {"id": str(uuid.uuid4()), "tid": str(tid), "uid": str(suid), "sid": str(sid)},
                        )

            an0 = client.get("/api/v1/university/analytics", headers=hdr).json()
            assert an0["overall"]["total_students"] == 10  # 8 CSE + 2 unassigned (NOT pending user!)
            assert an0["overall"]["completed_students"] == 0  # Stage 2 checks NEVER count as completed or verified!
            assert an0["pillar_distribution"] == []
            assert "readiness" not in json.dumps(an0).lower()
            assert "learning_completed" not in json.dumps(an0).lower()

            # Unassigned students MUST NOT appear as an UNASSIGNED row in by_department / by_batch!
            assert [d["code"] for d in an0["by_department"]] == ["CSE"]
            assert [b["code"] for b in an0["by_batch"]] == ["2027"]
            # Because 2 unassigned (<5) exist, CSE (8) IS suppressed so 10 - 8 = 2 cannot be subtracted!
            assert an0["by_department"][0]["suppressed"] is True
            assert an0["by_department"][0]["total_students"] is None

            # Step 2: Now 5 CSE students submit diagnostics (3 remain unstarted, 2 unassigned have 0)
            with migrator_engine.begin() as conn:
                set_tenant_context(conn, tid)
                for suid in cse_uids[:5]:
                    conn.execute(
                        text(
                            "INSERT INTO diagnostic_attempts (id, tenant_id, student_id, track, status, question_order_json, submitted_at) "
                            "VALUES (:id, :tid, :uid, 'data_analyst', 'submitted', '[]'::jsonb, now())"
                        ),
                        {"id": str(uuid.uuid4()), "tid": str(tid), "uid": str(suid)},
                    )

            an1 = client.get("/api/v1/university/analytics", headers=hdr).json()
            assert an1["overall"]["total_students"] == 10  # All 10 registered verified students (not just 5 who started!)
            assert an1["overall"]["completed_students"] == 5
            assert an1["overall"]["completion_rate_pct"] == 50.0
            # CSE stays suppressed while unassigned=2 (<5) to prevent 10 - 8 = 2 recovery
            assert an1["by_department"][0]["suppressed"] is True

            # Step 3: Add 3 more unassigned students (total unassigned = 5 >= 5, completed=0)
            for i in range(3):
                _seed_tenant_user(
                    migrator_engine, tenant_id=tid, slug=slug, email=f"una_extra{i}@den.edu", role="student", allowed_domains=["den.edu"]
                )
            an2 = client.get("/api/v1/university/analytics", headers=hdr).json()
            assert an2["overall"]["total_students"] == 13
            assert [d["code"] for d in an2["by_department"]] == ["CSE"]
            # Now 13 - 8 = 5 >= 5 -> CSE enrolled count passes privacy rules! (completion may still complement-suppress if unassigned completed=0 or 5 inc)
            assert an2["by_department"][0]["suppressed"] is False
            assert an2["by_department"][0]["total_students"] == 8

            # Step 4: Promote additional Stage 2 skills for unassigned & CSE students -> zero change to any university figure or readiness!
            with migrator_engine.begin() as conn:
                set_tenant_context(conn, tid)
                more_skills = list(conn.execute(text("SELECT id FROM skills ORDER BY slug DESC LIMIT 3")).scalars().all())
                for suid in unassigned_uids + cse_uids:
                    for sid in more_skills:
                        conn.execute(
                            text(
                                "INSERT INTO student_skill_evidence (id, tenant_id, student_id, skill_id, stage, stage2_method, confidence, source_type) "
                                "VALUES (:id, :tid, :uid, :sid, 'learning_completed', 'check_passed', 0.350, 'learning_check') "
                                "ON CONFLICT (tenant_id, student_id, skill_id) DO NOTHING"
                            ),
                            {"id": str(uuid.uuid4()), "tid": str(tid), "uid": str(suid), "sid": str(sid)},
                        )
            an3 = client.get("/api/v1/university/analytics", headers=hdr).json()
            assert an3 == an2
            assert "readiness" not in json.dumps(an3).lower()
            assert "verified" not in json.dumps(an3).lower()
    finally:
        _cleanup_tenant(migrator_engine, tid)
        migrator_engine.dispose()


def test_option_a_invites_with_optional_department_and_batch_same_tenant_only() -> None:
    """Option A: invites carry optional department_id and batch_id (same-tenant students only) and apply on accept-invite."""
    settings = get_settings().model_copy(update={"app_env": "development"})
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)

    t1, t2 = uuid.uuid4(), uuid.uuid4()
    s1, s2 = f"inva-{t1.hex[:6]}", f"invb-{t2.hex[:6]}"
    mailer = CapturingEmailSender()
    try:
        _seed_tenant_user(
            migrator_engine, tenant_id=t1, slug=s1, email="adm@inva.edu", role="university_admin", allowed_domains=["inva.edu"]
        )
        _seed_tenant_user(
            migrator_engine, tenant_id=t2, slug=s2, email="adm@invb.edu", role="university_admin", allowed_domains=["invb.edu"]
        )
        app = create_app(settings=settings, email_sender=mailer)
        with TestClient(app, base_url="https://testserver") as client:
            tok1 = client.post("/api/v1/auth/login", json={"tenant_slug": s1, "email": "adm@inva.edu", "password": "StrongTestPass123!"}).json()["access_token"]
            tok2 = client.post("/api/v1/auth/login", json={"tenant_slug": s2, "email": "adm@invb.edu", "password": "StrongTestPass123!"}).json()["access_token"]
            h1 = {"Authorization": f"Bearer {tok1}"}
            h2 = {"Authorization": f"Bearer {tok2}"}

            d1 = client.post("/api/v1/university/departments", headers=h1, json={"code": "CSE", "name": "CSE"}).json()["id"]
            b1 = client.post("/api/v1/university/batches", headers=h1, json={"code": "2027", "label": "2027"}).json()["id"]
            d2 = client.post("/api/v1/university/departments", headers=h2, json={"code": "ECE", "name": "ECE"}).json()["id"]
            b2 = client.post("/api/v1/university/batches", headers=h2, json={"code": "2028", "label": "2028"}).json()["id"]

            # 1. Cross-tenant department_id or batch_id MUST be rejected cleanly!
            x_dept = client.post(
                "/api/v1/admin/invites",
                headers=h1,
                json={"email": "newstu@inva.edu", "role": "student", "department_id": d2, "batch_id": b1},
            )
            assert x_dept.status_code == 404
            x_batch = client.post(
                "/api/v1/admin/invites",
                headers=h1,
                json={"email": "newstu@inva.edu", "role": "student", "department_id": d1, "batch_id": b2},
            )
            assert x_batch.status_code == 404

            # 2. Non-student invite with cohort MUST fail!
            bad_role = client.post(
                "/api/v1/admin/invites",
                headers=h1,
                json={"email": "staff@inva.edu", "role": "university_staff", "department_id": d1},
            )
            assert bad_role.status_code == 400

            # 3. Valid same-tenant student invite carrying department_id + batch_id
            ok_inv = client.post(
                "/api/v1/admin/invites",
                headers=h1,
                json={"email": "invited.stu@inva.edu", "role": "student", "department_id": d1, "batch_id": b1},
            )
            assert ok_inv.status_code == 201
            assert ok_inv.json()["department_id"] == d1
            assert ok_inv.json()["batch_id"] == b1

            listed = client.get("/api/v1/admin/invites", headers=h1).json()["invites"]
            assert listed[0]["department_id"] == d1 and listed[0]["batch_id"] == b1

            raw_invite = mailer.invites[-1]["invite_token"]
            acc = client.post(
                "/api/v1/auth/accept-invite",
                json={
                    "tenant_slug": s1,
                    "email": "invited.stu@inva.edu",
                    "invite_token": raw_invite,
                    "full_name": "Invited Student",
                    "password": "StrongStudentPass123!",
                },
            )
            assert acc.status_code == 200
            otp = mailer.otps[-1]["otp_code"]
            ver = client.post(
                "/api/v1/auth/verify-otp",
                json={"tenant_slug": s1, "email": "invited.stu@inva.edu", "otp_code": otp},
            )
            assert ver.status_code == 200

            stu_tok = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": s1, "email": "invited.stu@inva.edu", "password": "StrongStudentPass123!"},
            ).json()["access_token"]
            stu_hdr = {"Authorization": f"Bearer {stu_tok}"}
            assert client.post("/api/v1/student/consent", headers=stu_hdr, json={"purpose": "core_analytics", "granted": True}).status_code == 201
            prof = client.get("/api/v1/student/profile", headers=stu_hdr).json()
            assert prof["department_id"] == d1
            assert prof["batch_id"] == b1
    finally:
        _cleanup_tenant(migrator_engine, t1)
        _cleanup_tenant(migrator_engine, t2)
        migrator_engine.dispose()


def test_option_b_exact_email_assignment_mitigations_and_anti_enumeration() -> None:
    """Option B: exact institutional email cohort assignment with 200-cap, 20/hr rate limit, allowlist, count-only audit, and zero user search."""
    settings = get_settings().model_copy(
        update={
            "app_env": "development",
            "university_email_assignment_rate_limit": 20,
            "university_email_assignment_window_seconds": 3600,
        }
    )
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)

    t1, t2 = uuid.uuid4(), uuid.uuid4()
    s1, s2 = f"optba-{t1.hex[:6]}", f"optbb-{t2.hex[:6]}"
    try:
        adm1_uid = _seed_tenant_user(
            migrator_engine, tenant_id=t1, slug=s1, email="adm@uni1.edu", role="university_admin", allowed_domains=["uni1.edu"]
        )
        _seed_tenant_user(
            migrator_engine, tenant_id=t1, slug=s1, email="staff@uni1.edu", role="university_staff", allowed_domains=["uni1.edu"]
        )
        stu1_uid = _seed_tenant_user(
            migrator_engine, tenant_id=t1, slug=s1, email="stu1@uni1.edu", role="student", allowed_domains=["uni1.edu"]
        )
        stu2_uid = _seed_tenant_user(
            migrator_engine, tenant_id=t1, slug=s1, email="stu2@uni1.edu", role="student", allowed_domains=["uni1.edu"]
        )
        _seed_tenant_user(
            migrator_engine, tenant_id=t1, slug=s1, email="unverified@uni1.edu", role="student", allowed_domains=["uni1.edu"], verified=False
        )
        _seed_tenant_user(
            migrator_engine, tenant_id=t2, slug=s2, email="other@uni2.edu", role="student", allowed_domains=["uni2.edu"]
        )

        app = create_app(settings=settings)
        with TestClient(app, base_url="https://testserver") as client:
            adm_tok = client.post("/api/v1/auth/login", json={"tenant_slug": s1, "email": "adm@uni1.edu", "password": "StrongTestPass123!"}).json()["access_token"]
            stf_tok = client.post("/api/v1/auth/login", json={"tenant_slug": s1, "email": "staff@uni1.edu", "password": "StrongTestPass123!"}).json()["access_token"]
            stu_tok = client.post("/api/v1/auth/login", json={"tenant_slug": s1, "email": "stu1@uni1.edu", "password": "StrongTestPass123!"}).json()["access_token"]
            h_adm = {"Authorization": f"Bearer {adm_tok}"}
            h_stf = {"Authorization": f"Bearer {stf_tok}"}
            h_stu = {"Authorization": f"Bearer {stu_tok}"}

            d1 = client.post("/api/v1/university/departments", headers=h_adm, json={"code": "CSE", "name": "CSE"}).json()["id"]
            b1 = client.post("/api/v1/university/batches", headers=h_adm, json={"code": "2027", "label": "2027"}).json()["id"]

            # 1. Zero user list or search endpoints exist anywhere
            for path in ("/api/v1/university/users", "/api/v1/university/students", "/api/v1/university/users/search", "/api/v1/admin/users"):
                assert client.get(path, headers=h_adm).status_code == 404

            # 2. RBAC: university_staff and student receive 403
            assert client.post("/api/v1/university/assignments/by-email", headers=h_stf, json={"emails": ["stu1@uni1.edu"], "department_id": d1}).status_code == 403
            assert client.post("/api/v1/university/assignments/by-email", headers=h_stu, json={"emails": ["stu1@uni1.edu"], "department_id": d1}).status_code == 403

            # 3. Enumeration & cross-tenant comparison:
            # existing same-tenant vs non-existing vs other-tenant vs off-domain vs non-student vs unverified
            r_exist = client.post("/api/v1/university/assignments/by-email", headers=h_adm, json={"emails": ["stu1@uni1.edu"], "department_id": d1, "batch_id": b1})
            r_missing = client.post("/api/v1/university/assignments/by-email", headers=h_adm, json={"emails": ["missing@uni1.edu"], "department_id": d1, "batch_id": b1})
            r_other = client.post("/api/v1/university/assignments/by-email", headers=h_adm, json={"emails": ["other@uni2.edu"], "department_id": d1, "batch_id": b1})
            r_domain = client.post("/api/v1/university/assignments/by-email", headers=h_adm, json={"emails": ["outsider@gmail.com"], "department_id": d1, "batch_id": b1})
            r_staff = client.post("/api/v1/university/assignments/by-email", headers=h_adm, json={"emails": ["staff@uni1.edu"], "department_id": d1, "batch_id": b1})
            r_unver = client.post("/api/v1/university/assignments/by-email", headers=h_adm, json={"emails": ["unverified@uni1.edu"], "department_id": d1, "batch_id": b1})

            for r in (r_exist, r_missing, r_other, r_domain, r_staff, r_unver):
                assert r.status_code == 200
                assert list(r.json().keys()) == ["assignments_applied"]

            assert r_exist.json() == {"assignments_applied": 1}
            assert r_missing.json() == {"assignments_applied": 0}
            # Non-existing, other-tenant, off-domain, non-student, unverified MUST be byte-for-byte indistinguishable!
            assert r_other.json() == r_missing.json()
            assert r_domain.json() == r_missing.json()
            assert r_staff.json() == r_missing.json()
            assert r_unver.json() == r_missing.json()

            # Duplicate email in single batch only counts once
            r_dup = client.post(
                "/api/v1/university/assignments/by-email",
                headers=h_adm,
                json={"emails": ["stu2@uni1.edu", "STU2@UNI1.EDU", "noone@uni1.edu", "other@uni2.edu"], "department_id": d1, "batch_id": b1},
            )
            assert r_dup.status_code == 200 and r_dup.json() == {"assignments_applied": 1}

            # Verify both students now hold d1/b1 on student_profiles
            with migrator_engine.connect() as conn:
                set_tenant_context(conn, t1)
                for suid in (stu1_uid, stu2_uid):
                    pr = conn.execute(
                        text("SELECT department_id, batch_id FROM student_profiles WHERE user_id = :u"),
                        {"u": str(suid)},
                    ).mappings().one()
                    assert str(pr["department_id"]) == d1 and str(pr["batch_id"]) == b1

            # 4. Cap at 200 emails (201 rejected with generic validation error)
            too_many = [f"x{i}@uni1.edu" for i in range(201)]
            r_cap = client.post("/api/v1/university/assignments/by-email", headers=h_adm, json={"emails": too_many, "department_id": d1})
            assert r_cap.status_code == 422
            assert "x0@uni1.edu" not in r_cap.text

            # 5. Audit log records every call with admin ID, submitted/applied counts, timestamp — and ZERO emails!
            with migrator_engine.connect() as conn:
                set_tenant_context(conn, t1)
                aud_rows = conn.execute(
                    text(
                        "SELECT actor_id, metadata, created_at FROM audit_logs "
                        "WHERE action = 'student_cohort_assigned_by_email' ORDER BY created_at ASC"
                    )
                ).mappings().all()
            assert len(aud_rows) == 7
            for ar in aud_rows:
                assert ar["actor_id"] == adm1_uid
                meta = ar["metadata"]
                assert isinstance(meta["submitted_count"], int) and isinstance(meta["applied_count"], int)
                raw_aud = json.dumps(meta).lower()
                assert "@" not in raw_aud
                assert "stu1" not in raw_aud and "missing" not in raw_aud and "other" not in raw_aud

            # 6. Rate limit (20/hr): we already used 7 allowed calls (422 doesn't consume rate limit? Or consumes before Pydantic? Wait: FastAPI validates body before function runs!).
            for _ in range(13):
                ok_rl = client.post("/api/v1/university/assignments/by-email", headers=h_adm, json={"emails": ["missing@uni1.edu"], "department_id": d1})
                assert ok_rl.status_code == 200
            r_429 = client.post("/api/v1/university/assignments/by-email", headers=h_adm, json={"emails": ["missing@uni1.edu"], "department_id": d1})
            assert r_429.status_code == 429
            assert int(r_429.headers.get("Retry-After", "0")) >= 1
    finally:
        _cleanup_tenant(migrator_engine, t1)
        _cleanup_tenant(migrator_engine, t2)
        migrator_engine.dispose()
