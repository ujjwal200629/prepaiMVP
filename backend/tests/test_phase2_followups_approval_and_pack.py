"""Phase 2 follow-up TDD tests: 0007 migration, Stage 2 check-item bank, migrator-only approval & auto-revert, and review pack."""

from __future__ import annotations

import json
import uuid
from datetime import date
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError, ProgrammingError

from app.core.config import get_settings
from app.db.rls import find_unsafe_security_definer_functions, find_unprotected_tenant_tables
from app.domains.catalog.approval import (
    ApprovalPermissionError,
    approve_catalog_items,
    export_content_review_pack,
)
from app.domains.catalog.loader import sync_catalog_to_db
from scripts.manual_walkthrough_phase2 import ensure_development_env


BACKEND_DIR = Path(__file__).resolve().parents[1]
SEED_DIR = BACKEND_DIR / "content_seeds" / "data_analyst"


def test_0007_migration_up_down_up_and_rls_security_definer_meta_checks() -> None:
    """0007 upgrades/downgrades cleanly and maintains 100% RLS and SECURITY DEFINER coverage."""
    settings = get_settings()
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", settings.migration_database_url)

    command.upgrade(cfg, "head")
    command.downgrade(cfg, "0006_phase2_learning_core")
    command.upgrade(cfg, "head")

    migrator_engine = create_engine(settings.migration_database_url, future=True)
    try:
        with migrator_engine.connect() as conn:
            assert find_unprotected_tenant_tables(conn) == []
            assert find_unsafe_security_definer_functions(conn) == []
    finally:
        migrator_engine.dispose()


def test_skill_check_items_and_approval_events_read_only_for_app_and_platform() -> None:
    """prepai_app and prepai_platform have SELECT only on skill_check_items and content_approval_events."""
    settings = get_settings()
    app_engine = create_engine(settings.database_url, future=True)
    platform_engine = create_engine(settings.platform_database_url, future=True)

    stmts = (
        f"INSERT INTO skill_check_items (id, skill_id, slug, prompt, options_json, correct_option_key, difficulty, explanation, source_author_note) "
        f"VALUES ('{uuid.uuid4()}', '{uuid.uuid4()}', 'bad-chk', 'P', CAST('[]' AS jsonb), 'a', 1, 'E', 'N')",
        "UPDATE skill_check_items SET status = 'APPROVED'",
        "DELETE FROM skill_check_items",
        f"INSERT INTO content_approval_events (id, item_type, item_id, item_slug, action, content_sha256) "
        f"VALUES ('{uuid.uuid4()}', 'skill', '{uuid.uuid4()}', 'x', 'APPROVED', 'a')",
    )
    try:
        for eng in (app_engine, platform_engine):
            for sql in stmts:
                with pytest.raises(ProgrammingError):
                    with eng.begin() as conn:
                        conn.execute(text(sql))
    finally:
        app_engine.dispose()
        platform_engine.dispose()


def test_skill_check_bank_covers_all_48_skills_as_draft_and_never_reuses_diagnostic_questions() -> None:
    """Every skill has >=2 DRAFT check items and zero prompt/slug overlap with diagnostic_questions_v1.json."""
    skills = json.loads((SEED_DIR / "skills_v1.json").read_text(encoding="utf-8"))
    diag_qs = json.loads((SEED_DIR / "diagnostic_questions_v1.json").read_text(encoding="utf-8"))
    check_items = json.loads((SEED_DIR / "skill_check_items_v1.json").read_text(encoding="utf-8"))

    assert len(skills) == 48
    by_skill: dict[str, int] = {s["slug"]: 0 for s in skills}
    diag_prompts = {q["prompt"].strip().lower() for q in diag_qs}
    diag_slugs = {q["slug"] for q in diag_qs}

    for item in check_items:
        assert item["status"] == "DRAFT"
        assert item["skill_slug"] in by_skill
        assert item["slug"] not in diag_slugs
        assert item["prompt"].strip().lower() not in diag_prompts
        assert len(item["options"]) == 4
        assert item["correct_option_key"] in {o["key"] for o in item["options"]}
        assert item["explanation"]
        by_skill[item["skill_slug"]] += 1

    assert all(cnt >= 2 for cnt in by_skill.values())


def test_migrator_only_content_approval_stores_hash_and_auto_reverts_on_content_change(tmp_path: Path) -> None:
    """Only prepai_migrator with reviewer+date can set APPROVED; changing content automatically reverts to DRAFT."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    app_engine = create_engine(settings.database_url, future=True)
    sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)

    try:
        # 1. Raw SQL UPDATE to APPROVED without reviewer/date/hash is rejected by CHECK constraint
        with pytest.raises(IntegrityError):
            with migrator_engine.begin() as conn:
                conn.execute(text("UPDATE questions SET status = 'APPROVED' WHERE slug = 'q_sql_where_and_or'"))

        # 2. Non-migrator engine rejected
        with pytest.raises(ApprovalPermissionError):
            approve_catalog_items(
                app_engine,
                item_type="question",
                slugs=["q_sql_where_and_or"],
                reviewer="Ujjwal Dwivedi",
                review_date=date(2026, 12, 12),
            )

        # 3. Blank reviewer rejected
        with pytest.raises(ValueError):
            approve_catalog_items(
                migrator_engine,
                item_type="question",
                slugs=["q_sql_where_and_or"],
                reviewer="   ",
                review_date=date(2026, 12, 12),
            )

        # 4. Proper migrator approval succeeds and stores reviewer, date, and SHA-256 hash
        res = approve_catalog_items(
            migrator_engine,
            item_type="question",
            slugs=["q_sql_where_and_or"],
            reviewer="Ujjwal Dwivedi",
            review_date=date(2026, 12, 12),
        )
        assert len(res) == 1
        stored_hash = res[0]["content_sha256"]
        assert len(stored_hash) == 64

        with migrator_engine.connect() as conn:
            row = conn.execute(
                text(
                    "SELECT status, approved_by, approved_at, content_sha256, approved_content_sha256 "
                    "FROM questions WHERE slug = 'q_sql_where_and_or'"
                )
            ).mappings().one()
            assert row["status"] == "APPROVED"
            assert row["approved_by"] == "Ujjwal Dwivedi"
            assert row["approved_at"] == date(2026, 12, 12)
            assert row["content_sha256"] == row["approved_content_sha256"] == stored_hash

        # 5. Re-running unchanged sync preserves APPROVED (no hash mismatch)
        sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)
        with migrator_engine.connect() as conn:
            assert (
                conn.execute(text("SELECT status FROM questions WHERE slug = 'q_sql_where_and_or'")).scalar_one()
                == "APPROVED"
            )

        # 6. Direct content edit triggers AUTOMATIC revert to DRAFT and clears approval fields
        with migrator_engine.begin() as conn:
            conn.execute(
                text("UPDATE questions SET explanation = 'Modified explanation text' WHERE slug = 'q_sql_where_and_or'")
            )
            reverted = conn.execute(
                text(
                    "SELECT status, approved_by, approved_at, content_sha256, approved_content_sha256 "
                    "FROM questions WHERE slug = 'q_sql_where_and_or'"
                )
            ).mappings().one()
            assert reverted["status"] == "DRAFT"
            assert reverted["approved_by"] is None
            assert reverted["approved_at"] is None
            assert reverted["approved_content_sha256"] is None
            assert reverted["content_sha256"] != stored_hash

        # Restore original prompt/explanation via sync
        sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)

        # 7. Also verify sync_catalog_to_db auto-reverts an APPROVED item if seed copy content changes
        approve_catalog_items(
            migrator_engine,
            item_type="check_item",
            slugs=["chk_sql_select_where_1"],
            reviewer="Ujjwal Dwivedi",
            review_date=date(2026, 12, 12),
        )
        # Copy seed dir to tmp_path and alter chk_sql_select_where_1 prompt
        tmp_seed = tmp_path / "seed"
        tmp_seed.mkdir()
        for fname in ("skills_v1.json", "diagnostic_questions_v1.json", "curated_resources_v1.json", "skill_check_items_v1.json"):
            data = json.loads((SEED_DIR / fname).read_text(encoding="utf-8"))
            if fname == "skill_check_items_v1.json":
                for item in data:
                    if item["slug"] == "chk_sql_select_where_1":
                        item["prompt"] = item["prompt"] + " (revised)"
                        item["status"] = "APPROVED"  # even if JSON tries to leave APPROVED, content change reverts!
            (tmp_seed / fname).write_text(json.dumps(data), encoding="utf-8")

        sync_catalog_to_db(migrator_engine, seed_dir=tmp_seed, verify_postgres=False)
        with migrator_engine.connect() as conn:
            chk_row = conn.execute(
                text("SELECT status, approved_by, approved_content_sha256 FROM skill_check_items WHERE slug = 'chk_sql_select_where_1'")
            ).mappings().one()
            assert chk_row["status"] == "DRAFT"
            assert chk_row["approved_by"] is None
            assert chk_row["approved_content_sha256"] is None
    finally:
        # Leave catalog clean and back at DRAFT
        sync_catalog_to_db(migrator_engine, seed_dir=SEED_DIR, verify_postgres=False)
        with migrator_engine.begin() as conn:
            conn.execute(
                text(
                    "UPDATE skill_check_items SET status = 'DRAFT', approved_by = NULL, approved_at = NULL, approved_content_sha256 = NULL "
                    "WHERE slug = 'chk_sql_select_where_1'"
                )
            )
            conn.execute(
                text(
                    "UPDATE questions SET status = 'DRAFT', approved_by = NULL, approved_at = NULL, approved_content_sha256 = NULL "
                    "WHERE slug = 'q_sql_where_and_or'"
                )
            )
        migrator_engine.dispose()
        app_engine.dispose()


def test_review_pack_export_includes_all_sections_and_blank_verdict(tmp_path: Path) -> None:
    """Content review pack renders skills, diagnostic questions, check items, resources, and blank verdict slots."""
    out = tmp_path / "PACK.md"
    export_content_review_pack(seed_dir=SEED_DIR, output_path=out)
    text_out = out.read_text(encoding="utf-8")
    assert "Data Analyst Content Review Pack" in text_out
    assert "Reviewer Verdict" in text_out
    assert "q_sql_where_and_or" in text_out
    assert "chk_sql_select_where_1" in text_out
    assert "sql_select_where" in text_out
    assert "res_sql_select_where" in text_out


def test_manual_walkthrough_phase2_refuses_non_development_env() -> None:
    """Phase 2 walkthrough refuses staging or production environments."""
    settings = get_settings()
    with pytest.raises(SystemExit):
        ensure_development_env(settings.model_copy(update={"app_env": "production"}))
    with pytest.raises(SystemExit):
        ensure_development_env(settings.model_copy(update={"app_env": "staging"}))
