"""Development-only Phase 2 manual HTTP walkthrough.

Walks: register -> OTP verify -> login -> consent -> goal/budget -> start & submit diagnostic
-> view roadmap/gaps & daily plan -> Stage 2 separate check item -> university analytics small-cohort suppression.

Usage:
    # Step 1: apply database migrations
    cd d:\\prepaiMVP\\backend
    d:\\prepaiMVP\\.venv\\Scripts\\alembic.exe upgrade head

    # Step 2: run manual walkthrough
    d:\\prepaiMVP\\.venv\\Scripts\\python.exe scripts\\manual_walkthrough_phase2.py
"""

from __future__ import annotations

import io
import logging
import re
import socket
import sys
import threading
import time
import uuid
from pathlib import Path

import httpx
import uvicorn
from sqlalchemy import create_engine, text

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import Settings, get_settings
from app.core.security import hash_password
from app.db.session import set_tenant_context
from app.domains.catalog.loader import sync_catalog_to_db
from app.main import create_app


SEED_DIR = BACKEND_DIR / "content_seeds" / "data_analyst"


def ensure_development_env(settings: Settings) -> None:
    """Refuse to run walkthrough scripts outside APP_ENV=development."""
    if settings.app_env != "development":
        raise SystemExit(
            f"Refusing Phase 2 walkthrough: APP_ENV must equal 'development' (got {settings.app_env!r})."
        )


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _seed_walkthrough_tenant(
    migrator_url: str,
) -> tuple[uuid.UUID, str, str, list[uuid.UUID], list[uuid.UUID]]:
    """Seed ephemeral walkthrough university tenant with 1 admin, 3 CSE students, and 6 IT students."""
    tid = uuid.uuid4()
    slug = f"p2walk-{tid.hex[:8]}"
    domain = f"{slug}.edu.in"
    engine = create_engine(migrator_url, future=True)
    cse_ids: list[uuid.UUID] = []
    it_ids: list[uuid.UUID] = []

    try:
        sync_catalog_to_db(engine, seed_dir=SEED_DIR, verify_postgres=False)
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO tenants (id, slug, name, allowed_domains) "
                    "VALUES (:id, :slug, :name, :domains)"
                ),
                {
                    "id": str(tid),
                    "slug": slug,
                    "name": f"Phase2 Walkthrough Uni {slug}",
                    "domains": [domain],
                },
            )
            set_tenant_context(conn, tid)

            def _add_user(email: str, role: str) -> uuid.UUID:
                uid = uuid.uuid4()
                conn.execute(
                    text(
                        "INSERT INTO users (id, tenant_id, email, full_name, password_hash, is_email_verified) "
                        "VALUES (:id, :tid, :mail, 'Walkthrough User', :pw, true)"
                    ),
                    {
                        "id": str(uid),
                        "tid": str(tid),
                        "mail": email,
                        "pw": hash_password("WalkthroughPass123!"),
                    },
                )
                conn.execute(
                    text("INSERT INTO memberships (id, tenant_id, user_id, role) VALUES (:id, :tid, :uid, :role)"),
                    {"id": str(uuid.uuid4()), "tid": str(tid), "uid": str(uid), "role": role},
                )
                return uid

            _add_user(f"tpo@{domain}", "university_admin")
            for i in range(3):
                cse_ids.append(_add_user(f"cse.peer{i}@{domain}", "student"))
            for i in range(6):
                it_ids.append(_add_user(f"it.peer{i}@{domain}", "student"))
    finally:
        engine.dispose()
    return tid, slug, domain, cse_ids, it_ids


def _cleanup_walkthrough_tenant(migrator_url: str, tid: uuid.UUID) -> None:
    engine = create_engine(migrator_url, future=True)
    try:
        with engine.begin() as conn:
            set_tenant_context(conn, tid)
            for tbl in (
                "audit_logs",
                "consent_records",
                "invites",
                "email_otps",
                "refresh_sessions",
                "skill_check_attempts",
                "daily_plan_items",
                "daily_plans",
                "evidence_records",
                "student_skill_evidence",
                "student_pillar_diagnostics",
                "attempt_answers",
                "diagnostic_attempts",
                "student_profiles",
                "tenant_batches",
                "tenant_departments",
                "memberships",
                "users",
            ):
                conn.execute(text(f"DELETE FROM {tbl} WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})
    finally:
        engine.dispose()


def run_walkthrough(
    *,
    base_url: str,
    migrator_url: str,
    tenant_slug: str,
    domain: str,
    cse_peer_ids: list[uuid.UUID],
    it_peer_ids: list[uuid.UUID],
    log_buffer: io.StringIO,
) -> None:
    student_email = f"demo.analyst@{domain}"
    student_pw = "WalkthroughPass123!"

    with httpx.Client(base_url=base_url, timeout=20.0) as client:
        # 1. Register student
        r_reg = client.post(
            "/api/v1/auth/register",
            json={
                "tenant_slug": tenant_slug,
                "email": student_email,
                "full_name": "Walkthrough Analyst",
                "password": student_pw,
            },
        )
        print(f"1. POST /api/v1/auth/register -> {r_reg.status_code} {r_reg.json()}")
        assert r_reg.status_code == 202

        # 2. Extract console SIMULATED OTP & verify
        deadline = time.monotonic() + 3.0
        otp_code = ""
        while time.monotonic() < deadline:
            match = re.search(r"\[SIMULATED EMAIL\].*otp=(\d{6})", log_buffer.getvalue())
            if match:
                otp_code = match.group(1)
                break
            time.sleep(0.05)
        assert otp_code, "Expected SIMULATED OTP in console output!"
        r_otp = client.post(
            "/api/v1/auth/verify-otp",
            json={"tenant_slug": tenant_slug, "email": student_email, "otp_code": otp_code},
        )
        print(f"2. POST /api/v1/auth/verify-otp -> {r_otp.status_code} {r_otp.json()}")
        assert r_otp.status_code == 200

        # 3. Login + grant required core_analytics consent
        r_login = client.post(
            "/api/v1/auth/login",
            json={"tenant_slug": tenant_slug, "email": student_email, "password": student_pw},
        )
        assert r_login.status_code == 200
        stu_tok = r_login.json()["access_token"]
        hdr = {"Authorization": f"Bearer {stu_tok}"}
        me = client.get("/api/v1/auth/me", headers=hdr).json()
        stu_id = me["user_id"]
        print(f"3. POST /api/v1/auth/login -> 200 (student_id={stu_id})")

        r_consent = client.post(
            "/api/v1/student/consent",
            headers=hdr,
            json={"purpose": "core_analytics", "granted": True},
        )
        print(f"4. POST /api/v1/student/consent -> {r_consent.status_code} (core_analytics granted)")
        assert r_consent.status_code == 201

        # 4. Set career goal & 25-min daily budget
        r_prof = client.put(
            "/api/v1/student/profile",
            headers=hdr,
            json={"target_track": "data_analyst", "daily_minutes_budget": 25},
        )
        print(f"5. PUT /api/v1/student/profile -> {r_prof.status_code} {r_prof.json()}")
        assert r_prof.status_code == 200

        # 5. Start & submit baseline diagnostic
        r_start = client.post("/api/v1/student/diagnostic/start", headers=hdr)
        assert r_start.status_code == 200
        start_data = r_start.json()
        attempt_id = start_data["attempt_id"]
        print(
            f"6. POST /api/v1/student/diagnostic/start -> 200 "
            f"(attempt_id={attempt_id}, questions={len(start_data['questions'])}, draft_banner={start_data['draft_content_banner']})"
        )

        # Answer using option[0] for all items cleanly to exercise grading pipeline
        answers = {q["question_id"]: q["options"][0]["key"] for q in start_data["questions"]}
        r_sub = client.post(
            f"/api/v1/student/diagnostic/{attempt_id}/submit",
            headers=hdr,
            json={"answers": answers},
        )
        assert r_sub.status_code == 200
        sub_data = r_sub.json()
        print(
            f"7. POST /api/v1/student/diagnostic/{attempt_id}/submit -> 200 "
            f"(overall={sub_data['overall_score_pct']}%, provisional={sub_data['is_provisional']}, pillars={len(sub_data['pillar_results'])})"
        )

        # Immediate retake hits HTTP 409 with next_allowed_date
        r_retake = client.post("/api/v1/student/diagnostic/start", headers=hdr)
        print(f"8. Immediate retake check -> {r_retake.status_code} {r_retake.json()['error']['code']} (next_allowed_date={r_retake.json()['error']['next_allowed_date']})")
        assert r_retake.status_code == 409

        # 6. View roadmap / prioritized gaps & <=4-item daily plan
        r_rm = client.get("/api/v1/student/roadmap", headers=hdr)
        assert r_rm.status_code == 200
        rm_data = r_rm.json()
        top_gap = rm_data["gaps"][0]
        print(
            f"9. GET /api/v1/student/roadmap -> 200 "
            f"(skills={len(rm_data['skills'])}, gaps={len(rm_data['gaps'])}, top_gap={top_gap['slug']}, stage={top_gap['stage_label']})"
        )

        r_plan = client.get("/api/v1/student/plan/today", headers=hdr)
        assert r_plan.status_code == 200
        plan_data = r_plan.json()
        print(
            f"10. GET /api/v1/student/plan/today -> 200 "
            f"(items={len(plan_data['items'])}/4, planned_mins={plan_data['total_planned_mins']}/{plan_data['budget_mins']}, first_reason={plan_data['items'][0]['reason_text']!r})"
        )

        # 7. Pass separate Stage 2 comprehension check for top gap skill
        r_chk_get = client.get(f"/api/v1/student/skills/{top_gap['skill_id']}/check-item", headers=hdr)
        assert r_chk_get.status_code == 200
        chk_item = r_chk_get.json()["check_item"]
        eng = create_engine(migrator_url, future=True)
        try:
            with eng.connect() as conn:
                correct_key = conn.execute(
                    text("SELECT correct_option_key FROM skill_check_items WHERE id = :cid"),
                    {"cid": chk_item["check_item_id"]},
                ).scalar_one()
        finally:
            eng.dispose()
        r_chk_pass = client.post(
            f"/api/v1/student/skills/{top_gap['skill_id']}/complete-learning",
            headers=hdr,
            json={"check_item_id": chk_item["check_item_id"], "selected_option_key": correct_key},
        )
        assert r_chk_pass.status_code == 200
        print(f"11. POST /api/v1/student/skills/{top_gap['slug']}/complete-learning -> 200 {r_chk_pass.json()}")

        # 8. University admin assigns CSE (3 peers + 1 walkthrough student = 4 < 5!) and IT (6 >= 5) and checks analytics suppression
        adm_tok = client.post(
            "/api/v1/auth/login",
            json={"tenant_slug": tenant_slug, "email": f"tpo@{domain}", "password": student_pw},
        ).json()["access_token"]
        adm_hdr = {"Authorization": f"Bearer {adm_tok}"}

        d_cse = client.post("/api/v1/university/departments", headers=adm_hdr, json={"code": "CSE", "name": "Computer Science"}).json()["id"]
        d_it = client.post("/api/v1/university/departments", headers=adm_hdr, json={"code": "IT", "name": "Information Tech"}).json()["id"]
        b_2027 = client.post("/api/v1/university/batches", headers=adm_hdr, json={"code": "2027", "label": "Class of 2027"}).json()["id"]

        for uid in [*cse_peer_ids, stu_id]:
            assert client.patch(
                "/api/v1/university/assignments",
                headers=adm_hdr,
                json={"student_user_id": str(uid), "department_id": d_cse, "batch_id": b_2027},
            ).status_code == 200
        for uid in it_peer_ids:
            assert client.patch(
                "/api/v1/university/assignments",
                headers=adm_hdr,
                json={"student_user_id": str(uid), "department_id": d_it, "batch_id": b_2027},
            ).status_code == 200

        r_an = client.get("/api/v1/university/analytics", headers=adm_hdr)
        assert r_an.status_code == 200
        an = r_an.json()
        dept_map = {d["code"]: d for d in an["by_department"]}
        assert dept_map["CSE"]["suppressed"] is True and dept_map["CSE"]["total_students"] is None
        assert dept_map["IT"]["suppressed"] is True and dept_map["IT"]["total_students"] is None
        print(
            f"12. GET /api/v1/university/analytics -> 200 "
            f"(overall_total={an['overall']['total_students']}, "
            f"CSE_suppressed={dept_map['CSE']['suppressed']} [reason={dept_map['CSE']['suppression_reason']}], "
            f"IT_suppressed={dept_map['IT']['suppressed']} [reason={dept_map['IT']['suppression_reason']}])"
        )


def main() -> None:
    settings = get_settings()
    ensure_development_env(settings)

    tid, slug, domain, cse_peers, it_peers = _seed_walkthrough_tenant(settings.migration_database_url)
    port = _find_free_port()
    log_buffer = io.StringIO()
    handler = logging.StreamHandler(log_buffer)
    handler.setLevel(logging.INFO)
    email_logger = logging.getLogger("prepai.email")
    email_logger.addHandler(handler)

    app = create_app(settings=settings)
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    try:
        while not server.started:
            time.sleep(0.05)
        print(f"Phase 2 walkthrough server started on http://127.0.0.1:{port} (tenant={slug})")
        run_walkthrough(
            base_url=f"http://127.0.0.1:{port}",
            migrator_url=settings.migration_database_url,
            tenant_slug=slug,
            domain=domain,
            cse_peer_ids=cse_peers,
            it_peer_ids=it_peers,
            log_buffer=log_buffer,
        )
    finally:
        server.should_exit = True
        thread.join(timeout=5.0)
        email_logger.removeHandler(handler)
        _cleanup_walkthrough_tenant(settings.migration_database_url, tid)
        print("Phase 2 walkthrough teardown and tenant cleanup completed.")


if __name__ == "__main__":
    main()
