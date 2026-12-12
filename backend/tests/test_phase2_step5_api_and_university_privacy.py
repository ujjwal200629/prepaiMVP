"""Phase 2 Step 5 TDD tests: Phase 2 student APIs, controlled university taxonomy, no per-student views, and privacy suppression."""

from __future__ import annotations

import uuid
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import set_tenant_context
from app.domains.catalog.loader import sync_catalog_to_db
from app.domains.learning.analytics import apply_complementary_suppression
from app.main import create_app


BACKEND_DIR = Path(__file__).resolve().parents[1]
SEED_DIR = BACKEND_DIR / "content_seeds" / "data_analyst"


def _seed_user(migrator_engine, *, tenant_id: uuid.UUID, slug: str, email: str, role: str) -> uuid.UUID:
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
                "VALUES (:id, :tid, :mail, 'User', :pw, true)"
            ),
            {"id": str(uid), "tid": str(tenant_id), "mail": email, "pw": hash_password("StrongTestPass123!")},
        )
        conn.execute(
            text("INSERT INTO memberships (id, tenant_id, user_id, role) VALUES (:id, :tid, :uid, :role)"),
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


def test_student_api_flow_consent_gate_save_resume_submit_roadmap_and_daily_plan() -> None:
    """Student endpoints enforce consent gate, hide answers before submit, recompute <=4-item plan, and reject free-text cohort."""
    settings = get_settings().model_copy(update={"app_env": "development"})
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)

    tid = uuid.uuid4()
    slug = f"api-{tid.hex[:8]}"
    try:
        _seed_user(migrator_engine, tenant_id=tid, slug=slug, email="stu@api.edu", role="student")
        app = create_app(settings=settings)

        with TestClient(app, base_url="https://testserver") as client:
            tok = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "stu@api.edu", "password": "StrongTestPass123!"},
            ).json()["access_token"]
            hdr = {"Authorization": f"Bearer {tok}"}

            # Consent gate active on Phase 2 endpoints
            assert client.get("/api/v1/student/roadmap", headers=hdr).status_code == 403
            assert client.post("/api/v1/student/diagnostic/start", headers=hdr).status_code == 403
            assert client.get("/api/v1/student/plan/today", headers=hdr).status_code == 403

            # Grant required core_analytics consent
            assert client.post("/api/v1/student/consent", headers=hdr, json={"purpose": "core_analytics", "granted": True}).status_code == 201

            # Update student profile goal/budget (no free-text cohort allowed)
            prof = client.put("/api/v1/student/profile", headers=hdr, json={"target_track": "data_analyst", "daily_minutes_budget": 30})
            assert prof.status_code == 200
            assert prof.json()["daily_minutes_budget"] == 30

            # Start diagnostic -> questions omit answer key & explanation
            start = client.post("/api/v1/student/diagnostic/start", headers=hdr)
            assert start.status_code == 200
            s_data = start.json()
            assert s_data["draft_content_banner"] is True
            aid = s_data["attempt_id"]
            assert all("correct_option_key" not in q and "explanation" not in q for q in s_data["questions"])

            # Save partial draft
            q0 = s_data["questions"][0]
            sv = client.patch(
                f"/api/v1/student/diagnostic/{aid}/save",
                headers=hdr,
                json={"answers": {q0["question_id"]: q0["options"][0]["key"]}},
            )
            assert sv.status_code == 200

            # Submit diagnostic -> returns pillar provisional scores & post-submit feedback
            answers = {q["question_id"]: q["options"][0]["key"] for q in s_data["questions"]}
            sub = client.post(f"/api/v1/student/diagnostic/{aid}/submit", headers=hdr, json={"answers": answers})
            assert sub.status_code == 200
            assert sub.json()["is_provisional"] is True
            assert len(sub.json()["pillar_results"]) == 4

            # Roadmap & Daily Plan
            rm = client.get("/api/v1/student/roadmap", headers=hdr)
            assert rm.status_code == 200
            assert rm.json()["draft_content_banner"] is True
            assert len(rm.json()["skills"]) == 48

            plan = client.get("/api/v1/student/plan/today", headers=hdr)
            assert plan.status_code == 200
            assert 1 <= len(plan.json()["items"]) <= 4
            assert plan.json()["total_planned_mins"] <= 30
            assert all(i["reason_text"] for i in plan.json()["items"])
    finally:
        _cleanup_tenant(migrator_engine, tid)
        migrator_engine.dispose()


def test_complementary_suppression_prevents_single_cell_and_sum_differencing() -> None:
    """apply_complementary_suppression handles <5 primary, single complement, small suppressed sums, and near-full completion."""
    # Case 1: Only 1 group has <5 (Dept A=2, Dept B=7, Dept C=10) -> must also suppress smallest >=5 (Dept B)
    groups = [
        {"key": "a", "total_students": 2, "completed_students": 1},
        {"key": "b", "total_students": 7, "completed_students": 4},
        {"key": "c", "total_students": 10, "completed_students": 5},
    ]
    sup = apply_complementary_suppression(groups)
    by_k = {g["key"]: g for g in sup}
    assert by_k["a"]["suppressed"] is True
    assert by_k["b"]["suppressed"] is True  # secondary complement
    assert by_k["c"]["suppressed"] is False

    # Case 2: 2 small groups summing <5 (Dept A=1, Dept B=2, sum=3 < 5, Dept C=10) -> must also suppress Dept C!
    groups_small_sum = [
        {"key": "a", "total_students": 1, "completed_students": 1},
        {"key": "b", "total_students": 2, "completed_students": 1},
        {"key": "c", "total_students": 10, "completed_students": 5},
    ]
    sup2 = {g["key"]: g for g in apply_complementary_suppression(groups_small_sum)}
    assert sup2["a"]["suppressed"] is True
    assert sup2["b"]["suppressed"] is True
    assert sup2["c"]["suppressed"] is True

    # Case 3: Near-100% completion differencing (n=6, completed=5 -> 1 incomplete!) -> completion metric suppressed even though group n=6 >= 5
    groups_comp = [
        {"key": "a", "total_students": 6, "completed_students": 5},
        {"key": "b", "total_students": 10, "completed_students": 5},
    ]
    sup3 = {g["key"]: g for g in apply_complementary_suppression(groups_comp)}
    assert sup3["a"]["suppressed"] is False
    assert sup3["a"]["completion_suppressed"] is True
    assert sup3["a"]["completed_students"] is None
    assert sup3["a"]["completion_rate_pct"] is None
    # And b stays clean or suppressed cleanly when a is completion-suppressed: note b has completed=5, incomplete=5
    assert sup3["b"]["completion_suppressed"] is True or sup3["b"]["completed_students"] == 5


def test_university_controlled_taxonomy_aggregate_suppression_and_no_per_student_views() -> None:
    """University analytics enforce controlled batch/dept assignment, <5 + complementary suppression, and expose zero per-student routes."""
    settings = get_settings().model_copy(update={"app_env": "development"})
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)

    tid = uuid.uuid4()
    slug = f"uni-{tid.hex[:8]}"
    try:
        _seed_user(migrator_engine, tenant_id=tid, slug=slug, email="tpo@uni.edu", role="university_admin")
        cse_students = [
            _seed_user(migrator_engine, tenant_id=tid, slug=slug, email=f"cse{i}@uni.edu", role="student")
            for i in range(4)  # starts at n = 4 (< 5!)
        ]
        it_students = [
            _seed_user(migrator_engine, tenant_id=tid, slug=slug, email=f"it{i}@uni.edu", role="student")
            for i in range(6)  # n = 6 (>= 5)
        ]

        app = create_app(settings=settings)
        with TestClient(app, base_url="https://testserver") as client:
            tpo_tok = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "tpo@uni.edu", "password": "StrongTestPass123!"},
            ).json()["access_token"]
            hdr = {"Authorization": f"Bearer {tpo_tok}"}

            # Per-student listing route intentionally absent (404) in this slice
            assert client.get("/api/v1/university/students", headers=hdr).status_code == 404

            # Controlled dept & batch creation by admin
            d_cse = client.post("/api/v1/university/departments", headers=hdr, json={"code": "CSE", "name": "Computer Science"}).json()
            d_it = client.post("/api/v1/university/departments", headers=hdr, json={"code": "IT", "name": "Information Tech"}).json()
            b_2027 = client.post("/api/v1/university/batches", headers=hdr, json={"code": "2027", "label": "Class of 2027"}).json()

            # Student cannot invoke admin assignment or dept creation
            stu_tok = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "cse0@uni.edu", "password": "StrongTestPass123!"},
            ).json()["access_token"]
            assert (
                client.post(
                    "/api/v1/university/departments",
                    headers={"Authorization": f"Bearer {stu_tok}"},
                    json={"code": "HACK", "name": "Hack"},
                ).status_code
                == 403
            )

            # Assign 4 students to CSE, 6 to IT, all 10 to Batch 2027
            for uid in cse_students:
                assert client.patch(
                    "/api/v1/university/assignments",
                    headers=hdr,
                    json={"student_user_id": str(uid), "department_id": d_cse["id"], "batch_id": b_2027["id"]},
                ).status_code == 200
            for uid in it_students:
                assert client.patch(
                    "/api/v1/university/assignments",
                    headers=hdr,
                    json={"student_user_id": str(uid), "department_id": d_it["id"], "batch_id": b_2027["id"]},
                ).status_code == 200

            # With CSE=4 (<5) and IT=6 (>=5), complementary suppression MUST hide BOTH CSE and IT!
            an1 = client.get("/api/v1/university/analytics", headers=hdr)
            assert an1.status_code == 200
            body1 = an1.json()
            assert body1["overall"]["total_students"] == 10
            dept_map1 = {d["code"]: d for d in body1["by_department"]}
            assert dept_map1["CSE"]["suppressed"] is True
            assert dept_map1["IT"]["suppressed"] is True  # Complementary protection prevents 10 - 6 = 4!
            assert "students" not in body1

            # Add 1 more student to CSE -> now CSE=5, IT=6 -> BOTH >= 5, so BOTH unmasked cleanly!
            extra_cse = _seed_user(migrator_engine, tenant_id=tid, slug=slug, email="cse4@uni.edu", role="student")
            assert client.patch(
                "/api/v1/university/assignments",
                headers=hdr,
                json={"student_user_id": str(extra_cse), "department_id": d_cse["id"], "batch_id": b_2027["id"]},
            ).status_code == 200

            an2 = client.get("/api/v1/university/analytics", headers=hdr).json()
            dept_map2 = {d["code"]: d for d in an2["by_department"]}
            assert dept_map2["CSE"]["suppressed"] is False and dept_map2["CSE"]["total_students"] == 5
            assert dept_map2["IT"]["suppressed"] is False and dept_map2["IT"]["total_students"] == 6
    finally:
        _cleanup_tenant(migrator_engine, tid)
        migrator_engine.dispose()


def test_student_roadmap_and_plan_content_gating_and_role_boundaries() -> None:
    """Verify DRAFT gating on roadmap/plan in production vs dev/demo, plus university_admin/university_staff RBAC limits."""
    base_settings = get_settings()
    migrator_engine = create_engine(base_settings.migration_database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)

    tid = uuid.uuid4()
    slug = f"rbac-{tid.hex[:8]}"
    try:
        stu_id = _seed_user(migrator_engine, tenant_id=tid, slug=slug, email="stu@rbac.edu", role="student")
        _seed_user(migrator_engine, tenant_id=tid, slug=slug, email="adm@rbac.edu", role="university_admin")
        _seed_user(migrator_engine, tenant_id=tid, slug=slug, email="staff@rbac.edu", role="university_staff")

        dev_app = create_app(settings=base_settings.model_copy(update={"app_env": "development", "demo_mode": False}))
        with TestClient(dev_app, base_url="https://testserver") as dev_client:
            stu_tok = dev_client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "stu@rbac.edu", "password": "StrongTestPass123!"},
            ).json()["access_token"]
            stu_hdr = {"Authorization": f"Bearer {stu_tok}"}
            assert dev_client.post("/api/v1/student/consent", headers=stu_hdr, json={"purpose": "core_analytics", "granted": True}).status_code == 201

            dev_rm = dev_client.get("/api/v1/student/roadmap", headers=stu_hdr)
            dev_plan = dev_client.get("/api/v1/student/plan/today", headers=stu_hdr)
            assert dev_rm.status_code == 200 and dev_rm.json()["draft_content_banner"] is True
            assert len(dev_rm.json()["skills"]) == 48
            assert dev_plan.status_code == 200 and dev_plan.json()["draft_content_banner"] is True
            assert 1 <= len(dev_plan.json()["items"]) <= 4

            # University admin & staff are strictly forbidden on ALL per-student endpoints
            for mail in ("adm@rbac.edu", "staff@rbac.edu"):
                utok = dev_client.post(
                    "/api/v1/auth/login",
                    json={"tenant_slug": slug, "email": mail, "password": "StrongTestPass123!"},
                ).json()["access_token"]
                uhdr = {"Authorization": f"Bearer {utok}"}
                assert dev_client.get("/api/v1/student/profile", headers=uhdr).status_code == 403
                assert dev_client.get("/api/v1/student/roadmap", headers=uhdr).status_code == 403
                assert dev_client.get("/api/v1/student/plan/today", headers=uhdr).status_code == 403
                assert dev_client.post("/api/v1/student/diagnostic/start", headers=uhdr).status_code == 403
                assert dev_client.get("/api/v1/student/diagnostic/history", headers=uhdr).status_code == 403

            # university_staff can GET analytics/depts/batches but CANNOT POST/PATCH write endpoints
            staff_tok = dev_client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "staff@rbac.edu", "password": "StrongTestPass123!"},
            ).json()["access_token"]
            staff_hdr = {"Authorization": f"Bearer {staff_tok}"}
            assert dev_client.get("/api/v1/university/analytics", headers=staff_hdr).status_code == 200
            assert dev_client.get("/api/v1/university/departments", headers=staff_hdr).status_code == 200
            assert dev_client.get("/api/v1/university/batches", headers=staff_hdr).status_code == 200
            assert dev_client.post("/api/v1/university/departments", headers=staff_hdr, json={"code": "ECE", "name": "ECE"}).status_code == 403
            assert dev_client.post("/api/v1/university/batches", headers=staff_hdr, json={"code": "2028", "label": "2028"}).status_code == 403
            assert (
                dev_client.patch(
                    "/api/v1/university/assignments",
                    headers=staff_hdr,
                    json={"student_user_id": str(stu_id), "department_id": None, "batch_id": None},
                ).status_code
                == 403
            )

        # Staging with demo_mode=True serves DRAFT with banner=True
        demo_app = create_app(settings=base_settings.model_copy(update={"app_env": "staging", "demo_mode": True}))
        with TestClient(demo_app, base_url="https://testserver") as demo_client:
            demo_tok = demo_client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "stu@rbac.edu", "password": "StrongTestPass123!"},
            ).json()["access_token"]
            demo_hdr = {"Authorization": f"Bearer {demo_tok}"}
            demo_rm = demo_client.get("/api/v1/student/roadmap", headers=demo_hdr)
            assert demo_rm.status_code == 200 and demo_rm.json()["draft_content_banner"] is True
            assert len(demo_rm.json()["skills"]) == 48

        # Production (even if demo_mode=True is misconfigured!) never serves DRAFT items or cached DRAFT plans
        prod_app = create_app(settings=base_settings.model_copy(update={"app_env": "production", "demo_mode": True}))
        with TestClient(prod_app, base_url="https://testserver") as prod_client:
            prod_tok = prod_client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "stu@rbac.edu", "password": "StrongTestPass123!"},
            ).json()["access_token"]
            prod_hdr = {"Authorization": f"Bearer {prod_tok}"}
            prod_rm = prod_client.get("/api/v1/student/roadmap", headers=prod_hdr)
            prod_plan = prod_client.get("/api/v1/student/plan/today", headers=prod_hdr)
            assert prod_rm.status_code == 200
            assert prod_rm.json()["draft_content_banner"] is False
            assert prod_rm.json()["skills"] == []
            assert prod_plan.status_code == 200
            assert prod_plan.json()["draft_content_banner"] is False
            assert prod_plan.json()["items"] == []
    finally:
        _cleanup_tenant(migrator_engine, tid)
        migrator_engine.dispose()


def test_diagnostic_cooldown_returns_409_and_stage2_api_rejects_diag_items_and_enforces_cooldown() -> None:
    """Diagnostic retake cooldown returns HTTP 409 with next_allowed_date; Stage 2 API uses check bank, rejects diag Qs, and throttles retries."""
    settings = get_settings().model_copy(update={"app_env": "development"})
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)

    tid = uuid.uuid4()
    slug = f"cool-{tid.hex[:8]}"
    try:
        _seed_user(migrator_engine, tenant_id=tid, slug=slug, email="stu@cool.edu", role="student")
        app = create_app(settings=settings)
        with TestClient(app, base_url="https://testserver") as client:
            tok = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "stu@cool.edu", "password": "StrongTestPass123!"},
            ).json()["access_token"]
            hdr = {"Authorization": f"Bearer {tok}"}
            assert client.post("/api/v1/student/consent", headers=hdr, json={"purpose": "core_analytics", "granted": True}).status_code == 201

            # Submit diagnostic once -> immediate retry must return HTTP 409 with machine-readable code & next_allowed_date
            start1 = client.post("/api/v1/student/diagnostic/start", headers=hdr)
            assert start1.status_code == 200
            aid1 = start1.json()["attempt_id"]
            diag_q0 = start1.json()["questions"][0]
            sub1 = client.post(
                f"/api/v1/student/diagnostic/{aid1}/submit",
                headers=hdr,
                json={"answers": {diag_q0["question_id"]: diag_q0["options"][0]["key"]}},
            )
            assert sub1.status_code == 200

            retake = client.post("/api/v1/student/diagnostic/start", headers=hdr)
            assert retake.status_code == 409
            err = retake.json()["error"]
            assert err["code"] == "RETAKE_COOLDOWN_ACTIVE"
            assert err["next_allowed_date"]
            assert err["next_allowed_at"]
            assert int(err["retry_after_seconds"]) >= 1

            # Stage 2 check endpoint -> separate check item; reject diagnostic question ID; 3 failures -> 409 cooldown
            with migrator_engine.connect() as conn:
                skill_row = conn.execute(
                    text("SELECT id, slug FROM skills WHERE slug = 'sql_select_where'")
                ).mappings().one()
                sid = str(skill_row["id"])
                diag_qid = str(
                    conn.execute(
                        text("SELECT id FROM questions WHERE slug = 'q_sql_where_and_or'")
                    ).scalar_one()
                )

            chk_get = client.get(f"/api/v1/student/skills/{sid}/check-item", headers=hdr)
            assert chk_get.status_code == 200
            chk_body = chk_get.json()
            assert chk_body["draft_content_banner"] is True
            assert "correct_option_key" not in chk_body["check_item"]
            assert "explanation" not in chk_body["check_item"]
            chk_id = chk_body["check_item"]["check_item_id"]

            # Passing a diagnostic question ID MUST fail
            bad_reuse = client.post(
                f"/api/v1/student/skills/{sid}/complete-learning",
                headers=hdr,
                json={"check_item_id": diag_qid, "selected_option_key": "a"},
            )
            assert bad_reuse.status_code == 400
            assert bad_reuse.json()["error"]["code"] == "INVALID_LEARNING_CHECK"

            with migrator_engine.connect() as conn:
                ans_key = conn.execute(
                    text("SELECT correct_option_key FROM skill_check_items WHERE id = :id"),
                    {"id": chk_id},
                ).scalar_one()
            wrong = "b" if ans_key != "b" else "c"

            for _ in range(settings.learning_check_max_attempts):
                r_fail = client.post(
                    f"/api/v1/student/skills/{sid}/complete-learning",
                    headers=hdr,
                    json={"check_item_id": chk_id, "selected_option_key": wrong},
                )
                assert r_fail.status_code == 200 and r_fail.json()["passed"] is False

            r_cool = client.post(
                f"/api/v1/student/skills/{sid}/complete-learning",
                headers=hdr,
                json={"check_item_id": chk_id, "selected_option_key": ans_key},
            )
            assert r_cool.status_code == 409
            c_err = r_cool.json()["error"]
            assert c_err["code"] == "LEARNING_CHECK_COOLDOWN_ACTIVE"
            assert c_err["next_allowed_at"]
            assert c_err["next_allowed_date"]
    finally:
        _cleanup_tenant(migrator_engine, tid)
        migrator_engine.dispose()


def test_overlapping_department_and_batch_groups_prevent_differencing_recovery() -> None:
    """Concrete overlapping cohort test: one group < 5 cannot be recovered by subtracting published numbers (totals or completions)."""
    settings = get_settings().model_copy(update={"app_env": "development"})
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)

    tid = uuid.uuid4()
    slug = f"ovl-{tid.hex[:8]}"
    try:
        _seed_user(migrator_engine, tenant_id=tid, slug=slug, email="tpo@ovl.edu", role="university_admin")
        # Concrete 22-student overlapping population across 4 Departments & 2 Batches:
        #   - Dept CSE: 6 (all in Batch 2026, 6 completed)
        #   - Dept BIO: 7 (4 in Batch 2026, 3 in Batch 2027, 7 completed)
        #   - Dept ECE: 5 (all 5 in Batch 2027, 0 completed)
        #   - Dept IT:  4 (< 5! 1 in Batch 2026, 3 in Batch 2027, 2 completed)
        # Totals check:
        #   overall = 22, completed = 15 (incomplete = 7 >= 5 -> overall publishes 22 and 15)
        #   by_department: IT=4 (<5) -> suppressed; ECE=5 (smallest >=5) -> total+completion complement-suppressed!
        #     Hidden completed in {IT, ECE} = 2 + 0 = 2 (<5!) -> MUST ALSO suppress CSE completed (smallest visible comp_ok)!
        #   by_batch (overlaps departments!): Batch 2026 = 11 (>=5), Batch 2027 = 11 (>=5), completed 11 / 4!
        #     Wait: in Batch 2027 completed = 4 (<5) -> both batches completion-suppressed!
        dept_plan = [
            ("cse", 6, "2026", True),
            ("bio_a", 4, "2026", True),
            ("bio_b", 3, "2027", True),
            ("ece", 5, "2027", False),
            ("it_a", 1, "2026", True),
            ("it_b1", 1, "2027", True),
            ("it_b2", 2, "2027", False),
        ]
        created_by_bucket: dict[str, list[uuid.UUID]] = {}
        submitted_students: list[uuid.UUID] = []
        idx = 0
        for bkey, count, _batch, is_comp in dept_plan:
            created_by_bucket[bkey] = []
            for _ in range(count):
                idx += 1
                uid = _seed_user(migrator_engine, tenant_id=tid, slug=slug, email=f"s{idx}@ovl.edu", role="student")
                created_by_bucket[bkey].append(uid)
                if is_comp:
                    submitted_students.append(uid)

        with migrator_engine.begin() as conn:
            set_tenant_context(conn, tid)
            for sid in submitted_students:
                conn.execute(
                    text(
                        "INSERT INTO diagnostic_attempts (id, tenant_id, student_id, track, status, question_order_json, submitted_at) "
                        "VALUES (:aid, :tid, :sid, 'data_analyst', 'submitted', '[]'::jsonb, now())"
                    ),
                    {"aid": str(uuid.uuid4()), "tid": str(tid), "sid": str(sid)},
                )

        app = create_app(settings=settings)
        with TestClient(app, base_url="https://testserver") as client:
            adm_tok = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "tpo@ovl.edu", "password": "StrongTestPass123!"},
            ).json()["access_token"]
            hdr = {"Authorization": f"Bearer {adm_tok}"}

            d_cse = client.post("/api/v1/university/departments", headers=hdr, json={"code": "CSE", "name": "CSE"}).json()["id"]
            d_bio = client.post("/api/v1/university/departments", headers=hdr, json={"code": "BIO", "name": "BIO"}).json()["id"]
            d_ece = client.post("/api/v1/university/departments", headers=hdr, json={"code": "ECE", "name": "ECE"}).json()["id"]
            d_it = client.post("/api/v1/university/departments", headers=hdr, json={"code": "IT", "name": "IT"}).json()["id"]
            b_2026 = client.post("/api/v1/university/batches", headers=hdr, json={"code": "2026", "label": "2026"}).json()["id"]
            b_2027 = client.post("/api/v1/university/batches", headers=hdr, json={"code": "2027", "label": "2027"}).json()["id"]

            mapping = {
                "cse": (d_cse, b_2026),
                "bio_a": (d_bio, b_2026),
                "bio_b": (d_bio, b_2027),
                "ece": (d_ece, b_2027),
                "it_a": (d_it, b_2026),
                "it_b1": (d_it, b_2027),
                "it_b2": (d_it, b_2027),
            }
            for bkey, (did, bid) in mapping.items():
                for uid in created_by_bucket[bkey]:
                    assert client.patch(
                        "/api/v1/university/assignments",
                        headers=hdr,
                        json={"student_user_id": str(uid), "department_id": did, "batch_id": bid},
                    ).status_code == 200

            an = client.get("/api/v1/university/analytics", headers=hdr).json()
            assert "by_department_batch" not in an  # Never publish cross-tab intersection

            overall_total = an["overall"]["total_students"]
            overall_comp = an["overall"]["completed_students"]
            assert overall_total == 22 and overall_comp == 15

            depts = {d["code"]: d for d in an["by_department"]}
            # Small group IT (n=4) and its complement ECE (n=5) are BOTH suppressed
            assert depts["IT"]["suppressed"] is True and depts["IT"]["total_students"] is None
            assert depts["ECE"]["suppressed"] is True and depts["ECE"]["total_students"] is None

            # Subtracting published department totals cannot recover <5 (remainder 22 - 6 - 7 = 9 >= 5)
            published_dept_totals = sum(d["total_students"] for d in depts.values() if d["total_students"] is not None)
            assert overall_total - published_dept_totals >= 5

            # Subtracting published department completions also leaves remainder >= 5 (prevents IT_comp=2 recovery!)
            published_dept_comp = sum(d["completed_students"] for d in depts.values() if d["completed_students"] is not None)
            assert overall_comp - published_dept_comp >= 5

            # Subtracting batch numbers cannot isolate IT=4 either (2026=11, 2027=11 both cross-cut depts; completions hidden)
            batches = {b["code"]: b for b in an["by_batch"]}
            assert batches["2026"]["total_students"] == 11
            assert batches["2027"]["total_students"] == 11
            assert batches["2027"]["completion_suppressed"] is True
            assert batches["2026"]["completion_suppressed"] is True
    finally:
        _cleanup_tenant(migrator_engine, tid)
        migrator_engine.dispose()
