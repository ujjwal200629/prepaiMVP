"""Phase 2 Step 4 TDD tests: prerequisite-ordered gap computation, Stage 0 untested state, and <=4-item daily plan."""

from __future__ import annotations

import uuid
from datetime import date
from pathlib import Path

from sqlalchemy import create_engine, text

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import set_tenant_context
from app.domains.catalog.loader import sync_catalog_to_db
from app.domains.learning.planner import (
    MAX_DAILY_PLAN_ITEMS,
    compute_student_roadmap_and_gaps,
    generate_or_get_daily_plan,
    update_student_goal_profile,
)


BACKEND_DIR = Path(__file__).resolve().parents[1]
SEED_DIR = BACKEND_DIR / "content_seeds" / "data_analyst"


def _seed_student(migrator_engine):
    tid, uid = uuid.uuid4(), uuid.uuid4()
    with migrator_engine.begin() as conn:
        conn.execute(
            text("INSERT INTO tenants (id, slug, name) VALUES (:id, :slug, :name)"),
            {"id": str(tid), "slug": f"pl-{tid.hex[:8]}", "name": "Planner Uni"},
        )
        set_tenant_context(conn, tid)
        conn.execute(
            text(
                "INSERT INTO users (id, tenant_id, email, full_name, password_hash, is_email_verified) "
                "VALUES (:id, :tid, 'plan@uni.edu', 'Planner Stu', :pw, true)"
            ),
            {"id": str(uid), "tid": str(tid), "pw": hash_password("StrongStudentPass123!")},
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


def test_roadmap_untested_skills_stay_stage_0_and_gaps_follow_prerequisite_order() -> None:
    """Untested skills report stage=0/not_tested (null confidence), and must-have prerequisites sort ahead of dependents."""
    settings = get_settings().model_copy(update={"app_env": "development"})
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    app_engine = create_engine(settings.database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)
    tid, uid = _seed_student(migrator_engine)

    try:
        with app_engine.begin() as conn:
            roadmap = compute_student_roadmap_and_gaps(
                conn, settings=settings, tenant_id=tid, student_id=uid
            )

        assert roadmap["draft_content_banner"] is True
        skills = roadmap["skills"]
        assert len(skills) == 48
        assert all(s["stage"] == 0 and s["stage_label"] == "not_tested" for s in skills)
        assert all(s["confidence"] is None for s in skills)
        assert all(s["diagnostic_estimate"] is None for s in skills)

        # In ordered gaps, root prerequisites appear cleanly with unmet_must_have_prereqs == 0 ahead of dependents
        gaps = roadmap["gaps"]
        gap_pos = {g["slug"]: idx for idx, g in enumerate(gaps)}
        assert gap_pos["sql_select_where"] < gap_pos["sql_cte_with"]
        assert gap_pos["sql_cte_with"] < gap_pos["sql_window_row_number"]
        assert gap_pos["excel_data_types"] < gap_pos["excel_pivot_tables"]
    finally:
        _cleanup_tenant(migrator_engine, tid)
        app_engine.dispose()
        migrator_engine.dispose()


def test_daily_plan_enforces_max_4_items_budget_reasons_and_recompute() -> None:
    """Daily plan produces <=4 items within budget, carries human-readable reasons, and supersedes cleanly on recompute."""
    settings = get_settings().model_copy(update={"app_env": "development"})
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    app_engine = create_engine(settings.database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)
    tid, uid = _seed_student(migrator_engine)

    try:
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, tid)
            conn.execute(
                text(
                    "INSERT INTO student_profiles (id, tenant_id, user_id, target_track, daily_minutes_budget) "
                    "VALUES (:id, :tid, :uid, 'data_analyst', 60)"
                ),
                {"id": str(uuid.uuid4()), "tid": str(tid), "uid": str(uid)},
            )

        with app_engine.begin() as conn:
            p1 = generate_or_get_daily_plan(
                conn,
                settings=settings,
                tenant_id=tid,
                student_id=uid,
                plan_date=date(2026, 12, 12),
            )
            assert 1 <= len(p1["items"]) <= MAX_DAILY_PLAN_ITEMS
            assert p1["total_planned_mins"] <= 60
            for item in p1["items"]:
                assert item["reason_text"].strip()
                assert len(item["reason_text"]) >= 15

            # Repeat call on same date returns identical plan idempotently
            p1_again = generate_or_get_daily_plan(
                conn,
                settings=settings,
                tenant_id=tid,
                student_id=uid,
                plan_date=date(2026, 12, 12),
            )
            assert p1_again["plan_id"] == p1["plan_id"]

            # Updating budget changes inputs -> recompute creates new active plan and marks old superseded
            update_student_goal_profile(
                conn,
                tenant_id=tid,
                user_id=uid,
                target_track="data_analyst",
                daily_minutes_budget=25,
            )
            p2 = generate_or_get_daily_plan(
                conn,
                settings=settings,
                tenant_id=tid,
                student_id=uid,
                plan_date=date(2026, 12, 12),
                force_recompute=True,
            )
            assert p2["plan_id"] != p1["plan_id"]
            assert 1 <= len(p2["items"]) <= MAX_DAILY_PLAN_ITEMS

            # Recompute again with unchanged inputs is strictly idempotent (same plan_id)
            p3 = generate_or_get_daily_plan(
                conn,
                settings=settings,
                tenant_id=tid,
                student_id=uid,
                plan_date=date(2026, 12, 12),
                force_recompute=True,
            )
            assert p3["plan_id"] == p2["plan_id"]
    finally:
        _cleanup_tenant(migrator_engine, tid)
        app_engine.dispose()
        migrator_engine.dispose()
