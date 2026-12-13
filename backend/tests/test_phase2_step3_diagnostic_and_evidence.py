"""Phase 2 Step 3 TDD tests: baseline diagnostic grader, >=3/pillar rules, non-downgrade retakes, 14d cooldown, and DRAFT gating."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import set_tenant_context
from app.domains.catalog.approval import approve_catalog_items
from app.domains.catalog.loader import sync_catalog_to_db
from app.domains.learning.diagnostic import (
    AttemptAlreadySubmittedError,
    ContentUnavailableError,
    LearningCheckCooldownError,
    RetakeCooldownError,
    complete_learning_check,
    get_diagnostic_attempt_view,
    get_diagnostic_history,
    get_skill_check_item,
    save_diagnostic_draft,
    start_or_resume_diagnostic,
    submit_diagnostic_attempt,
)


BACKEND_DIR = Path(__file__).resolve().parents[1]
SEED_DIR = BACKEND_DIR / "content_seeds" / "data_analyst"


def _seed_tenant_and_student(migrator_engine, *, email: str = "stu@p2.edu"):
    tid, uid = uuid.uuid4(), uuid.uuid4()
    with migrator_engine.begin() as conn:
        conn.execute(
            text("INSERT INTO tenants (id, slug, name) VALUES (:id, :slug, :name)"),
            {"id": str(tid), "slug": f"d-{tid.hex[:8]}", "name": "Diag Uni"},
        )
        set_tenant_context(conn, tid)
        conn.execute(
            text(
                "INSERT INTO users (id, tenant_id, email, full_name, password_hash, is_email_verified) "
                "VALUES (:id, :tid, :mail, 'Student', :pw, true)"
            ),
            {"id": str(uid), "tid": str(tid), "mail": email, "pw": hash_password("StrongStudentPass123!")},
        )
        conn.execute(
            text("INSERT INTO memberships (id, tenant_id, user_id, role) VALUES (:id, :tid, :uid, 'student')"),
            {"id": str(uuid.uuid4()), "tid": str(tid), "uid": str(uid)},
        )
    return tid, uid


def _cleanup_tenant(migrator_engine, tid: uuid.UUID) -> None:
    with migrator_engine.begin() as conn:
        set_tenant_context(conn, tid)
        for tbl in (
            "audit_logs",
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


def test_diagnostic_start_randomizes_options_hides_answers_and_saves_resumes_attempt() -> None:
    """Start hides correct_option_key/explanation, randomizes option order, and supports draft save/resume."""
    settings = get_settings().model_copy(update={"app_env": "development"})
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    app_engine = create_engine(settings.database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)
    tid, uid = _seed_tenant_and_student(migrator_engine)

    try:
        with app_engine.begin() as conn:
            started = start_or_resume_diagnostic(conn, settings=settings, tenant_id=tid, student_id=uid)

        assert started["draft_content_banner"] is True
        assert started["status"] == "in_progress"
        qs = started["questions"]
        assert len(qs) == 24
        for q in qs:
            assert "correct_option_key" not in q
            assert "explanation" not in q
            assert len(q["options"]) == 4

        # Check randomization occurred across the 24 items relative to canonical [a,b,c,d]
        option_orders = [[opt["key"] for opt in q["options"]] for q in qs]
        assert any(order != ["a", "b", "c", "d"] for order in option_orders)

        # Save partial draft and resume -> same attempt_id, same randomized option orders, answers still hidden
        q0_id = qs[0]["question_id"]
        with app_engine.begin() as conn:
            saved = save_diagnostic_draft(
                conn,
                tenant_id=tid,
                student_id=uid,
                attempt_id=uuid.UUID(started["attempt_id"]),
                answers={q0_id: qs[0]["options"][0]["key"]},
            )
        assert saved["draft_answers"][q0_id] == qs[0]["options"][0]["key"]

        with app_engine.begin() as conn:
            resumed = start_or_resume_diagnostic(conn, settings=settings, tenant_id=tid, student_id=uid)
            view = get_diagnostic_attempt_view(
                conn, tenant_id=tid, student_id=uid, attempt_id=uuid.UUID(started["attempt_id"])
            )
        assert resumed["attempt_id"] == started["attempt_id"]
        assert resumed["draft_answers"][q0_id] == qs[0]["options"][0]["key"]
        assert [[o["key"] for o in q["options"]] for q in resumed["questions"]] == option_orders
        assert all("correct_option_key" not in q and "explanation" not in q for q in view["questions"])
    finally:
        _cleanup_tenant(migrator_engine, tid)
        app_engine.dispose()
        migrator_engine.dispose()


def test_baseline_diagnostic_pillar_and_min3_rules_never_set_learning_completed_or_stage_3_4() -> None:
    """Skills with <3 items remain 'not_tested' (null/0); >=3 items write diagnostic_signal only (never Stage 2-4)."""
    settings = get_settings().model_copy(update={"app_env": "development"})
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    app_engine = create_engine(settings.database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)
    tid, uid = _seed_tenant_and_student(migrator_engine)

    extra_q_ids: list[uuid.UUID] = []
    try:
        # 1. Start & submit all 24 standard items with 100% accuracy
        with app_engine.begin() as conn:
            started = start_or_resume_diagnostic(conn, settings=settings, tenant_id=tid, student_id=uid)

        with migrator_engine.connect() as conn:
            key_rows = conn.execute(text("SELECT id, correct_option_key FROM questions")).mappings().all()
            answer_key = {str(r["id"]): r["correct_option_key"] for r in key_rows}

        submitted_answers = {q["question_id"]: answer_key[q["question_id"]] for q in started["questions"]}
        with app_engine.begin() as conn:
            result = submit_diagnostic_attempt(
                conn,
                settings=settings,
                tenant_id=tid,
                student_id=uid,
                attempt_id=uuid.UUID(started["attempt_id"]),
                answers=submitted_answers,
            )

        assert result["overall_score_pct"] == 100.0
        assert len(result["pillar_results"]) == 4
        assert all(p["provisional_band"] == "strong_baseline" for p in result["pillar_results"])

        # Since every individual skill in the 24-item seed has < 3 questions, ZERO skill_evidence rows should exist!
        with app_engine.connect() as conn:
            set_tenant_context(conn, tid)
            sse_rows = conn.execute(text("SELECT * FROM student_skill_evidence WHERE student_id = :uid"), {"uid": str(uid)}).all()
            assert sse_rows == []

        # Saving/re-submitting submitted attempt fails
        with pytest.raises(AttemptAlreadySubmittedError):
            with app_engine.begin() as conn:
                save_diagnostic_draft(
                    conn,
                    tenant_id=tid,
                    student_id=uid,
                    attempt_id=uuid.UUID(started["attempt_id"]),
                    answers=submitted_answers,
                )

        # 2. Now add 2 extra approved/draft questions tagged to sql_select_where (giving it >= 3 items!) and allow retake
        with migrator_engine.begin() as conn:
            target_sid = conn.execute(text("SELECT id FROM skills WHERE slug = 'sql_select_where'")).scalar_one()
            set_tenant_context(conn, tid)
            conn.execute(
                text("UPDATE diagnostic_attempts SET submitted_at = :past WHERE id = :aid"),
                {"past": datetime.now(timezone.utc) - timedelta(days=15), "aid": started["attempt_id"]},
            )
            for idx in range(2):
                qid = uuid.uuid4()
                extra_q_ids.append(qid)
                conn.execute(
                    text(
                        "INSERT INTO questions (id, track, slug, q_type, pillar, prompt, options_json, correct_option_key, difficulty, explanation, status, source_author_note) "
                        "VALUES (:id, 'data_analyst', :slug, 'mcq', 'sql', 'Extra SQL WHERE check?', "
                        "CAST('[{\"key\":\"a\",\"text\":\"True\"},{\"key\":\"b\",\"text\":\"False\"}]' AS jsonb), 'a', 1, 'Exp', 'DRAFT', 'test')"
                    ),
                    {"id": str(qid), "slug": f"extra-where-{qid.hex[:8]}"},
                )
                conn.execute(
                    text("INSERT INTO question_skills (question_id, skill_id, weight) VALUES (:qid, :sid, 1.0)"),
                    {"qid": str(qid), "sid": str(target_sid)},
                )

        with app_engine.begin() as conn:
            s2 = start_or_resume_diagnostic(conn, settings=settings, tenant_id=tid, student_id=uid)
        with migrator_engine.connect() as conn:
            key_rows2 = conn.execute(text("SELECT id, correct_option_key FROM questions")).mappings().all()
            answer_key2 = {str(r["id"]): r["correct_option_key"] for r in key_rows2}

        with app_engine.begin() as conn:
            _ = submit_diagnostic_attempt(
                conn,
                settings=settings,
                tenant_id=tid,
                student_id=uid,
                attempt_id=uuid.UUID(s2["attempt_id"]),
                answers={q["question_id"]: answer_key2[q["question_id"]] for q in s2["questions"]},
            )

        with app_engine.connect() as conn:
            set_tenant_context(conn, tid)
            sse = conn.execute(
                text("SELECT stage, confidence, diagnostic_signal, diagnostic_score_pct, diagnostic_scope FROM student_skill_evidence WHERE student_id = :uid"),
                {"uid": str(uid)},
            ).mappings().all()
            assert len(sse) == 1
            assert sse[0]["stage"] is None  # NEVER maps diagnostic to learning_completed or Stage 3-4!
            assert sse[0]["confidence"] is None
            assert sse[0]["diagnostic_signal"] == "strong"
            assert float(sse[0]["diagnostic_score_pct"]) == 100.0
            assert sse[0]["diagnostic_scope"] == "skill_min3"
    finally:
        _cleanup_tenant(migrator_engine, tid)
        if extra_q_ids:
            with migrator_engine.begin() as conn:
                conn.execute(
                    text("DELETE FROM questions WHERE id = ANY(CAST(:ids AS uuid[]))"),
                    {"ids": [str(x) for x in extra_q_ids]},
                )
        app_engine.dispose()
        migrator_engine.dispose()


def test_retake_14_day_cooldown_history_never_downgrades_and_stage2_requires_separate_check_bank() -> None:
    """Enforces 14-day retake limit, keeps history, never downgrades Stages 2-3, rejects diag Qs, enforces cooldown & records method."""
    settings = get_settings().model_copy(update={"app_env": "development"})
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    app_engine = create_engine(settings.database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)
    tid, uid = _seed_tenant_and_student(migrator_engine)

    try:
        # 1. Fetch separate Stage 2 check item & prove diagnostic questions CANNOT be used as check items
        with migrator_engine.connect() as conn:
            diag_row = conn.execute(
                text(
                    "SELECT q.id AS diag_qid, qs.skill_id AS sid, q.correct_option_key AS ans "
                    "FROM questions q JOIN question_skills qs ON qs.question_id = q.id "
                    "WHERE q.slug = 'q_sql_where_and_or'"
                )
            ).mappings().one()
            chk_rows = conn.execute(
                text("SELECT id AS chk_id, correct_option_key AS ans FROM skill_check_items WHERE skill_id = :sid ORDER BY slug"),
                {"sid": str(diag_row["sid"])},
            ).mappings().all()
            assert len(chk_rows) == 2
            chk_row = chk_rows[0]

        with pytest.raises(ValueError):
            with app_engine.begin() as conn:
                complete_learning_check(
                    conn,
                    settings=settings,
                    tenant_id=tid,
                    student_id=uid,
                    skill_id=diag_row["sid"],
                    check_item_id=diag_row["diag_qid"],
                    selected_option_key=diag_row["ans"],
                )

        with app_engine.begin() as conn:
            fetched = get_skill_check_item(
                conn,
                settings=settings,
                tenant_id=tid,
                student_id=uid,
                skill_id=diag_row["sid"],
            )
        assert "correct_option_key" not in fetched
        assert "explanation" not in fetched
        assert fetched["attempts_remaining"] == settings.learning_check_max_attempts
        assert fetched["items_required"] == 2
        assert fetched["items_passed_in_round"] == 0

        # Fail max_attempts (3) times -> next attempt blocked by cooldown (24h default)!
        wrong_key = "b" if chk_row["ans"] != "b" else "c"
        for _ in range(settings.learning_check_max_attempts):
            with app_engine.begin() as conn:
                fail_chk = complete_learning_check(
                    conn,
                    settings=settings,
                    tenant_id=tid,
                    student_id=uid,
                    skill_id=diag_row["sid"],
                    check_item_id=chk_row["chk_id"],
                    selected_option_key=wrong_key,
                )
            assert fail_chk["passed"] is False
            assert fail_chk["stage"] is None

        with pytest.raises(LearningCheckCooldownError):
            with app_engine.begin() as conn:
                complete_learning_check(
                    conn,
                    settings=settings,
                    tenant_id=tid,
                    student_id=uid,
                    skill_id=diag_row["sid"],
                    check_item_id=chk_row["chk_id"],
                    selected_option_key=chk_row["ans"],
                )

        # Backdate recent check failure timestamps past cooldown -> passing 1 of 2 does NOT promote; passing 2 of 2 promotes with low confidence 0.35!
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, tid)
            conn.execute(
                text("UPDATE skill_check_attempts SET attempted_at = :past WHERE student_id = :uid"),
                {
                    "past": datetime.now(timezone.utc) - timedelta(minutes=settings.learning_check_retry_cooldown_minutes + 5),
                    "uid": str(uid),
                },
            )

        with app_engine.begin() as conn:
            first_pass = complete_learning_check(
                conn,
                settings=settings,
                tenant_id=tid,
                student_id=uid,
                skill_id=diag_row["sid"],
                check_item_id=chk_rows[0]["chk_id"],
                selected_option_key=chk_rows[0]["ans"],
            )
        assert first_pass["passed"] is True
        assert first_pass["skill_promoted"] is False
        assert first_pass["items_passed_in_round"] == 1
        assert first_pass["items_required"] == 2
        assert first_pass["stage"] is None

        with app_engine.begin() as conn:
            ok_chk = complete_learning_check(
                conn,
                settings=settings,
                tenant_id=tid,
                student_id=uid,
                skill_id=diag_row["sid"],
                check_item_id=chk_rows[1]["chk_id"],
                selected_option_key=chk_rows[1]["ans"],
            )
        assert ok_chk["passed"] is True
        assert ok_chk["skill_promoted"] is True
        assert ok_chk["stage"] == "learning_completed"
        assert ok_chk["stage2_method"] == "check_passed"
        assert float(ok_chk["confidence"]) == 0.35

        # Verify stage2_method and low confidence stored on student_skill_evidence and evidence_records
        with app_engine.connect() as conn:
            set_tenant_context(conn, tid)
            sse_row = conn.execute(
                text("SELECT stage, stage2_method, confidence FROM student_skill_evidence WHERE student_id = :uid AND skill_id = :sid"),
                {"uid": str(uid), "sid": str(diag_row["sid"])},
            ).mappings().one()
            er_row = conn.execute(
                text("SELECT stage, stage2_method, source_type FROM evidence_records WHERE student_id = :uid AND skill_id = :sid ORDER BY captured_at DESC LIMIT 1"),
                {"uid": str(uid), "sid": str(diag_row["sid"])},
            ).mappings().one()
        assert sse_row["stage"] == "learning_completed" and sse_row["stage2_method"] == "check_passed"
        assert float(sse_row["confidence"]) == 0.35
        assert er_row["stage"] == "learning_completed" and er_row["stage2_method"] == "check_passed"

        # 2. Seed an assessment_verified Stage 3 skill under migrator (reached via 'other' prior/external stage or Stage 3 directly)
        with migrator_engine.begin() as conn:
            verified_sid = conn.execute(text("SELECT id FROM skills WHERE slug = 'sql_null_handling'")).scalar_one()
            set_tenant_context(conn, tid)
            conn.execute(
                text(
                    "INSERT INTO student_skill_evidence (id, tenant_id, student_id, skill_id, stage, stage2_method, confidence, source_type) "
                    "VALUES (:id, :tid, :uid, :sid, 'assessment_verified', 'other', 0.880, 'verified_assessment')"
                ),
                {"id": str(uuid.uuid4()), "tid": str(tid), "uid": str(uid), "sid": str(verified_sid)},
            )

        # 3. Take diagnostic #1 -> immediately blocked from retake for 14 days
        with app_engine.begin() as conn:
            a1 = start_or_resume_diagnostic(conn, settings=settings, tenant_id=tid, student_id=uid)
            _ = submit_diagnostic_attempt(
                conn,
                settings=settings,
                tenant_id=tid,
                student_id=uid,
                attempt_id=uuid.UUID(a1["attempt_id"]),
                answers={q["question_id"]: "z" for q in a1["questions"]},  # intentionally wrong -> 0%
            )

        with pytest.raises(RetakeCooldownError):
            with app_engine.begin() as conn:
                start_or_resume_diagnostic(conn, settings=settings, tenant_id=tid, student_id=uid)

        # Backdate attempt 1 past 14 days -> retake #2 succeeds, history keeps both, Stages 2 & 3 untouched!
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, tid)
            conn.execute(
                text("UPDATE diagnostic_attempts SET submitted_at = :past WHERE id = :aid"),
                {"past": datetime.now(timezone.utc) - timedelta(days=15), "aid": a1["attempt_id"]},
            )

        with app_engine.begin() as conn:
            a2 = start_or_resume_diagnostic(conn, settings=settings, tenant_id=tid, student_id=uid)
            _ = submit_diagnostic_attempt(
                conn,
                settings=settings,
                tenant_id=tid,
                student_id=uid,
                attempt_id=uuid.UUID(a2["attempt_id"]),
                answers={q["question_id"]: "z" for q in a2["questions"]},
            )
            hist = get_diagnostic_history(conn, tenant_id=tid, student_id=uid)

        assert len(hist) == 2
        with app_engine.connect() as conn:
            set_tenant_context(conn, tid)
            s_rows = conn.execute(
                text("SELECT skill_id, stage, confidence FROM student_skill_evidence WHERE student_id = :uid"),
                {"uid": str(uid)},
            ).mappings().all()
            by_sid = {r["skill_id"]: r for r in s_rows}
        assert by_sid[diag_row["sid"]]["stage"] == "learning_completed"
        assert by_sid[verified_sid]["stage"] == "assessment_verified"
        assert float(by_sid[verified_sid]["confidence"]) == 0.88
    finally:
        _cleanup_tenant(migrator_engine, tid)
        app_engine.dispose()
        migrator_engine.dispose()


def test_draft_content_gating_production_vs_dev_and_demo_mode() -> None:
    """Production serves APPROVED items only; DRAFT items appear only in development or demo_mode=True with banner."""
    base_settings = get_settings()
    migrator_engine = create_engine(base_settings.migration_database_url, future=True)
    app_engine = create_engine(base_settings.database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)
    tid, uid = _seed_tenant_and_student(migrator_engine)

    try:
        # 1. Production blocks when only DRAFT questions exist
        prod_settings = base_settings.model_copy(update={"app_env": "production", "demo_mode": False})
        with pytest.raises(ContentUnavailableError):
            with app_engine.begin() as conn:
                start_or_resume_diagnostic(conn, settings=prod_settings, tenant_id=tid, student_id=uid)

        # 2. demo_mode=True serves DRAFT questions with draft_content_banner=True
        demo_settings = base_settings.model_copy(update={"app_env": "test", "demo_mode": True})
        with app_engine.begin() as conn:
            demo_attempt = start_or_resume_diagnostic(conn, settings=demo_settings, tenant_id=tid, student_id=uid)
        assert demo_attempt["draft_content_banner"] is True
        assert len(demo_attempt["questions"]) == 24

        # Clear demo attempt & approve 1 question via migrator approval helper -> production serves strictly that 1 APPROVED question with banner=False
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, tid)
            conn.execute(text("DELETE FROM diagnostic_attempts WHERE tenant_id = :tid"), {"tid": str(tid)})
        approve_catalog_items(
            migrator_engine,
            item_type="question",
            slugs=["q_sql_where_and_or"],
            reviewer="Test Reviewer",
            review_date=datetime.now(timezone.utc).date(),
        )

        with app_engine.begin() as conn:
            prod_attempt = start_or_resume_diagnostic(conn, settings=prod_settings, tenant_id=tid, student_id=uid)
        assert prod_attempt["draft_content_banner"] is False
        assert len(prod_attempt["questions"]) == 1
        assert prod_attempt["questions"][0]["slug"] == "q_sql_where_and_or"
    finally:
        # Restore question status back to DRAFT
        with migrator_engine.begin() as conn:
            conn.execute(
                text(
                    "UPDATE questions SET status = 'DRAFT', approved_by = NULL, approved_at = NULL, approved_content_sha256 = NULL "
                    "WHERE slug = 'q_sql_where_and_or'"
                )
            )
        _cleanup_tenant(migrator_engine, tid)
        app_engine.dispose()
        migrator_engine.dispose()
