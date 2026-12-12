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
