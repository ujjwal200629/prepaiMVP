"""Phase 2 Step 2 TDD tests: PR-reviewable DRAFT seeds, DAG cycle check, SQL answer-key verifier, and idempotent DB sync."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text

from app.core.config import get_settings
from app.domains.catalog.loader import (
    CatalogCycleError,
    SqlVerificationError,
    load_seed_bundle,
    sync_catalog_to_db,
    validate_skill_dag,
    verify_sql_question_example,
)


BACKEND_DIR = Path(__file__).resolve().parents[1]
SEED_DIR = BACKEND_DIR / "content_seeds" / "data_analyst"


def test_seed_bundle_passes_dag_validation_draft_checks_and_cycle_rejection() -> None:
    """Data Analyst seeds stay DRAFT, span 40-60 skills and 20-30 questions, validate DAG, and reject cycles."""
    bundle = load_seed_bundle(SEED_DIR)
    skills = bundle["skills"]
    questions = bundle["questions"]
    resources = bundle["resources"]

    assert 40 <= len(skills) <= 60
    assert 20 <= len(questions) <= 30
    assert len(resources) >= 20

    assert all(s["status"] == "DRAFT" for s in skills)
    assert all(q["status"] == "DRAFT" for q in questions)
    assert all(r["status"] == "DRAFT" for r in resources)

    skill_slugs = {s["slug"] for s in skills}
    for q in questions:
        assert q["source_author_note"].strip()
        assert q["explanation"].strip()
        assert any(opt["key"] == q["correct_option_key"] for opt in q["options"])
        assert q["skill_slugs"] and all(sl in skill_slugs for sl in q["skill_slugs"])

    for r in resources:
        assert r["url"].startswith("https://")
        assert r["skill_slug"] in skill_slugs

    topo_order = validate_skill_dag(skills)
    assert len(topo_order) == len(skills)

    # Inject cycle into copy -> must raise CatalogCycleError
    cyclic = [dict(s) for s in skills]
    cyclic[0]["prerequisites"] = [{"slug": cyclic[-1]["slug"], "strength": "must_have"}]
    # Ensure cyclic[-1] also depends transitively or directly on cyclic[0]
    cyclic[-1]["prerequisites"] = [{"slug": cyclic[0]["slug"], "strength": "must_have"}]
    with pytest.raises(CatalogCycleError):
        validate_skill_dag(cyclic)


def test_all_sql_question_examples_execute_and_match_answer_keys_on_sqlite_and_postgres() -> None:
    """Every SQL-dependent question executes cleanly against both SQLite and PostgreSQL and matches its answer key."""
    bundle = load_seed_bundle(SEED_DIR)
    sql_questions = [q for q in bundle["questions"] if q.get("sql_verification")]
    assert len(sql_questions) >= 6

    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    try:
        for q in sql_questions:
            opt_text = next(o["text"] for o in q["options"] if o["key"] == q["correct_option_key"])
            with migrator_engine.connect() as pg_conn:
                with pg_conn.begin():
                    verify_sql_question_example(
                        q["sql_verification"],
                        correct_option_text=opt_text,
                        pg_conn=pg_conn,
                    )

        # Negative test: corrupt expected_rows -> fails loudly
        tampered = dict(sql_questions[0]["sql_verification"])
        tampered["expected_rows"] = [["WRONG_ROW"]]
        with pytest.raises(SqlVerificationError):
            verify_sql_question_example(tampered, correct_option_text="anything")
    finally:
        migrator_engine.dispose()


def test_seed_catalog_to_db_is_idempotent_under_migrator() -> None:
    """sync_catalog_to_db loads all DRAFT catalog items idempotently without duplicates."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    try:
        s1 = sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=True)
        s2 = sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=True)
        assert s1["skills"] == s2["skills"]
        assert s1["questions"] == s2["questions"]
        assert s1["resources"] == s2["resources"]

        with migrator_engine.connect() as conn:
            assert conn.execute(text("SELECT count(*) FROM skills WHERE status = 'DRAFT'")).scalar_one() >= 40
            assert conn.execute(text("SELECT count(*) FROM questions WHERE status = 'DRAFT'")).scalar_one() >= 20
            assert conn.execute(text("SELECT count(*) FROM curated_resources WHERE status = 'DRAFT'")).scalar_one() >= 20
    finally:
        migrator_engine.dispose()
