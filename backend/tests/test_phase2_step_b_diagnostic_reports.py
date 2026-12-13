"""Phase 2 Step B TDD tests: 0008 migration, question_problem_reports RLS/limits, pre-submit secrecy, resume index, idempotent submit, and dev demo student seed."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from unittest.mock import patch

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
from scripts.seed_demo_tenants import seed_single_demo_student


BACKEND_DIR = Path(__file__).resolve().parents[1]
SEED_DIR = BACKEND_DIR / "content_seeds" / "data_analyst"


def _seed_user(
    migrator_engine,
    *,
    tenant_id: uuid.UUID,
    slug: str,
    email: str,
    role: str = "student",
    full_name: str = "Student",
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
                "VALUES (:id, :tid, :mail, :fname, :pw, true)"
            ),
            {
                "id": str(uid),
                "tid": str(tenant_id),
                "mail": email,
                "fname": full_name,
                "pw": hash_password("StrongTestPass123!"),
            },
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


def test_0008_migration_up_down_up_and_rls_security_definer_meta_checks() -> None:
    """0008 upgrades/downgrades cleanly and maintains 100% RLS and SECURITY DEFINER coverage."""
    settings = get_settings()
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", settings.migration_database_url)

    command.upgrade(cfg, "head")
    command.downgrade(cfg, "0007_phase2_checks_approvals")
    command.upgrade(cfg, "head")

    migrator_engine = create_engine(settings.migration_database_url, future=True)
    try:
        with migrator_engine.connect() as conn:
            assert find_unprotected_tenant_tables(conn) == []
            assert find_unsafe_security_definer_functions(conn) == []
    finally:
        migrator_engine.dispose()


def test_question_problem_reports_rls_append_only_short_note_limit_and_rate_limit(tmp_path: Path) -> None:
    """question_problem_reports enforces RLS, short note length <=280, append-only grants, rate limits, and review export."""
    settings = get_settings().model_copy(update={"app_env": "development"})
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    app_engine = create_engine(settings.database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)

    t1, t2 = uuid.uuid4(), uuid.uuid4()
    try:
        s1_uid = _seed_user(
            migrator_engine,
            tenant_id=t1,
            slug=f"rpt1-{t1.hex[:6]}",
            email="s1@rpt.edu",
            full_name="Priya IdentifiableStudent",
        )
        _seed_user(migrator_engine, tenant_id=t2, slug=f"rpt2-{t2.hex[:6]}", email="s2@rpt.edu")
        with migrator_engine.connect() as conn:
            q_ids = [
                str(r[0])
                for r in conn.execute(text("SELECT id FROM questions ORDER BY slug LIMIT 12")).all()
            ]

        app = create_app(settings=settings)
        with TestClient(app, base_url="https://testserver") as client:
            tok1 = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": f"rpt1-{t1.hex[:6]}", "email": "s1@rpt.edu", "password": "StrongTestPass123!"},
            ).json()["access_token"]
            hdr1 = {"Authorization": f"Bearer {tok1}"}
            assert client.post("/api/v1/student/consent", headers=hdr1, json={"purpose": "core_analytics", "granted": True}).status_code == 201

            start_res = client.post("/api/v1/student/diagnostic/start", headers=hdr1).json()
            aid = start_res["attempt_id"]

            # Reject free text > 280 chars & unknown reason_code
            assert (
                client.post(
                    f"/api/v1/student/questions/{q_ids[0]}/report-problem",
                    headers=hdr1,
                    json={"attempt_id": aid, "reason_code": "unclear_prompt", "short_note": "x" * 281},
                ).status_code
                == 422
            )
            assert (
                client.post(
                    f"/api/v1/student/questions/{q_ids[0]}/report-problem",
                    headers=hdr1,
                    json={"attempt_id": aid, "reason_code": "bogus_reason", "short_note": "hi"},
                ).status_code
                == 422
            )

            # Valid report with HTML/XSS payload + idempotent double click on same (attempt_id, question_id)
            ok1 = client.post(
                f"/api/v1/student/questions/{q_ids[0]}/report-problem",
                headers=hdr1,
                json={
                    "attempt_id": aid,
                    "reason_code": "wrong_answer_key",
                    "short_note": "Expected row count looks off. <script>alert(1)</script><img src=x onerror=alert(1)>",
                },
            )
            ok2 = client.post(
                f"/api/v1/student/questions/{q_ids[0]}/report-problem",
                headers=hdr1,
                json={"attempt_id": aid, "reason_code": "wrong_answer_key", "short_note": "Duplicate click."},
            )
            assert ok1.status_code == 200 and ok2.status_code == 200
            assert ok1.json()["report_id"] == ok2.json()["report_id"]
            assert ok2.json()["already_reported"] is True

            # Rate limit: 2 calls above + 8 distinct questions = 10 calls / 60s -> 11th returns 429 + Retry-After
            for qid in q_ids[1:9]:
                assert (
                    client.post(
                        f"/api/v1/student/questions/{qid}/report-problem",
                        headers=hdr1,
                        json={"reason_code": "typo_or_formatting", "short_note": "Formatting check"},
                    ).status_code
                    == 200
                )
            limited = client.post(
                f"/api/v1/student/questions/{q_ids[9]}/report-problem",
                headers=hdr1,
                json={"reason_code": "other", "short_note": "Too fast"},
            )
            assert limited.status_code == 429
            assert int(limited.headers["Retry-After"]) >= 1

        # Verify DB stores raw unmodified short_note (HTML escaping happens at output/export only, never on stored data)
        raw_xss_note = "Expected row count looks off. <script>alert(1)</script><img src=x onerror=alert(1)>"
        with app_engine.begin() as conn:
            set_tenant_context(conn, t2)
            assert conn.execute(text("SELECT count(*) FROM question_problem_reports")).scalar_one() == 0

            set_tenant_context(conn, t1)
            assert conn.execute(text("SELECT count(*) FROM question_problem_reports")).scalar_one() == 9
            stored_note = conn.execute(
                text("SELECT short_note FROM question_problem_reports WHERE question_id = :qid LIMIT 1"),
                {"qid": q_ids[0]},
            ).scalar_one()
            assert stored_note == raw_xss_note
            with pytest.raises(ProgrammingError):
                conn.execute(text("DELETE FROM question_problem_reports"))

        # Export content review pack: loader preserves raw DB data (still anonymized);
        # HTML escaping occurs strictly on the export output!
        reports_by_slug = load_question_problem_reports_by_slug(migrator_engine)
        all_reports = [rep for reps in reports_by_slug.values() for rep in reps]
        assert len(all_reports) >= 1
        for rep in all_reports:
            assert set(rep.keys()) == {"question_id", "reason_code", "short_note", "created_at"}
        assert any(rep["short_note"] == raw_xss_note for rep in all_reports)
        serialized_reports = json.dumps(reports_by_slug)
        for pii in (str(s1_uid), str(t1), "s1@rpt.edu", "Priya IdentifiableStudent", aid):
            assert pii not in serialized_reports

        out_md = tmp_path / "PACK_WITH_REPORTS.md"
        export_content_review_pack(
            seed_dir=SEED_DIR,
            output_path=out_md,
            reported_problems_by_slug=reports_by_slug,
        )
        content_txt = out_md.read_text(encoding="utf-8")
        assert "Student Problem Reports" in content_txt
        assert "Expected row count looks off." in content_txt
        assert q_ids[0] in content_txt
        for pii in (str(s1_uid), str(t1), "s1@rpt.edu", "Priya IdentifiableStudent", aid):
            assert pii not in content_txt
        assert "<script>" not in content_txt
        assert "<img" not in content_txt
        assert "&lt;script&gt;alert(1)&lt;/script&gt;" in content_txt
    finally:
        _cleanup_tenant(migrator_engine, t1)
        _cleanup_tenant(migrator_engine, t2)
        app_engine.dispose()
        migrator_engine.dispose()


def test_diagnostic_api_hides_keys_before_submit_resumes_same_question_and_is_idempotent_on_submit() -> None:
    """API responses before submit never expose answer keys/explanations; save persists index; double submit is idempotent."""
    settings = get_settings().model_copy(update={"app_env": "development"})
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)

    tid = uuid.uuid4()
    slug = f"stepb-{tid.hex[:6]}"
    try:
        uid = _seed_user(migrator_engine, tenant_id=tid, slug=slug, email="stu@stepb.edu")
        _seed_user(migrator_engine, tenant_id=tid, slug=slug, email="tpo@stepb.edu", role="university_admin")
        app = create_app(settings=settings)
        with TestClient(app, base_url="https://testserver") as client:
            tok = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "stu@stepb.edu", "password": "StrongTestPass123!"},
            ).json()["access_token"]
            hdr = {"Authorization": f"Bearer {tok}"}
            assert client.post("/api/v1/student/consent", headers=hdr, json={"purpose": "core_analytics", "granted": True}).status_code == 201

            # 1. Start response must NEVER include correct_option_key or explanation
            start_r = client.post("/api/v1/student/diagnostic/start", headers=hdr)
            assert start_r.status_code == 200
            raw_start = start_r.text
            assert "correct_option_key" not in raw_start
            assert "explanation" not in raw_start
            start_json = start_r.json()
            assert start_json["current_question_index"] == 0
            aid = start_json["attempt_id"]
            q0 = start_json["questions"][0]

            # 2. Save draft answers for q0 (options[0]) & q1 (options[0]) + current_question_index=7
            q1 = start_json["questions"][1]
            draft_q0_choice = q0["options"][0]["key"]
            submitted_q0_choice = q0["options"][1]["key"]
            draft_q1_choice = q1["options"][0]["key"]
            save_r = client.patch(
                f"/api/v1/student/diagnostic/{aid}/save",
                headers=hdr,
                json={
                    "answers": {
                        q0["question_id"]: draft_q0_choice,
                        q1["question_id"]: draft_q1_choice,
                    },
                    "current_question_index": 7,
                },
            )
            assert save_r.status_code == 200
            assert "correct_option_key" not in save_r.text
            assert "explanation" not in save_r.text
            assert save_r.json()["current_question_index"] == 7

            get_r = client.get(f"/api/v1/student/diagnostic/{aid}", headers=hdr)
            assert get_r.status_code == 200
            assert "correct_option_key" not in get_r.text
            assert "explanation" not in get_r.text
            assert get_r.json()["current_question_index"] == 7

            resume_r = client.post("/api/v1/student/diagnostic/start", headers=hdr)
            assert resume_r.status_code == 200
            assert resume_r.json()["attempt_id"] == aid
            assert resume_r.json()["resumed"] is True
            assert resume_r.json()["current_question_index"] == 7
            assert "correct_option_key" not in resume_r.text
            assert "explanation" not in resume_r.text

            # 3. Submitted answer MUST win when differing from saved draft (q0 submitted=options[1] vs draft=options[0]),
            #    while q1 omitted from submit falls back to saved draft (options[0]), and double submit is idempotent!
            sub_answers = {q["question_id"]: q["options"][0]["key"] for q in start_json["questions"][2:]}
            sub_answers[q0["question_id"]] = submitted_q0_choice
            sub1 = client.post(f"/api/v1/student/diagnostic/{aid}/submit", headers=hdr, json={"answers": sub_answers})
            sub2 = client.post(f"/api/v1/student/diagnostic/{aid}/submit", headers=hdr, json={"answers": sub_answers})
            assert sub1.status_code == 200 and sub2.status_code == 200
            b1, b2 = sub1.json(), sub2.json()
            assert b1["already_submitted"] is False
            assert b2["already_submitted"] is True
            fb_by_q = {item["question_id"]: item for item in b1["item_feedback"]}
            assert fb_by_q[q0["question_id"]]["selected_option_key"] == submitted_q0_choice
            assert fb_by_q[q0["question_id"]]["selected_option_key"] != draft_q0_choice
            assert fb_by_q[q1["question_id"]]["selected_option_key"] == draft_q1_choice
            assert b1["pillar_results"] == b2["pillar_results"]
            assert len(b1["item_feedback"]) == 24
            assert len(b2["item_feedback"]) == 24
            assert b1["item_feedback"][0]["explanation"]
            assert b1["item_feedback"][0]["prompt"]

            # Reloading submitted attempt via GET returns itemised explanations
            post_get = client.get(f"/api/v1/student/diagnostic/{aid}", headers=hdr)
            assert post_get.status_code == 200
            pg = post_get.json()
            assert pg["status"] == "submitted"
            assert len(pg["item_feedback"]) == 24
            assert pg["item_feedback"][0]["correct_option_key"]
            assert pg["item_feedback"][0]["explanation"]

            with migrator_engine.connect() as conn:
                set_tenant_context(conn, tid)
                ans_count = conn.execute(
                    text("SELECT count(*) FROM attempt_answers WHERE attempt_id = :aid"),
                    {"aid": aid},
                ).scalar_one()
                pil_count = conn.execute(
                    text("SELECT count(*) FROM student_pillar_diagnostics WHERE attempt_id = :aid"),
                    {"aid": aid},
                ).scalar_one()
                audit_count = conn.execute(
                    text("SELECT count(*) FROM audit_logs WHERE actor_id = :uid AND action = 'diagnostic_submitted'"),
                    {"uid": str(uid)},
                ).scalar_one()
                assert int(ans_count) == 24
                assert int(pil_count) == 4
                assert int(audit_count) == 1

            # 4. Confirm university role gets only aggregate analytics (never individual answers) and 403 on student diagnostic
            uni_tok = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "tpo@stepb.edu", "password": "StrongTestPass123!"},
            ).json()["access_token"]
            uni_hdr = {"Authorization": f"Bearer {uni_tok}"}
            assert client.get(f"/api/v1/student/diagnostic/{aid}", headers=uni_hdr).status_code == 403
            an = client.get("/api/v1/university/analytics", headers=uni_hdr)
            assert an.status_code == 200
            an_text = json.dumps(an.json())
            assert str(uid) not in an_text
            assert "attempt_answers" not in an_text
            assert "item_feedback" not in an_text
    finally:
        _cleanup_tenant(migrator_engine, tid)
        migrator_engine.dispose()


def test_single_demo_student_seed_requires_dev_and_has_no_hardcoded_password() -> None:
    """Single demo student seeder enforces APP_ENV=development and creates verified consented student."""
    settings = get_settings()
    with pytest.raises(SystemExit):
        seed_single_demo_student(
            app_env="production",
            migration_database_url=settings.migration_database_url,
            demo_password="ValidLongPassword123!",
        )
    with pytest.raises(SystemExit):
        seed_single_demo_student(
            app_env="test",
            migration_database_url=settings.migration_database_url,
            demo_password="ValidLongPassword123!",
        )

    slug = f"demodev-{uuid.uuid4().hex[:8]}"
    mail = f"demo.{uuid.uuid4().hex[:6]}@demo.edu.in"
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    tid: uuid.UUID | None = None
    try:
        res = seed_single_demo_student(
            app_env="development",
            migration_database_url=settings.migration_database_url,
            demo_password="CustomInteractivePass123!",
            tenant_slug=slug,
            student_email=mail,
        )
        assert res["status"] == "created"
        with migrator_engine.connect() as conn:
            tid = conn.execute(text("SELECT id FROM tenants WHERE slug = :slug"), {"slug": slug}).scalar_one()
            set_tenant_context(conn, tid)
            u = conn.execute(text("SELECT is_email_verified FROM users WHERE lower(email) = :m"), {"m": mail}).scalar_one()
            assert u is True
    finally:
        if tid is not None:
            _cleanup_tenant(migrator_engine, tid)
        migrator_engine.dispose()


def test_all_university_routes_openapi_and_responses_forbid_per_student_fields() -> None:
    """Enumerate EVERY /api/v1/university route schema and live response; fail if any per-student field appears."""
    settings = get_settings().model_copy(update={"app_env": "development"})
    app = create_app(settings=settings)
    openapi = app.openapi()
    schemas = openapi.get("components", {}).get("schemas", {})

    uni_operations: list[tuple[str, str, dict]] = []
    for path, methods in openapi.get("paths", {}).items():
        if path.startswith("/api/v1/university"):
            for method, op in methods.items():
                if method.lower() in {"get", "post", "put", "patch", "delete"}:
                    uni_operations.append((path, method.lower(), op))

    # Guard against accidental empty scan
    assert len(uni_operations) >= 7

    forbidden_fields = {
        "student_id",
        "student_user_id",
        "user_id",
        "students",
        "email",
        "full_name",
        "student_name",
        "individual_score",
        "individual_scores",
        "overall_score_pct",
        "score_pct",
        "draft_answers",
        "answers",
        "selected_option_key",
        "attempt_id",
        "short_note",
        "explanation",
        "item_feedback",
    }
    dept_name_allowed_models = {"DepartmentResponse", "DepartmentAggregateBucket"}

    def _check_schema(node: object, *, model_name: str = "", path_trace: str = "") -> None:
        if isinstance(node, list):
            for idx, item in enumerate(node):
                _check_schema(item, model_name=model_name, path_trace=f"{path_trace}[{idx}]")
            return
        if not isinstance(node, dict):
            return
        if "$ref" in node:
            ref_name = str(node["$ref"]).split("/")[-1]
            assert ref_name in schemas, f"Missing OpenAPI ref {ref_name} at {path_trace}"
            _check_schema(schemas[ref_name], model_name=ref_name, path_trace=f"{path_trace}->{ref_name}")
            return
        for key in ("anyOf", "oneOf", "allOf"):
            if key in node:
                _check_schema(node[key], model_name=model_name, path_trace=f"{path_trace}.{key}")
        if node.get("type") == "array" and "items" in node:
            _check_schema(node["items"], model_name=model_name, path_trace=f"{path_trace}[]")
            return
        if node.get("type") == "object" or "properties" in node:
            props = node.get("properties")
            # Fail if an endpoint returns an untyped dict[str, object] (missing explicit properties),
            # except bounded string-keyed count buckets in PillarBandDistribution.band_counts.
            if not props:
                if path_trace.endswith(".band_counts"):
                    return
                raise AssertionError(f"Untyped open object schema at {path_trace} — explicit group-summary schema required")
            for prop_name, prop_schema in props.items():
                lower_prop = prop_name.lower()
                assert lower_prop not in forbidden_fields, (
                    f"Forbidden per-student field {prop_name!r} in university schema at {path_trace}"
                )
                if lower_prop == "name":
                    assert model_name in dept_name_allowed_models, (
                        f"Ambiguous 'name' field on {model_name or path_trace}; disallowed on university schemas"
                    )
                _check_schema(prop_schema, model_name=model_name, path_trace=f"{path_trace}.{prop_name}")

    for path, method, op in uni_operations:
        responses = op.get("responses", {})
        ok_resp = responses.get("200") or responses.get("201")
        assert ok_resp, f"Missing 200/201 response definition for {method.upper()} {path}"
        content_json = ok_resp.get("content", {}).get("application/json", {})
        assert "schema" in content_json, f"Missing application/json response schema for {method.upper()} {path}"
        _check_schema(content_json["schema"], path_trace=f"{method.upper()} {path}")

    # Also invoke every live /api/v1/university* endpoint and inspect returned JSON keys recursively
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    tid = uuid.uuid4()
    slug = f"unischema-{tid.hex[:6]}"
    try:
        uni_admin = _seed_user(
            migrator_engine,
            tenant_id=tid,
            slug=slug,
            email="admin@unischema.edu",
            role="university_admin",
            full_name="Dean Admin",
        )
        stu_uid = _seed_user(
            migrator_engine,
            tenant_id=tid,
            slug=slug,
            email="student1@unischema.edu",
            role="student",
            full_name="Student SensitiveName",
        )
        del uni_admin

        with TestClient(app, base_url="https://testserver") as client:
            tok = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "admin@unischema.edu", "password": "StrongTestPass123!"},
            ).json()["access_token"]
            hdr = {"Authorization": f"Bearer {tok}"}

            r_over = client.get("/api/v1/university/overview", headers=hdr)
            r_d_post = client.post("/api/v1/university/departments", headers=hdr, json={"code": "CSE", "name": "Computer Science"})
            r_d_get = client.get("/api/v1/university/departments", headers=hdr)
            r_b_post = client.post("/api/v1/university/batches", headers=hdr, json={"code": "2027", "label": "Batch 2027"})
            r_b_get = client.get("/api/v1/university/batches", headers=hdr)
            r_assign = client.patch(
                "/api/v1/university/assignments",
                headers=hdr,
                json={"student_user_id": str(stu_uid), "department_id": r_d_post.json()["id"], "batch_id": r_b_post.json()["id"]},
            )
            r_assign_email = client.post(
                "/api/v1/university/assignments/by-email",
                headers=hdr,
                json={"emails": ["student1@unischema.edu"], "department_id": r_d_post.json()["id"], "batch_id": r_b_post.json()["id"]},
            )
            r_an = client.get("/api/v1/university/analytics", headers=hdr)

            for r in (r_over, r_d_post, r_d_get, r_b_post, r_b_get, r_assign, r_assign_email, r_an):
                assert r.status_code in (200, 201)
                serialized = json.dumps(r.json())
                assert str(stu_uid) not in serialized
                assert "student1@unischema.edu" not in serialized
                assert "Student SensitiveName" not in serialized

                def _walk_json(val: object, allow_dept_name: bool = False) -> None:
                    if isinstance(val, list):
                        for item in val:
                            _walk_json(item, allow_dept_name=allow_dept_name)
                    elif isinstance(val, dict):
                        for k, v in val.items():
                            assert k.lower() not in forbidden_fields
                            is_dept = allow_dept_name or k == "by_department" or r.request.url.path.endswith("/departments")
                            if k.lower() == "name":
                                assert is_dept
                            _walk_json(v, allow_dept_name=is_dept)

                _walk_json(r.json())
    finally:
        _cleanup_tenant(migrator_engine, tid)
        migrator_engine.dispose()
