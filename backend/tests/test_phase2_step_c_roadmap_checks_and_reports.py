"""Phase 2 Step C TDD tests: migration 0009 check-item reports, Stage 2 check rotation & explanation secrecy,
plan mark-done non-promotion, and prerequisite-ordered roadmap payload."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError, ProgrammingError

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.rls import find_unsafe_security_definer_functions, find_unprotected_tenant_tables
from app.db.session import set_tenant_context
from app.domains.catalog.approval import (
    export_content_review_pack,
    load_question_problem_reports_by_slug,
)
from app.domains.catalog.loader import sync_catalog_to_db
from app.main import create_app


BACKEND_DIR = Path(__file__).resolve().parents[1]
SEED_DIR = BACKEND_DIR / "content_seeds" / "data_analyst"


def _seed_student(migrator_engine, *, tenant_id: uuid.UUID, slug: str, email: str) -> uuid.UUID:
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
                "VALUES (:id, :tid, :mail, 'StepC Student', :pw, true)"
            ),
            {"id": str(uid), "tid": str(tenant_id), "mail": email, "pw": hash_password("StrongTestPass123!")},
        )
        conn.execute(
            text("INSERT INTO memberships (id, tenant_id, user_id, role) VALUES (:id, :tid, :uid, 'student')"),
            {"id": str(uuid.uuid4()), "tid": str(tenant_id), "uid": str(uid)},
        )
    return uid


def _cleanup_tenant(migrator_engine, tid: uuid.UUID) -> None:
    with migrator_engine.begin() as conn:
        set_tenant_context(conn, tid)
        for tbl in (
            "audit_logs",
            "consent_records",
            "refresh_sessions",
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
            "memberships",
            "users",
        ):
            conn.execute(text(f"DELETE FROM {tbl} WHERE tenant_id = :tid"), {"tid": str(tid)})
        conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})


def test_0009_migration_up_down_up_and_rls_security_definer_meta_checks() -> None:
    """0009 upgrades/downgrades cleanly and preserves 100% RLS and SECURITY DEFINER coverage."""
    settings = get_settings()
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", settings.migration_database_url)

    command.upgrade(cfg, "head")
    command.downgrade(cfg, "0008_phase2_q_reports_resume")
    command.upgrade(cfg, "head")

    migrator_engine = create_engine(settings.migration_database_url, future=True)
    try:
        with migrator_engine.connect() as conn:
            assert find_unprotected_tenant_tables(conn) == []
            assert find_unsafe_security_definer_functions(conn) == []
    finally:
        migrator_engine.dispose()


def test_stage2_check_rotates_items_hides_key_and_explanation_until_pass_or_exhausted() -> None:
    """API never leaks check key/explanation early; rotates items across attempts; reveals explanation only on pass or exhaustion."""
    settings = get_settings().model_copy(update={"app_env": "development"})
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)

    tid = uuid.uuid4()
    slug = f"chkrot-{tid.hex[:6]}"
    try:
        uid = _seed_student(migrator_engine, tenant_id=tid, slug=slug, email="stu@chkrot.edu")
        with migrator_engine.connect() as conn:
            sid_row = conn.execute(
                text("SELECT id FROM skills WHERE slug = 'excel_data_types'")
            ).mappings().one()
            sid = str(sid_row["id"])
            chk_rows = conn.execute(
                text(
                    "SELECT id, slug, correct_option_key, explanation "
                    "FROM skill_check_items WHERE skill_id = :sid ORDER BY slug ASC"
                ),
                {"sid": sid},
            ).mappings().all()
            assert len(chk_rows) >= 2
            ans_by_id = {str(r["id"]): str(r["correct_option_key"]) for r in chk_rows}

        app = create_app(settings=settings)
        with TestClient(app, base_url="https://testserver") as client:
            tok = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "stu@chkrot.edu", "password": "StrongTestPass123!"},
            ).json()["access_token"]
            hdr = {"Authorization": f"Bearer {tok}"}
            assert client.post("/api/v1/student/consent", headers=hdr, json={"purpose": "core_analytics", "granted": True}).status_code == 201

            assert settings.learning_check_retry_cooldown_minutes == 1440  # Default 24-hour cooldown

            # Attempt 1 GET (and extra loads!): key & explanation hidden; loading MUST NOT consume or count attempts!
            for _ in range(3):
                r_probe = client.get(f"/api/v1/student/skills/{sid}/check-item", headers=hdr)
                assert r_probe.status_code == 200
                assert r_probe.json()["attempts_remaining"] == 3
                assert r_probe.json()["attempts_used"] == 0
                assert r_probe.json()["items_required"] == 2
                assert r_probe.json()["items_passed_in_round"] == 0
                assert len(r_probe.json()["resources"]) >= 1
            with migrator_engine.connect() as conn:
                set_tenant_context(conn, tid)
                assert (
                    conn.execute(
                        text("SELECT count(*) FROM skill_check_attempts WHERE student_id = :uid AND skill_id = :sid"),
                        {"uid": str(uid), "sid": sid},
                    ).scalar_one()
                    == 0
                )

            r1 = client.get(f"/api/v1/student/skills/{sid}/check-item", headers=hdr)
            assert r1.status_code == 200
            assert "correct_option_key" not in r1.text
            assert "explanation" not in r1.text
            j1 = r1.json()
            assert j1["attempts_remaining"] == 3
            cid1 = j1["check_item"]["check_item_id"]
            wrong1 = "b" if ans_by_id[cid1] != "b" else "c"

            # Fail #1: remaining=2 -> explanation MUST NOT be returned early! Refreshing GET must stay at remaining=2!
            f1 = client.post(
                f"/api/v1/student/skills/{sid}/complete-learning",
                headers=hdr,
                json={"check_item_id": cid1, "selected_option_key": wrong1},
            )
            assert f1.status_code == 200
            assert "correct_option_key" not in f1.text
            assert "explanation" not in f1.text
            assert f1.json()["passed"] is False
            assert f1.json()["attempts_remaining"] == 2
            assert f1.json()["attempts_exhausted"] is False

            # Refreshing GET multiple times rotates cleanly without resetting or consuming attempts!
            for _ in range(2):
                r_refresh = client.get(f"/api/v1/student/skills/{sid}/check-item", headers=hdr)
                assert r_refresh.status_code == 200
                assert r_refresh.json()["attempts_remaining"] == 2

            # Attempt 2 GET: must rotate to a DIFFERENT check item!
            r2 = client.get(f"/api/v1/student/skills/{sid}/check-item", headers=hdr)
            assert r2.status_code == 200
            assert "correct_option_key" not in r2.text
            assert "explanation" not in r2.text
            j2 = r2.json()
            cid2 = j2["check_item"]["check_item_id"]
            assert cid2 != cid1
            assert j2["attempts_remaining"] == 2
            wrong2 = "b" if ans_by_id[cid2] != "b" else "c"

            # Fail #2: remaining=1 -> explanation STILL omitted!
            f2 = client.post(
                f"/api/v1/student/skills/{sid}/complete-learning",
                headers=hdr,
                json={"check_item_id": cid2, "selected_option_key": wrong2},
            )
            assert f2.status_code == 200
            assert "correct_option_key" not in f2.text
            assert "explanation" not in f2.text
            assert f2.json()["passed"] is False
            assert f2.json()["attempts_remaining"] == 1
            assert f2.json()["attempts_exhausted"] is False

            # Attempt 3 GET: must rotate cleanly (never repeating cid2 back-to-back)
            r3 = client.get(f"/api/v1/student/skills/{sid}/check-item", headers=hdr)
            assert r3.status_code == 200
            assert "correct_option_key" not in r3.text
            assert "explanation" not in r3.text
            cid3 = r3.json()["check_item"]["check_item_id"]
            assert cid3 != cid2
            wrong3 = "b" if ans_by_id[cid3] != "b" else "c"

            # Fail #3 (attempts exhausted): remaining=0, ~24h cooldown starts, review_resources_first=True, explanation NOW shown!
            f3 = client.post(
                f"/api/v1/student/skills/{sid}/complete-learning",
                headers=hdr,
                json={"check_item_id": cid3, "selected_option_key": wrong3},
            )
            assert f3.status_code == 200
            assert "correct_option_key" not in f3.text
            j3 = f3.json()
            assert j3["passed"] is False
            assert j3["attempts_remaining"] == 0
            assert j3["attempts_exhausted"] is True
            assert j3["retry_cooldown_seconds"] >= 23 * 3600
            assert j3["review_resources_first"] is True
            assert j3["next_allowed_at"]
            assert j3["explanation"]

            # Next GET during 24h cooldown -> 409 LEARNING_CHECK_COOLDOWN_ACTIVE
            r4 = client.get(f"/api/v1/student/skills/{sid}/check-item", headers=hdr)
            assert r4.status_code == 409
            err4 = r4.json()["error"]
            assert err4["code"] == "LEARNING_CHECK_COOLDOWN_ACTIVE"
            assert int(err4["retry_after_seconds"]) >= 23 * 3600
            assert err4["next_allowed_at"]

            # Expire 24h cooldown via DB timestamp backdate -> round resets cleanly (0/2 passed, 3/3 attempts)!
            with migrator_engine.begin() as conn:
                set_tenant_context(conn, tid)
                conn.execute(
                    text("UPDATE skill_check_attempts SET attempted_at = :past WHERE student_id = :uid"),
                    {"past": datetime.now(timezone.utc) - timedelta(hours=25), "uid": str(uid)},
                )
            r5 = client.get(f"/api/v1/student/skills/{sid}/check-item", headers=hdr)
            assert r5.status_code == 200
            assert r5.json()["attempts_remaining"] == 3
            assert r5.json()["items_passed_in_round"] == 0
            cid5 = r5.json()["check_item"]["check_item_id"]
            assert cid5 != cid3

            # Pass item 1 of 2 -> NOT promoted yet! Skill stays Stage 0 / None!
            ok_one = client.post(
                f"/api/v1/student/skills/{sid}/complete-learning",
                headers=hdr,
                json={"check_item_id": cid5, "selected_option_key": ans_by_id[cid5]},
            )
            assert ok_one.status_code == 200
            j_one = ok_one.json()
            assert j_one["passed"] is True
            assert j_one["skill_promoted"] is False
            assert j_one["items_passed_in_round"] == 1
            assert j_one["items_required"] == 2
            assert j_one["stage"] is None
            assert j_one["explanation"]

            # Next GET MUST serve the OTHER distinct check item (excluding already-passed cid5)
            r6 = client.get(f"/api/v1/student/skills/{sid}/check-item", headers=hdr)
            assert r6.status_code == 200
            assert r6.json()["items_passed_in_round"] == 1
            cid6 = r6.json()["check_item"]["check_item_id"]
            assert cid6 != cid5

            # Pass item 2 of 2 -> NOW promotes to learning_completed with low confidence 0.35!
            ok_pass = client.post(
                f"/api/v1/student/skills/{sid}/complete-learning",
                headers=hdr,
                json={"check_item_id": cid6, "selected_option_key": ans_by_id[cid6]},
            )
            assert ok_pass.status_code == 200
            ok_j = ok_pass.json()
            assert ok_j["passed"] is True
            assert ok_j["skill_promoted"] is True
            assert ok_j["items_passed_in_round"] == 2
            assert ok_j["items_required"] == 2
            assert ok_j["stage"] == "learning_completed"
            assert ok_j["stage2_method"] == "check_passed"
            assert float(ok_j["confidence"]) == 0.35
            assert ok_j["explanation"]
    finally:
        _cleanup_tenant(migrator_engine, tid)
        migrator_engine.dispose()


def test_marking_plan_item_done_does_not_change_skill_stage_in_roadmap() -> None:
    """Checking off a daily plan task does NOT promote the skill to Stage 2 in /student/roadmap."""
    settings = get_settings().model_copy(update={"app_env": "development"})
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)

    tid = uuid.uuid4()
    slug = f"mrk-{tid.hex[:6]}"
    try:
        _seed_student(migrator_engine, tenant_id=tid, slug=slug, email="stu@mrk.edu")
        app = create_app(settings=settings)
        with TestClient(app, base_url="https://testserver") as client:
            tok = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "stu@mrk.edu", "password": "StrongTestPass123!"},
            ).json()["access_token"]
            hdr = {"Authorization": f"Bearer {tok}"}
            assert client.post("/api/v1/student/consent", headers=hdr, json={"purpose": "core_analytics", "granted": True}).status_code == 201

            plan = client.get("/api/v1/student/plan/today", headers=hdr).json()
            first_item = plan["items"][0]
            done_r = client.post(f"/api/v1/student/plan/items/{first_item['item_id']}/complete", headers=hdr)
            assert done_r.status_code == 200
            assert done_r.json()["stage2_promoted"] is False

            rm = client.get("/api/v1/student/roadmap", headers=hdr).json()
            by_id = {s["skill_id"]: s for s in rm["skills"]}
            sk = by_id[first_item["skill_id"]]
            assert sk["stage"] == 0
            assert sk["stage_label"] == "not_tested"
            assert sk["stage2_method"] is None
    finally:
        _cleanup_tenant(migrator_engine, tid)
        migrator_engine.dispose()


def test_check_item_problem_report_reuses_table_enforces_rls_and_escapes_only_on_export(tmp_path: Path) -> None:
    """Reporting a Stage 2 check item reuses question_problem_reports cleanly with RLS & output-only escaping."""
    settings = get_settings().model_copy(update={"app_env": "development"})
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    app_engine = create_engine(settings.database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)

    t1, t2 = uuid.uuid4(), uuid.uuid4()
    try:
        u1 = _seed_student(migrator_engine, tenant_id=t1, slug=f"crpt1-{t1.hex[:6]}", email="c1@rpt.edu")
        _seed_student(migrator_engine, tenant_id=t2, slug=f"crpt2-{t2.hex[:6]}", email="c2@rpt.edu")
        with migrator_engine.connect() as conn:
            chk_row = conn.execute(
                text("SELECT id, slug FROM skill_check_items ORDER BY slug LIMIT 1")
            ).mappings().one()
            q_row = conn.execute(text("SELECT id FROM questions ORDER BY slug LIMIT 1")).mappings().one()
            chk_id, chk_slug = str(chk_row["id"]), str(chk_row["slug"])
            q_id = str(q_row["id"])

        raw_xss = "Typo on option A <script>alert(2)</script><b>bad</b>"
        app = create_app(settings=settings)
        with TestClient(app, base_url="https://testserver") as client:
            tok = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": f"crpt1-{t1.hex[:6]}", "email": "c1@rpt.edu", "password": "StrongTestPass123!"},
            ).json()["access_token"]
            hdr = {"Authorization": f"Bearer {tok}"}
            assert client.post("/api/v1/student/consent", headers=hdr, json={"purpose": "core_analytics", "granted": True}).status_code == 201

            rep1 = client.post(
                f"/api/v1/student/check-items/{chk_id}/report-problem",
                headers=hdr,
                json={"reason_code": "typo_or_formatting", "short_note": raw_xss},
            )
            rep2 = client.post(
                f"/api/v1/student/check-items/{chk_id}/report-problem",
                headers=hdr,
                json={"reason_code": "typo_or_formatting", "short_note": "Duplicate"},
            )
            assert rep1.status_code == 200 and rep2.status_code == 200
            assert rep1.json()["report_id"] == rep2.json()["report_id"]
            assert rep2.json()["already_reported"] is True
            assert rep1.json()["short_note"] == raw_xss

        # Verify DB CHECK forbids setting BOTH question_id AND check_item_id simultaneously
        with pytest.raises(IntegrityError):
            with migrator_engine.begin() as conn:
                set_tenant_context(conn, t1)
                conn.execute(
                    text(
                        "INSERT INTO question_problem_reports "
                        "(id, tenant_id, student_id, question_id, check_item_id, reason_code, short_note) "
                        "VALUES (:id, :tid, :uid, :qid, :cid, 'other', 'invalid both')"
                    ),
                    {"id": str(uuid.uuid4()), "tid": str(t1), "uid": str(u1), "qid": q_id, "cid": chk_id},
                )

        # Verify RLS isolation + raw unmodified note stored under app role
        with app_engine.begin() as conn:
            set_tenant_context(conn, t2)
            assert conn.execute(text("SELECT count(*) FROM question_problem_reports")).scalar_one() == 0
            set_tenant_context(conn, t1)
            stored = conn.execute(
                text("SELECT short_note FROM question_problem_reports WHERE check_item_id = :cid"),
                {"cid": chk_id},
            ).scalar_one()
            assert stored == raw_xss
            with pytest.raises(ProgrammingError):
                conn.execute(text("UPDATE question_problem_reports SET status = 'resolved'"))

        # Verify export contains check item report anonymized and HTML-escaped ONLY in Markdown export
        reports_by_slug = load_question_problem_reports_by_slug(migrator_engine)
        assert chk_slug in reports_by_slug
        entry = reports_by_slug[chk_slug][0]
        assert set(entry.keys()) == {"check_item_id", "reason_code", "short_note", "created_at"}
        assert entry["short_note"] == raw_xss

        out_md = tmp_path / "PACK_CHECK_REPORTS.md"
        export_content_review_pack(seed_dir=SEED_DIR, output_path=out_md, reported_problems_by_slug=reports_by_slug)
        pack_txt = out_md.read_text(encoding="utf-8")
        assert chk_id in pack_txt
        assert "&lt;script&gt;alert(2)&lt;/script&gt;" in pack_txt
        assert "<script>alert(2)</script>" not in pack_txt
        assert str(u1) not in pack_txt
        assert "c1@rpt.edu" not in pack_txt
    finally:
        _cleanup_tenant(migrator_engine, t1)
        _cleanup_tenant(migrator_engine, t2)
        app_engine.dispose()
        migrator_engine.dispose()


def test_roadmap_groups_pillars_surfaces_next_up_first_includes_resources_and_check_status() -> None:
    """GET /roadmap returns all 48 skills across 4 pillars, prerequisite names, resources, and check_status."""
    settings = get_settings().model_copy(update={"app_env": "development"})
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)

    tid = uuid.uuid4()
    slug = f"rmp-{tid.hex[:6]}"
    try:
        _seed_student(migrator_engine, tenant_id=tid, slug=slug, email="stu@rmp.edu")
        app = create_app(settings=settings)
        with TestClient(app, base_url="https://testserver") as client:
            tok = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "stu@rmp.edu", "password": "StrongTestPass123!"},
            ).json()["access_token"]
            hdr = {"Authorization": f"Bearer {tok}"}
            assert client.post("/api/v1/student/consent", headers=hdr, json={"purpose": "core_analytics", "granted": True}).status_code == 201

            rm = client.get("/api/v1/student/roadmap", headers=hdr).json()
            assert rm["draft_content_banner"] is True
            assert len(rm["skills"]) == 48
            pillars = {s["pillar"] for s in rm["skills"]}
            assert pillars == {"spreadsheets", "sql", "python_basics", "bi_storytelling"}
            assert "overall_readiness_pct" not in json.dumps(rm)

            sample = rm["skills"][0]
            assert "is_next_up" in sample
            assert "topo_rank" in sample
            assert "prerequisite_names" in sample
            assert "check_status" in sample
            assert sample["check_status"]["max_attempts"] == 3
            assert any(len(s["resources"]) >= 1 for s in rm["skills"])
    finally:
        _cleanup_tenant(migrator_engine, tid)
        migrator_engine.dispose()
