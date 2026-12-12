"""Phase 2 Step 1 TDD tests: 0006 migration, RLS meta-checks, non-writable catalog grants, DAG cycles, and DB invariants."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from pathlib import Path

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DatabaseError, IntegrityError, ProgrammingError

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.rls import find_unsafe_security_definer_functions, find_unprotected_tenant_tables
from app.db.session import set_tenant_context


BACKEND_DIR = Path(__file__).resolve().parents[1]


def test_0006_migration_up_down_up_and_rls_security_definer_meta_checks() -> None:
    """0006 upgrades/downgrades cleanly and preserves fail-closed RLS and SECURITY DEFINER invariants."""
    settings = get_settings()
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", settings.migration_database_url)

    command.upgrade(cfg, "head")
    command.downgrade(cfg, "0005_slice_1_3b_invites_consents")
    command.upgrade(cfg, "head")

    migrator_engine = create_engine(settings.migration_database_url, future=True)
    try:
        with migrator_engine.connect() as conn:
            assert find_unprotected_tenant_tables(conn) == []
            assert find_unsafe_security_definer_functions(conn) == []
    finally:
        migrator_engine.dispose()


def test_global_catalog_tables_are_not_writable_by_app_or_platform_roles() -> None:
    """Global catalog tables allow SELECT only and reject INSERT/UPDATE/DELETE for prepai_app and prepai_platform."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    app_engine = create_engine(settings.database_url, future=True)
    platform_engine = create_engine(settings.platform_database_url, future=True)

    s1 = uuid.uuid4()
    s2 = uuid.uuid4()
    q1 = uuid.uuid4()
    r1 = uuid.uuid4()

    try:
        with migrator_engine.begin() as conn:
            for sid, slug in ((s1, f"cat-s1-{s1.hex[:6]}"), (s2, f"cat-s2-{s2.hex[:6]}")):
                conn.execute(
                    text(
                        "INSERT INTO skills (id, track, slug, name, pillar, difficulty, is_core, estimated_mins, status) "
                        "VALUES (:id, 'data_analyst', :slug, 'Skill', 'sql', 1, true, 20, 'DRAFT')"
                    ),
                    {"id": str(sid), "slug": slug},
                )
            conn.execute(
                text(
                    "INSERT INTO skill_prerequisites (skill_id, prerequisite_skill_id, strength) "
                    "VALUES (:s2, :s1, 'must_have')"
                ),
                {"s2": str(s2), "s1": str(s1)},
            )
            conn.execute(
                text(
                    "INSERT INTO questions (id, track, slug, q_type, pillar, prompt, options_json, correct_option_key, difficulty, explanation, status, source_author_note) "
                    "VALUES (:id, 'data_analyst', :slug, 'mcq', 'sql', 'Q?', CAST('[]' AS jsonb), 'a', 1, 'Exp', 'DRAFT', 'author')"
                ),
                {"id": str(q1), "slug": f"cat-q-{q1.hex[:6]}"},
            )
            conn.execute(
                text("INSERT INTO question_skills (question_id, skill_id, weight) VALUES (:qid, :sid, 1.0)"),
                {"qid": str(q1), "sid": str(s1)},
            )
            conn.execute(
                text(
                    "INSERT INTO curated_resources (id, skill_id, slug, title, url, source_type, duration_mins, difficulty, metadata_note, status) "
                    "VALUES (:id, :sid, :slug, 'Docs', 'https://www.postgresql.org/docs/', 'official_docs', 15, 1, 'Meta', 'DRAFT')"
                ),
                {"id": str(r1), "sid": str(s1), "slug": f"cat-r-{r1.hex[:6]}"},
            )

        write_stmts = (
            f"INSERT INTO skills (id, track, slug, name, pillar, difficulty) VALUES ('{uuid.uuid4()}', 'data_analyst', 'evil', 'Evil', 'sql', 1)",
            f"UPDATE skills SET status = 'APPROVED' WHERE id = '{s1}'",
            f"DELETE FROM skills WHERE id = '{s1}'",
            f"INSERT INTO skill_prerequisites (skill_id, prerequisite_skill_id) VALUES ('{s1}', '{s2}')",
            f"DELETE FROM skill_prerequisites WHERE skill_id = '{s2}'",
            f"INSERT INTO questions (id, track, slug, q_type, pillar, prompt, options_json, correct_option_key, difficulty, explanation, source_author_note) VALUES ('{uuid.uuid4()}', 'data_analyst', 'eq', 'mcq', 'sql', 'P', CAST('[]' AS jsonb), 'a', 1, 'E', 'N')",
            f"UPDATE questions SET correct_option_key = 'b' WHERE id = '{q1}'",
            f"DELETE FROM question_skills WHERE question_id = '{q1}'",
            f"INSERT INTO curated_resources (id, skill_id, slug, title, url, source_type, duration_mins, difficulty) VALUES ('{uuid.uuid4()}', '{s1}', 'er', 'T', 'https://example.org', 'official_docs', 10, 1)",
            f"UPDATE curated_resources SET url = 'https://evil.example' WHERE id = '{r1}'",
            f"DELETE FROM curated_resources WHERE id = '{r1}'",
        )

        for role_name, engine in (("prepai_app", app_engine), ("prepai_platform", platform_engine)):
            with engine.connect() as conn:
                for tbl in ("skills", "skill_prerequisites", "questions", "question_skills", "curated_resources"):
                    assert conn.execute(text(f"SELECT count(*) FROM {tbl}")).scalar_one() >= 1

            for stmt in write_stmts:
                with pytest.raises(ProgrammingError, match=r"(?i)permission denied") as exc_info:
                    with engine.begin() as wconn:
                        wconn.execute(text(stmt))
                assert isinstance(exc_info.value.orig, psycopg.errors.InsufficientPrivilege), f"{role_name}: {stmt}"
    finally:
        with migrator_engine.begin() as conn:
            conn.execute(text("DELETE FROM curated_resources WHERE id = :id"), {"id": str(r1)})
            conn.execute(text("DELETE FROM questions WHERE id = :id"), {"id": str(q1)})
            conn.execute(text("DELETE FROM skills WHERE id IN (:a, :b)"), {"a": str(s1), "b": str(s2)})
        app_engine.dispose()
        platform_engine.dispose()
        migrator_engine.dispose()


def test_skill_prerequisites_db_rejects_self_loop_and_multi_hop_cycles() -> None:
    """skill_prerequisites prevents self-loops and multi-hop cycles at the PostgreSQL trigger/check layer."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    sa, sb, sc = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()

    try:
        with migrator_engine.begin() as conn:
            for sid, suffix in ((sa, "a"), (sb, "b"), (sc, "c")):
                conn.execute(
                    text(
                        "INSERT INTO skills (id, track, slug, name, pillar, difficulty) "
                        "VALUES (:id, 'data_analyst', :slug, :name, 'sql', 1)"
                    ),
                    {"id": str(sid), "slug": f"cyc-{suffix}-{sid.hex[:6]}", "name": suffix.upper()},
                )

            # A -> B (B requires A) and B -> C (C requires B)
            conn.execute(
                text("INSERT INTO skill_prerequisites (skill_id, prerequisite_skill_id) VALUES (:b, :a)"),
                {"b": str(sb), "a": str(sa)},
            )
            conn.execute(
                text("INSERT INTO skill_prerequisites (skill_id, prerequisite_skill_id) VALUES (:c, :b)"),
                {"c": str(sc), "b": str(sb)},
            )

        with pytest.raises((IntegrityError, DatabaseError)):
            with migrator_engine.begin() as conn:
                conn.execute(
                    text("INSERT INTO skill_prerequisites (skill_id, prerequisite_skill_id) VALUES (:a, :a)"),
                    {"a": str(sa)},
                )

        # Trying A requires C closes cycle C -> B -> A -> C
        with pytest.raises(DatabaseError, match=r"(?i)cycle"):
            with migrator_engine.begin() as conn:
                conn.execute(
                    text("INSERT INTO skill_prerequisites (skill_id, prerequisite_skill_id) VALUES (:a, :c)"),
                    {"a": str(sa), "c": str(sc)},
                )
    finally:
        with migrator_engine.begin() as conn:
            conn.execute(text("DELETE FROM skills WHERE id IN (:a, :b, :c)"), {"a": str(sa), "b": str(sb), "c": str(sc)})
        migrator_engine.dispose()


def test_phase2_tenant_isolation_controlled_fks_and_db_evidence_constraints() -> None:
    """Tenant tables fail closed under RLS, cross-tenant dept/batch FKs fail, and DB CHECKs enforce evidence/plan bounds."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    app_engine = create_engine(settings.database_url, future=True)

    t1, t2 = uuid.uuid4(), uuid.uuid4()
    u1, u2 = uuid.uuid4(), uuid.uuid4()
    dept1, dept2 = uuid.uuid4(), uuid.uuid4()
    batch1, batch2 = uuid.uuid4(), uuid.uuid4()
    skill_id = uuid.uuid4()
    plan_id = uuid.uuid4()

    try:
        with migrator_engine.begin() as conn:
            conn.execute(
                text("INSERT INTO skills (id, track, slug, name, pillar, difficulty) VALUES (:id, 'data_analyst', :slug, 'S', 'sql', 1)"),
                {"id": str(skill_id), "slug": f"ev-sk-{skill_id.hex[:6]}"},
            )
            for tid, uid, dept, batch, mail in (
                (t1, u1, dept1, batch1, "s1@t1.edu"),
                (t2, u2, dept2, batch2, "s2@t2.edu"),
            ):
                conn.execute(
                    text("INSERT INTO tenants (id, slug, name) VALUES (:id, :slug, :name)"),
                    {"id": str(tid), "slug": f"p2-{tid.hex[:8]}", "name": f"Uni {tid.hex[:4]}"},
                )
                set_tenant_context(conn, tid)
                conn.execute(
                    text("INSERT INTO users (id, tenant_id, email, full_name, password_hash, is_email_verified) VALUES (:id, :tid, :mail, 'Stu', :pw, true)"),
                    {"id": str(uid), "tid": str(tid), "mail": mail, "pw": hash_password("StrongStudentPass123!")},
                )
                conn.execute(
                    text("INSERT INTO memberships (id, tenant_id, user_id, role) VALUES (:id, :tid, :uid, 'student')"),
                    {"id": str(uuid.uuid4()), "tid": str(tid), "uid": str(uid)},
                )
                conn.execute(
                    text("INSERT INTO tenant_departments (id, tenant_id, code, name) VALUES (:id, :tid, 'CSE', 'Computer Science')"),
                    {"id": str(dept), "tid": str(tid)},
                )
                conn.execute(
                    text("INSERT INTO tenant_batches (id, tenant_id, code, label) VALUES (:id, :tid, '2027', 'Batch 2027')"),
                    {"id": str(batch), "tid": str(tid)},
                )

        # 1. Fail-closed RLS without context + tenant A cannot read tenant B data
        with app_engine.connect() as conn:
            for tbl in ("tenant_departments", "tenant_batches", "student_profiles", "diagnostic_attempts", "student_skill_evidence", "daily_plans"):
                assert conn.execute(text(f"SELECT count(*) FROM {tbl}")).scalar_one() == 0

        with app_engine.begin() as conn:
            set_tenant_context(conn, t1)
            conn.execute(
                text(
                    "INSERT INTO student_profiles (id, tenant_id, user_id, department_id, batch_id) "
                    "VALUES (:id, :tid, :uid, :did, :bid)"
                ),
                {"id": str(uuid.uuid4()), "tid": str(t1), "uid": str(u1), "did": str(dept1), "bid": str(batch1)},
            )

        with app_engine.connect() as conn:
            set_tenant_context(conn, t2)
            assert conn.execute(text("SELECT count(*) FROM student_profiles")).scalar_one() == 0

        # 2. Cross-tenant controlled FK blocked: t1 student cannot reference t2 department
        with pytest.raises(IntegrityError):
            with app_engine.begin() as conn:
                set_tenant_context(conn, t1)
                conn.execute(
                    text("UPDATE student_profiles SET department_id = :bad_did WHERE user_id = :uid"),
                    {"bad_did": str(dept2), "uid": str(u1)},
                )

        # 3. DB CHECK prevents baseline_diagnostic from setting Stage 2, 3, or 4
        for forbidden_stage in ("learning_completed", "assessment_verified", "practically_demonstrated"):
            with pytest.raises(IntegrityError):
                with app_engine.begin() as conn:
                    set_tenant_context(conn, t1)
                    conn.execute(
                        text(
                            "INSERT INTO student_skill_evidence (id, tenant_id, student_id, skill_id, stage, source_type) "
                            "VALUES (:id, :tid, :uid, :sid, :stage, 'baseline_diagnostic')"
                        ),
                        {"id": str(uuid.uuid4()), "tid": str(t1), "uid": str(u1), "sid": str(skill_id), "stage": forbidden_stage},
                    )

        # 4. DB CHECK forbids empty untested rows (stage IS NULL AND diagnostic_signal IS NULL)
        with pytest.raises(IntegrityError):
            with app_engine.begin() as conn:
                set_tenant_context(conn, t1)
                conn.execute(
                    text(
                        "INSERT INTO student_skill_evidence (id, tenant_id, student_id, skill_id, stage, diagnostic_signal, source_type) "
                        "VALUES (:id, :tid, :uid, :sid, NULL, NULL, 'goal_initialized')"
                    ),
                    {"id": str(uuid.uuid4()), "tid": str(t1), "uid": str(u1), "sid": str(skill_id)},
                )

        # 5. Daily plan items enforce max 4 items (item_order BETWEEN 1 AND 4)
        with app_engine.begin() as conn:
            set_tenant_context(conn, t1)
            conn.execute(
                text(
                    "INSERT INTO daily_plans (id, tenant_id, student_id, plan_date, budget_mins, total_planned_mins, content_mode) "
                    "VALUES (:id, :tid, :uid, :dt, 25, 20, 'DRAFT')"
                ),
                {"id": str(plan_id), "tid": str(t1), "uid": str(u1), "dt": date.today()},
            )
        with pytest.raises(IntegrityError):
            with app_engine.begin() as conn:
                set_tenant_context(conn, t1)
                conn.execute(
                    text(
                        "INSERT INTO daily_plan_items (id, tenant_id, plan_id, student_id, item_order, skill_id, item_type, estimated_mins, priority_score, reason_text) "
                        "VALUES (:id, :tid, :pid, :uid, 5, :sid, 'curated_lesson', 10, 1.0, 'Overflow test')"
                    ),
                    {"id": str(uuid.uuid4()), "tid": str(t1), "pid": str(plan_id), "uid": str(u1), "sid": str(skill_id)},
                )
    finally:
        with migrator_engine.begin() as conn:
            for tid in (t1, t2):
                set_tenant_context(conn, tid)
                for tbl in (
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
            conn.execute(text("DELETE FROM tenants WHERE id IN (:a, :b)"), {"a": str(t1), "b": str(t2)})
            conn.execute(text("DELETE FROM skills WHERE id = :id"), {"id": str(skill_id)})
        app_engine.dispose()
        migrator_engine.dispose()
