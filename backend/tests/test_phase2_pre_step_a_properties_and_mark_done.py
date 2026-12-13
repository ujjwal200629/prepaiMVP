"""Pre-Step A backend tests: randomized cohort suppression property test, 15m/60m budgets, and mark-done action."""

from __future__ import annotations

import os
import random
import secrets
import uuid
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import set_tenant_context
from app.domains.catalog.loader import sync_catalog_to_db
from app.domains.learning.analytics import MIN_COHORT_SIZE, apply_complementary_suppression
from app.domains.learning.planner import generate_or_get_daily_plan, update_student_goal_profile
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
                "VALUES (:id, :tid, :mail, 'Student', :pw, true)"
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


def _assert_partition_privacy(*, overall_sup: dict, raw_groups: list[dict], pub_groups: list[dict]) -> None:
    raw_by_key = {g["key"]: g for g in raw_groups}
    pub_by_key = {g["key"]: g for g in pub_groups}

    # 1. No directly published total count may sit strictly in [1, 4]
    for k, pg in pub_by_key.items():
        if pg["total_students"] is not None:
            assert pg["total_students"] == 0 or pg["total_students"] >= MIN_COHORT_SIZE

    # 2. If overall total is published, subtracting published group totals MUST NOT isolate a remainder in [1, 4]
    if overall_sup["total_students"] is not None:
        raw_total = int(overall_sup["total_students"])
        pub_sum = sum(g["total_students"] for g in pub_groups if g["total_students"] is not None)
        hidden_total_rem = raw_total - pub_sum
        assert hidden_total_rem == 0 or hidden_total_rem >= MIN_COHORT_SIZE

        # And if any non-zero small group (<5) existed, subtraction must not single out that group cleanly
        suppressed_nz = [k for k, pg in pub_by_key.items() if pg["suppressed"] and raw_by_key[k]["total_students"] > 0]
        if any(0 < raw_by_key[k]["total_students"] < MIN_COHORT_SIZE for k in raw_by_key):
            assert len(suppressed_nz) >= 2 or hidden_total_rem >= MIN_COHORT_SIZE

    # 3. For completions & incompletes: no visible group reveals [1, 4] completed/incomplete,
    # and subtracting published completion/incomplete totals from overall never isolates [1, 4]
    for k, pg in pub_by_key.items():
        if not pg["suppressed"] and not pg["completion_suppressed"]:
            tot = int(pg["total_students"])
            comp = int(pg["completed_students"])
            inc = tot - comp
            assert comp == 0 or comp >= MIN_COHORT_SIZE
            assert inc == 0 or inc >= MIN_COHORT_SIZE

    if (
        overall_sup["total_students"] is not None
        and not overall_sup["suppressed"]
        and not overall_sup["completion_suppressed"]
        and overall_sup["completed_students"] is not None
    ):
        ov_tot = int(overall_sup["total_students"])
        ov_comp = int(overall_sup["completed_students"])
        ov_inc = ov_tot - ov_comp
        pub_comp_sum = sum(
            int(g["completed_students"])
            for g in pub_groups
            if g["completed_students"] is not None
        )
        # Note: groups with suppressed==True or completion_suppressed==True both hide completed_students!
        # Wait: groups whose TOTAL is published (completion_suppressed=True, suppressed=False) ALSO have unknown completed,
        # so hidden completed comes from ALL groups where completed_students is None.
        hidden_comp_rem = ov_comp - pub_comp_sum
        assert hidden_comp_rem == 0 or hidden_comp_rem >= MIN_COHORT_SIZE

        # Also check upper/lower bounds from groups where total is known vs unknown:
        # Specifically for incomplete counts where all completions are hidden OR partially known:
        known_inc_sum = sum(
            int(g["total_students"]) - int(g["completed_students"])
            for g in pub_groups
            if g["total_students"] is not None and g["completed_students"] is not None
        )
        if all(g["total_students"] is not None for g in pub_groups):
            hidden_inc_rem = ov_inc - known_inc_sum
            assert hidden_inc_rem == 0 or hidden_inc_rem >= MIN_COHORT_SIZE


DEFAULT_COHORT_PROP_SEED = 20261212


def test_randomized_property_small_cohort_cannot_be_recovered_by_subtraction() -> None:
    """Property test across 150 randomized cohorts: deterministic default seed in CI, or PREPAI_COHORT_PROP_SEED=random."""
    env_seed = os.environ.get("PREPAI_COHORT_PROP_SEED", "").strip().lower()
    if env_seed == "random":
        seed = secrets.randbits(32)
    elif env_seed:
        seed = int(env_seed)
    else:
        seed = DEFAULT_COHORT_PROP_SEED
    rng = random.Random(seed)

    try:
        for trial in range(150):
            n_depts = rng.randint(2, 6)
            n_batches = rng.randint(2, 4)

            # Ensure diverse cohort sizes including tiny (<5), zero, boundary (5), and medium (6..15) groups
            students: list[tuple[str, str, bool]] = []
            dept_names = [f"D{i}" for i in range(n_depts)]
            batch_names = [f"B{j}" for j in range(n_batches)]

            # Intentionally inject small (1..4) group sizes in most trials + mixed overlapping assignments
            for d_idx, d_name in enumerate(dept_names):
                if d_idx == 0 and trial % 5 != 0:
                    size = rng.randint(1, 4)
                else:
                    size = rng.choice([0, 1, 2, 3, 4, 5, 6, 8, 11])
                for _ in range(size):
                    b_name = rng.choice(batch_names)
                    comp = rng.random() < rng.choice([0.15, 0.5, 0.85])
                    students.append((d_name, b_name, comp))

            if not students:
                students.append((dept_names[0], batch_names[0], rng.choice([True, False])))

            # Also test unassigned students appearing ONLY in overall (filtered from dept/batch AFTER suppression!)
            unassigned_students = [
                (None, None, rng.random() < 0.3)
                for _ in range(rng.choice([0, 1, 2, 4, 6]))
            ]
            all_students = students + unassigned_students
            ov_total = len(all_students)
            ov_comp = sum(1 for _, _, c in all_students if c)
            overall_sup = apply_complementary_suppression(
                [{"key": "overall", "total_students": ov_total, "completed_students": ov_comp}]
            )[0]

            dept_raw_full = [
                {
                    "key": d,
                    "total_students": sum(1 for sd, _, _ in all_students if sd == d),
                    "completed_students": sum(1 for sd, _, sc in all_students if sd == d and sc),
                }
                for d in dept_names
            ]
            if unassigned_students:
                dept_raw_full.append(
                    {
                        "key": "__UNASSIGNED__",
                        "total_students": len(unassigned_students),
                        "completed_students": sum(1 for _, _, sc in unassigned_students if sc),
                    }
                )
            batch_raw_full = [
                {
                    "key": b,
                    "total_students": sum(1 for _, sb, _ in all_students if sb == b),
                    "completed_students": sum(1 for _, sb, sc in all_students if sb == b and sc),
                }
                for b in batch_names
            ]
            if unassigned_students:
                batch_raw_full.append(
                    {
                        "key": "__UNASSIGNED__",
                        "total_students": len(unassigned_students),
                        "completed_students": sum(1 for _, _, sc in unassigned_students if sc),
                    }
                )

            dept_pub_filtered = [g for g in apply_complementary_suppression(dept_raw_full) if g["key"] != "__UNASSIGNED__"]
            batch_pub_filtered = [g for g in apply_complementary_suppression(batch_raw_full) if g["key"] != "__UNASSIGNED__"]

            _assert_partition_privacy(overall_sup=overall_sup, raw_groups=dept_raw_full, pub_groups=dept_pub_filtered)
            _assert_partition_privacy(overall_sup=overall_sup, raw_groups=batch_raw_full, pub_groups=batch_pub_filtered)
    except AssertionError as exc:
        print(f"PREPAI_COHORT_PROP_SEED={seed}")
        raise AssertionError(f"Cohort property failed (PREPAI_COHORT_PROP_SEED={seed}): {exc}") from exc


def test_daily_plans_15_and_60_minute_budgets_never_exceed_budget_and_max_4_items() -> None:
    """Plans generated for 15-min and 60-min budgets never exceed budget, stay within 1..4 items, and auto-recompute on budget edit."""
    settings = get_settings().model_copy(update={"app_env": "development"})
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    app_engine = create_engine(settings.database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)

    tid = uuid.uuid4()
    uid = _seed_student(migrator_engine, tenant_id=tid, slug=f"bgt-{tid.hex[:8]}", email="budget@uni.edu")
    try:
        # 15-minute budget
        with app_engine.begin() as conn:
            update_student_goal_profile(conn, tenant_id=tid, user_id=uid, target_track="data_analyst", daily_minutes_budget=15)
            plan_15 = generate_or_get_daily_plan(conn, settings=settings, tenant_id=tid, student_id=uid)

        assert plan_15["budget_mins"] == 15
        assert 1 <= len(plan_15["items"]) <= 4
        assert plan_15["total_planned_mins"] <= 15
        assert sum(i["estimated_mins"] for i in plan_15["items"]) == plan_15["total_planned_mins"] <= 15
        assert all(bool(i["reason_text"].strip()) for i in plan_15["items"])

        # Update to 60-minute budget -> calling generate_or_get_daily_plan (without force_recompute) supersedes cached 15m plan!
        with app_engine.begin() as conn:
            update_student_goal_profile(conn, tenant_id=tid, user_id=uid, target_track="data_analyst", daily_minutes_budget=60)
            plan_60 = generate_or_get_daily_plan(conn, settings=settings, tenant_id=tid, student_id=uid)

        assert plan_60["budget_mins"] == 60
        assert 1 <= len(plan_60["items"]) <= 4
        assert plan_60["total_planned_mins"] <= 60
        assert sum(i["estimated_mins"] for i in plan_60["items"]) == plan_60["total_planned_mins"] <= 60
        assert plan_60["total_planned_mins"] > plan_15["total_planned_mins"]
        assert all(bool(i["reason_text"].strip()) for i in plan_60["items"])
    finally:
        _cleanup_tenant(migrator_engine, tid)
        app_engine.dispose()
        migrator_engine.dispose()


def test_daily_plan_item_mark_done_sets_completed_at_without_forging_stage_2() -> None:
    """Marking a plan item done persists completed_at cleanly without promoting Stage 0 to Stage 2."""
    settings = get_settings().model_copy(update={"app_env": "development"})
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)

    tid = uuid.uuid4()
    slug = f"done-{tid.hex[:8]}"
    other_tid = uuid.uuid4()
    try:
        _seed_student(migrator_engine, tenant_id=tid, slug=slug, email="stu@done.edu")
        _seed_student(migrator_engine, tenant_id=other_tid, slug=f"oth-{other_tid.hex[:8]}", email="other@done.edu")
        app = create_app(settings=settings)
        with TestClient(app, base_url="https://testserver") as client:
            tok = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "stu@done.edu", "password": "StrongTestPass123!"},
            ).json()["access_token"]
            hdr = {"Authorization": f"Bearer {tok}"}
            assert client.post("/api/v1/student/consent", headers=hdr, json={"purpose": "core_analytics", "granted": True}).status_code == 201

            plan = client.get("/api/v1/student/plan/today", headers=hdr).json()
            item0 = plan["items"][0]
            assert item0["completed_at"] is None

            done_res = client.post(f"/api/v1/student/plan/items/{item0['item_id']}/complete", headers=hdr)
            assert done_res.status_code == 200
            done_body = done_res.json()
            assert done_body["item_id"] == item0["item_id"]
            assert done_body["completed_at"] is not None

            # Persisted in subsequent GET /plan/today
            refreshed = client.get("/api/v1/student/plan/today", headers=hdr).json()
            assert refreshed["items"][0]["completed_at"] == done_body["completed_at"]

            # Strictly does NOT promote Stage 0 -> Stage 2 learning_completed!
            rm = client.get("/api/v1/student/roadmap", headers=hdr).json()
            skill_entry = next(s for s in rm["skills"] if s["skill_id"] == item0["skill_id"])
            assert skill_entry["stage"] == 0
            assert skill_entry["stage_label"] == "not_tested"

            # Cross-tenant student gets 404
            oth_tok = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": f"oth-{other_tid.hex[:8]}", "email": "other@done.edu", "password": "StrongTestPass123!"},
            ).json()["access_token"]
            oth_hdr = {"Authorization": f"Bearer {oth_tok}"}
            assert client.post("/api/v1/student/consent", headers=oth_hdr, json={"purpose": "core_analytics", "granted": True}).status_code == 201
            assert client.post(f"/api/v1/student/plan/items/{item0['item_id']}/complete", headers=oth_hdr).status_code == 404
    finally:
        _cleanup_tenant(migrator_engine, tid)
        _cleanup_tenant(migrator_engine, other_tid)
        migrator_engine.dispose()


def test_recompute_and_mark_done_idempotency_no_duplicate_audit_and_rate_limit() -> None:
    """Double clicks on Mark Done and Recompute do not duplicate audit logs or mutate identical plans, and Recompute is rate-limited."""
    settings = get_settings().model_copy(update={"app_env": "development"})
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)

    tid = uuid.uuid4()
    slug = f"idem-{tid.hex[:8]}"
    try:
        uid = _seed_student(migrator_engine, tenant_id=tid, slug=slug, email="stu@idem.edu")
        app = create_app(settings=settings)
        with TestClient(app, base_url="https://testserver") as client:
            tok = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "stu@idem.edu", "password": "StrongTestPass123!"},
            ).json()["access_token"]
            hdr = {"Authorization": f"Bearer {tok}"}
            assert client.post("/api/v1/student/consent", headers=hdr, json={"purpose": "core_analytics", "granted": True}).status_code == 201

            # 1. Initial plan creates 1 daily_plan_generated audit row
            p1 = client.get("/api/v1/student/plan/today", headers=hdr).json()
            item0_id = p1["items"][0]["item_id"]

            # 2. Double-clicking Mark Done -> second call returns already_completed=True, identical timestamp, 1 audit row
            d1 = client.post(f"/api/v1/student/plan/items/{item0_id}/complete", headers=hdr).json()
            d2 = client.post(f"/api/v1/student/plan/items/{item0_id}/complete", headers=hdr).json()
            assert d1["completed_at"] == d2["completed_at"]
            assert d1["already_completed"] is False
            assert d2["already_completed"] is True

            # 3. Double-clicking Recompute Plan (when inputs unchanged) returns same plan_id & no extra audit row
            r1 = client.post("/api/v1/student/plan/recompute", headers=hdr)
            r2 = client.post("/api/v1/student/plan/recompute", headers=hdr)
            assert r1.status_code == 200 and r2.status_code == 200
            assert r1.json()["plan_id"] == p1["plan_id"]
            assert r2.json()["plan_id"] == p1["plan_id"]

            with migrator_engine.connect() as conn:
                set_tenant_context(conn, tid)
                done_audits = conn.execute(
                    text("SELECT count(*) FROM audit_logs WHERE actor_id = :uid AND action = 'daily_plan_item_marked_done'"),
                    {"uid": str(uid)},
                ).scalar_one()
                plan_audits = conn.execute(
                    text("SELECT count(*) FROM audit_logs WHERE actor_id = :uid AND action = 'daily_plan_generated'"),
                    {"uid": str(uid)},
                ).scalar_one()
                assert int(done_audits) == 1
                assert int(plan_audits) == 1

            # 4. Rate limit on recompute (already used 2 of 5 in 60s) -> 3 more allowed, 6th returns 429 + Retry-After
            for _ in range(3):
                assert client.post("/api/v1/student/plan/recompute", headers=hdr).status_code == 200
            limited = client.post("/api/v1/student/plan/recompute", headers=hdr)
            assert limited.status_code == 429
            assert int(limited.headers["Retry-After"]) >= 1
            assert limited.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"
    finally:
        _cleanup_tenant(migrator_engine, tid)
        migrator_engine.dispose()
