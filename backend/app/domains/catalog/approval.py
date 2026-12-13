"""Migrator-only catalog approval helpers and readable content review pack generator."""

from __future__ import annotations

import json
import re
import uuid
from datetime import date
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, text

from app.db.session import set_tenant_context


class ApprovalPermissionError(PermissionError):
    """Raised when content approval is attempted with a non-migrator DB role."""


ITEM_TABLE_MAP: dict[str, str] = {
    "skill": "skills",
    "question": "questions",
    "check_item": "skill_check_items",
    "resource": "curated_resources",
}


def approve_catalog_items(
    migrator_engine: Engine,
    *,
    item_type: str,
    slugs: list[str],
    reviewer: str,
    review_date: date,
) -> list[dict[str, str]]:
    """Mark catalog item(s) APPROVED using prepai_migrator only, storing reviewer, date, and content SHA-256."""
    if item_type not in ITEM_TABLE_MAP:
        raise ValueError(f"Unsupported item_type {item_type!r}; choose from {sorted(ITEM_TABLE_MAP)}.")
    clean_reviewer = reviewer.strip()
    if not clean_reviewer:
        raise ValueError("Named reviewer is required for content approval.")
    clean_slugs = [s.strip() for s in slugs if s.strip()]
    if not clean_slugs:
        raise ValueError("At least one item slug is required.")

    table = ITEM_TABLE_MAP[item_type]
    approved_records: list[dict[str, str]] = []

    with migrator_engine.begin() as conn:
        current_role = conn.execute(text("SELECT current_user")).scalar_one()
        if current_role != "prepai_migrator":
            raise ApprovalPermissionError(
                f"Content approval requires DB role 'prepai_migrator' (connected as {current_role!r})."
            )

        for slug in clean_slugs:
            row = conn.execute(
                text(
                    f"SELECT id, slug, status, content_sha256 "
                    f"FROM {table} WHERE slug = :slug FOR UPDATE"
                ),
                {"slug": slug},
            ).mappings().first()
            if not row:
                raise LookupError(f"{item_type} slug {slug!r} not found in table {table}.")

            content_hash = str(row["content_sha256"])
            if len(content_hash) != 64:
                raise ValueError(f"Invalid content_sha256 on {table} slug={slug!r}: {content_hash!r}")

            conn.execute(
                text(
                    f"""
                    UPDATE {table}
                    SET status = 'APPROVED',
                        approved_by = :reviewer,
                        approved_at = :rdate,
                        approved_content_sha256 = :chash
                    WHERE id = :id
                    """
                ),
                {
                    "id": str(row["id"]),
                    "reviewer": clean_reviewer,
                    "rdate": review_date,
                    "chash": content_hash,
                },
            )
            conn.execute(
                text(
                    """
                    INSERT INTO content_approval_events (
                        id, item_type, item_id, item_slug, action, reviewer_name, reviewed_date, content_sha256
                    )
                    VALUES (:id, :itype, :iid, :slug, 'APPROVED', :rev, :rdate, :chash)
                    """
                ),
                {
                    "id": str(uuid.uuid4()),
                    "itype": item_type,
                    "iid": str(row["id"]),
                    "slug": row["slug"],
                    "rev": clean_reviewer,
                    "rdate": review_date,
                    "chash": content_hash,
                },
            )
            approved_records.append(
                {
                    "item_type": item_type,
                    "slug": str(row["slug"]),
                    "status": "APPROVED",
                    "approved_by": clean_reviewer,
                    "approved_at": review_date.isoformat(),
                    "content_sha256": content_hash,
                }
            )

    return approved_records


def sanitize_untrusted_report_text(raw: str) -> str:
    """Normalize untrusted student report text into inert single-line plain text (idempotent, never HTML)."""
    # Strip control characters and collapse whitespace/newlines into single spaces
    collapsed = re.sub(r"[\x00-\x1f\x7f]+", " ", str(raw or "")).strip()
    collapsed = re.sub(r"\s+", " ", collapsed)
    # Idempotently neutralize HTML tags (< / >) and backticks so Markdown/HTML renderers treat it strictly as plain text
    return collapsed.replace("<", "&lt;").replace(">", "&gt;").replace("`", "'")


def load_question_problem_reports_by_slug(migrator_engine: Engine) -> dict[str, list[dict[str, str]]]:
    """Load anonymized reported question issues grouped by question slug via prepai_migrator under per-tenant RLS."""
    by_slug: dict[str, list[dict[str, str]]] = {}
    with migrator_engine.begin() as conn:
        tenant_ids = [
            row[0]
            for row in conn.execute(text("SELECT id FROM tenants ORDER BY created_at ASC")).all()
        ]
        for tid in tenant_ids:
            set_tenant_context(conn, tid)
            rows_q = conn.execute(
                text(
                    """
                    SELECT q.slug, r.question_id, r.reason_code, r.short_note, r.created_at
                    FROM question_problem_reports r
                    JOIN questions q ON q.id = r.question_id
                    ORDER BY r.created_at DESC
                    """
                )
            ).mappings().all()
            for row in rows_q:
                by_slug.setdefault(str(row["slug"]), []).append(
                    {
                        "question_id": str(row["question_id"]),
                        "reason_code": str(row["reason_code"]),
                        "short_note": str(row["short_note"]),
                        "created_at": row["created_at"].isoformat(),
                    }
                )
            rows_c = conn.execute(
                text(
                    """
                    SELECT c.slug, r.check_item_id, r.reason_code, r.short_note, r.created_at
                    FROM question_problem_reports r
                    JOIN skill_check_items c ON c.id = r.check_item_id
                    ORDER BY r.created_at DESC
                    """
                )
            ).mappings().all()
            for row in rows_c:
                by_slug.setdefault(str(row["slug"]), []).append(
                    {
                        "check_item_id": str(row["check_item_id"]),
                        "reason_code": str(row["reason_code"]),
                        "short_note": str(row["short_note"]),
                        "created_at": row["created_at"].isoformat(),
                    }
                )
    return by_slug


def export_content_review_pack(
    *,
    seed_dir: Path,
    output_path: Path,
    reported_problems_by_slug: dict[str, list[dict[str, str]]] | None = None,
) -> Path:
    """Render a clean human-readable Markdown content review pack with blank Reviewer Verdict fields."""
    skills: list[dict[str, Any]] = json.loads((seed_dir / "skills_v1.json").read_text(encoding="utf-8"))
    questions: list[dict[str, Any]] = json.loads((seed_dir / "diagnostic_questions_v1.json").read_text(encoding="utf-8"))
    check_items: list[dict[str, Any]] = json.loads((seed_dir / "skill_check_items_v1.json").read_text(encoding="utf-8"))
    resources: list[dict[str, Any]] = json.loads((seed_dir / "curated_resources_v1.json").read_text(encoding="utf-8"))

    skill_name_by_slug = {s["slug"]: s["name"] for s in skills}

    lines: list[str] = [
        "# PrepAI — Data Analyst Content Review Pack (`DRAFT` Pending Approval)",
        "",
        "> **Review Policy:** Every item below ships as `DRAFT`. In production (`APP_ENV=production`), PrepAI serves `APPROVED` items only. To approve reviewed items via the migrator-only gate, run `backend/scripts/approve_content.py` with your name (`--reviewer`) and review date (`--date YYYY-MM-DD`). Any subsequent content edit automatically reverts the item back to `DRAFT`.",
        "",
        f"- **Skills:** {len(skills)}",
        f"- **Diagnostic Questions:** {len(questions)}",
        f"- **Stage 2 Skill Check Items:** {len(check_items)}",
        f"- **Curated Official Resources:** {len(resources)}",
        "",
        "---",
        "",
        "## 1. Curated Skills (`skills_v1.json`)",
        "",
    ]

    for idx, s in enumerate(skills, 1):
        prereqs = []
        for p in s.get("prerequisites", []):
            p_slug = p["slug"] if isinstance(p, dict) else str(p)
            p_str = p.get("strength", "must_have") if isinstance(p, dict) else "must_have"
            prereqs.append(f"`{p_slug}` ({p_str})")
        prereq_txt = ", ".join(prereqs) if prereqs else "_None (root skill)_"
        lines.extend(
            [
                f"### 1.{idx} {s['name']} (`{s['slug']}`)",
                f"- **Pillar:** `{s['pillar']}` | **Difficulty:** `{s['difficulty']}` | **Core:** `{s.get('is_core', False)}` | **Est. Mins:** `{s.get('estimated_mins', 20)}` | **Status:** `{s['status']}`",
                f"- **Prerequisites:** {prereq_txt}",
                f"- **Author Note:** {s.get('author_note', '')}",
                "- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________",
                "",
            ]
        )

    lines.extend(["---", "", "## 2. Baseline Diagnostic Questions (`diagnostic_questions_v1.json`)", ""])
    for idx, q in enumerate(questions, 1):
        opts = "\n".join(
            f"  - `{o['key']})` {o['text']}" + (" **(CORRECT)**" if o["key"] == q["correct_option_key"] else "")
            for o in q["options"]
        )
        tagged = ", ".join(f"`{sl}`" for sl in q["skill_slugs"])
        sql_note = "_SQLite + PostgreSQL verified SQL example included_" if q.get("sql_verification") else "_Conceptual / analytical MCQ_"
        reports_for_q = (reported_problems_by_slug or {}).get(q["slug"], [])
        report_lines = []
        if reports_for_q:
            report_lines.append("- **Student Problem Reports:**")
            for rep in reports_for_q:
                safe_note = sanitize_untrusted_report_text(rep.get("short_note", ""))
                note_part = f" | note: {safe_note}" if safe_note else ""
                report_lines.append(
                    f"  - question `{rep['question_id']}` | `{rep['reason_code']}` | `{rep['created_at']}`{note_part}"
                )
        lines.extend(
            [
                f"### 2.{idx} `{q['slug']}` (Pillar: `{q['pillar']}` | Difficulty: `{q['difficulty']}` | Status: `{q['status']}`)",
                f"- **Tagged Skills:** {tagged}",
                f"- **Verification:** {sql_note}",
                f"- **Prompt:** {q['prompt']}",
                "- **Options:**",
                opts,
                f"- **Correct Answer:** `{q['correct_option_key']}`",
                f"- **Explanation:** {q['explanation']}",
                f"- **Source / Author Note:** {q['source_author_note']}",
                *report_lines,
                "- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________",
                "",
            ]
        )

    lines.extend(["---", "", "## 3. Stage 2 Comprehension Check Items (`skill_check_items_v1.json`)", ""])
    for idx, c in enumerate(check_items, 1):
        opts = "\n".join(
            f"  - `{o['key']})` {o['text']}" + (" **(CORRECT)**" if o["key"] == c["correct_option_key"] else "")
            for o in c["options"]
        )
        reports_for_c = (reported_problems_by_slug or {}).get(c["slug"], [])
        c_report_lines = []
        if reports_for_c:
            c_report_lines.append("- **Student Problem Reports:**")
            for rep in reports_for_c:
                safe_note = sanitize_untrusted_report_text(rep.get("short_note", ""))
                note_part = f" | note: {safe_note}" if safe_note else ""
                c_report_lines.append(
                    f"  - check_item `{rep['check_item_id']}` | `{rep['reason_code']}` | `{rep['created_at']}`{note_part}"
                )
        lines.extend(
            [
                f"### 3.{idx} `{c['slug']}` (Skill: `{c['skill_slug']}` — {skill_name_by_slug.get(c['skill_slug'], '')} | Difficulty: `{c['difficulty']}` | Status: `{c['status']}`)",
                f"- **Prompt:** {c['prompt']}",
                "- **Options:**",
                opts,
                f"- **Correct Answer:** `{c['correct_option_key']}`",
                f"- **Explanation:** {c['explanation']}",
                f"- **Source / Author Note:** {c['source_author_note']}",
                *c_report_lines,
                "- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________",
                "",
            ]
        )

    lines.extend(
        [
            "---",
            "",
            "## 4. Curated Official Resources (`curated_resources_v1.json`)",
            "",
            "| # | Slug | Title | URL | Skill | Level | Duration | Status | Reviewer Verdict |",
            "| :---: | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |",
        ]
    )
    for idx, r in enumerate(resources, 1):
        lines.append(
            f"| {idx} | `{r['slug']}` | {r['title']} | {r['url']} | `{r['skill_slug']}` | L{r['difficulty']} | {r['duration_mins']}m | `{r['status']}` | |"
        )
    lines.append("")
    for idx, r in enumerate(resources, 1):
        lines.extend(
            [
                f"### 4.{idx} {r['title']} (`{r['slug']}`)",
                f"- **Skill:** `{r['skill_slug']}` ({skill_name_by_slug.get(r['skill_slug'], '')}) | **Level:** `L{r['difficulty']}` | **Duration:** `{r['duration_mins']}m` | **Source Type:** `{r['source_type']}` | **Status:** `{r['status']}`",
                f"- **URL:** {r['url']}",
                f"- **Metadata Note:** {r.get('metadata_note', '')}",
                "- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________",
                "",
            ]
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path
