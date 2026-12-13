"""Phase 2 Step D TDD tests: university RBAC (admin vs staff vs student), cross-tenant isolation, and taxonomy guards."""

from __future__ import annotations

import uuid
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import set_tenant_context
from app.domains.catalog.loader import sync_catalog_to_db
from app.main import create_app


BACKEND_DIR = Path(__file__).resolve().parents[1]
SEED_DIR = BACKEND_DIR / "content_seeds" / "data_analyst"


def _seed_user(
    migrator_engine,
    *,
    tenant_id: uuid.UUID,
    slug: str,
    email: str,
    role: str,
) -> uuid.UUID:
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
                "VALUES (:id, :tid, :mail, 'StepD User', :pw, true)"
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
            "tenant_departments",
            "tenant_batches",
            "memberships",
            "users",
        ):
            conn.execute(text(f"DELETE FROM {tbl} WHERE tenant_id = :tid"), {"tid": str(tid)})
        conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})


def test_university_role_permissions_staff_read_only_student_forbidden_and_cross_tenant_isolation() -> None:
    """Enforce university_admin writes vs university_staff read-only vs student 403, plus strict cross-tenant isolation."""
    settings = get_settings().model_copy(update={"app_env": "development"})
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)

    t1, t2 = uuid.uuid4(), uuid.uuid4()
    s1, s2 = f"stepd1-{t1.hex[:6]}", f"stepd2-{t2.hex[:6]}"
    try:
        _seed_user(migrator_engine, tenant_id=t1, slug=s1, email="admin@d1.edu", role="university_admin")
        _seed_user(migrator_engine, tenant_id=t1, slug=s1, email="staff@d1.edu", role="university_staff")
        stu_t1 = _seed_user(migrator_engine, tenant_id=t1, slug=s1, email="stu@d1.edu", role="student")

        _seed_user(migrator_engine, tenant_id=t2, slug=s2, email="admin@d2.edu", role="university_admin")
        stu_t2 = _seed_user(migrator_engine, tenant_id=t2, slug=s2, email="stu@d2.edu", role="student")

        app = create_app(settings=settings)
        with TestClient(app, base_url="https://testserver") as client:
            adm1 = client.post("/api/v1/auth/login", json={"tenant_slug": s1, "email": "admin@d1.edu", "password": "StrongTestPass123!"}).json()["access_token"]
            stf1 = client.post("/api/v1/auth/login", json={"tenant_slug": s1, "email": "staff@d1.edu", "password": "StrongTestPass123!"}).json()["access_token"]
            stu1 = client.post("/api/v1/auth/login", json={"tenant_slug": s1, "email": "stu@d1.edu", "password": "StrongTestPass123!"}).json()["access_token"]
            adm2 = client.post("/api/v1/auth/login", json={"tenant_slug": s2, "email": "admin@d2.edu", "password": "StrongTestPass123!"}).json()["access_token"]

            h_adm1 = {"Authorization": f"Bearer {adm1}"}
            h_stf1 = {"Authorization": f"Bearer {stf1}"}
            h_stu1 = {"Authorization": f"Bearer {stu1}"}
            h_adm2 = {"Authorization": f"Bearer {adm2}"}

            # 1. Tenant 1 admin creates department & batch cleanly; assigns own student cleanly
            d1 = client.post("/api/v1/university/departments", headers=h_adm1, json={"code": "CSE", "name": "Computer Science"})
            b1 = client.post("/api/v1/university/batches", headers=h_adm1, json={"code": "2027", "label": "Batch 2027"})
            assert d1.status_code == 201 and b1.status_code == 201
            d1_id, b1_id = d1.json()["id"], b1.json()["id"]

            d2 = client.post("/api/v1/university/departments", headers=h_adm2, json={"code": "ECE", "name": "Electronics"})
            b2 = client.post("/api/v1/university/batches", headers=h_adm2, json={"code": "2028", "label": "Batch 2028"})
            assert d2.status_code == 201 and b2.status_code == 201
            d2_id, b2_id = d2.json()["id"], b2.json()["id"]

            own_assign = client.patch(
                "/api/v1/university/assignments",
                headers=h_adm1,
                json={"student_user_id": str(stu_t1), "department_id": d1_id, "batch_id": b1_id},
            )
            assert own_assign.status_code == 200
            assert own_assign.json() == {"assigned": True, "department_id": d1_id, "batch_id": b1_id}

            # 2. university_staff gets read-only access ONLY (200 reads, 403 on all writes!)
            assert client.get("/api/v1/university/overview", headers=h_stf1).status_code == 200
            assert client.get("/api/v1/university/analytics", headers=h_stf1).status_code == 200
            depts_stf = client.get("/api/v1/university/departments", headers=h_stf1)
            batches_stf = client.get("/api/v1/university/batches", headers=h_stf1)
            assert depts_stf.status_code == 200 and [d["code"] for d in depts_stf.json()["departments"]] == ["CSE"]
            assert batches_stf.status_code == 200 and [b["code"] for b in batches_stf.json()["batches"]] == ["2027"]

            assert client.post("/api/v1/university/departments", headers=h_stf1, json={"code": "MECH", "name": "Mechanical"}).status_code == 403
            assert client.post("/api/v1/university/batches", headers=h_stf1, json={"code": "2029", "label": "Batch 2029"}).status_code == 403
            assert client.patch("/api/v1/university/assignments", headers=h_stf1, json={"student_user_id": str(stu_t1), "department_id": d1_id}).status_code == 403

            # 3. Student role receives 403 on ALL university routes (server enforced)
            for method, path, body in (
                ("GET", "/api/v1/university/overview", None),
                ("GET", "/api/v1/university/analytics", None),
                ("GET", "/api/v1/university/departments", None),
                ("GET", "/api/v1/university/batches", None),
                ("POST", "/api/v1/university/departments", {"code": "HACK", "name": "Hack"}),
                ("POST", "/api/v1/university/batches", {"code": "2099", "label": "Hack"}),
                ("PATCH", "/api/v1/university/assignments", {"student_user_id": str(stu_t1), "department_id": d1_id}),
            ):
                res = client.request(method, path, headers=h_stu1, json=body)
                assert res.status_code == 403, f"Expected 403 for student on {method} {path}, got {res.status_code}"

            # 4. Cross-tenant isolation: Tenant 1 admin CANNOT assign Tenant 2's student OR Tenant 2's dept/batch!
            x_student = client.patch(
                "/api/v1/university/assignments",
                headers=h_adm1,
                json={"student_user_id": str(stu_t2), "department_id": d1_id, "batch_id": b1_id},
            )
            assert x_student.status_code == 404

            x_dept = client.patch(
                "/api/v1/university/assignments",
                headers=h_adm1,
                json={"student_user_id": str(stu_t1), "department_id": d2_id, "batch_id": b1_id},
            )
            assert x_dept.status_code == 404

            x_batch = client.patch(
                "/api/v1/university/assignments",
                headers=h_adm1,
                json={"student_user_id": str(stu_t1), "department_id": d1_id, "batch_id": b2_id},
            )
            assert x_batch.status_code == 404

            # Tenant 1 lists contain ONLY Tenant 1 depts/batches (never Tenant 2)
            assert "ECE" not in [d["code"] for d in client.get("/api/v1/university/departments", headers=h_adm1).json()["departments"]]
            assert "2028" not in [b["code"] for b in client.get("/api/v1/university/batches", headers=h_adm1).json()["batches"]]
    finally:
        _cleanup_tenant(migrator_engine, t1)
        _cleanup_tenant(migrator_engine, t2)
        migrator_engine.dispose()
