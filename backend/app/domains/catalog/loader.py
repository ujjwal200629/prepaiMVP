"""PR-reviewable catalog loader, Kahn DAG validator, and SQLite/PostgreSQL SQL verifier."""

from __future__ import annotations

import json
import sqlite3
import uuid
from collections import defaultdict, deque
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import Connection, Engine, text


class CatalogCycleError(ValueError):
    """Raised when skill_prerequisites contains a cycle or invalid edge."""


class SqlVerificationError(AssertionError):
    """Raised when executing a SQL diagnostic example disagrees with its expected output/key."""


def deterministic_catalog_id(kind: str, slug: str) -> uuid.UUID:
    """Stable UUIDv5 for idempotent seed upserts preserving existing FKs."""
    return uuid.uuid5(uuid.NAMESPACE_DNS, f"prepai.catalog.{kind}.{slug}")


def load_seed_bundle(seed_dir: Path) -> dict[str, list[dict[str, Any]]]:
    """Load skills, diagnostic questions, Stage 2 check items, and curated resources JSON seeds."""
    skills = json.loads((seed_dir / "skills_v1.json").read_text(encoding="utf-8"))
    questions = json.loads((seed_dir / "diagnostic_questions_v1.json").read_text(encoding="utf-8"))
    resources = json.loads((seed_dir / "curated_resources_v1.json").read_text(encoding="utf-8"))
    check_path = seed_dir / "skill_check_items_v1.json"
    check_items = json.loads(check_path.read_text(encoding="utf-8")) if check_path.exists() else []
    return {
        "skills": skills,
        "questions": questions,
        "check_items": check_items,
        "resources": resources,
    }


def validate_skill_dag(skills: list[dict[str, Any]]) -> list[str]:
    """Validate uniqueness, prerequisite existence, and acyclicity via Kahn topological sort."""
    by_slug: dict[str, dict[str, Any]] = {}
    for s in skills:
        slug = s["slug"]
        if slug in by_slug:
            raise CatalogCycleError(f"Duplicate skill slug: {slug!r}")
        by_slug[slug] = s

    in_degree: dict[str, int] = {slug: 0 for slug in by_slug}
    dependents: dict[str, list[str]] = defaultdict(list)

    for s in skills:
        slug = s["slug"]
        seen_prereqs: set[str] = set()
        for prereq in s.get("prerequisites", []):
            p_slug = prereq["slug"] if isinstance(prereq, dict) else str(prereq)
            if p_slug not in by_slug:
                raise CatalogCycleError(f"Skill {slug!r} references unknown prerequisite {p_slug!r}")
            if p_slug == slug:
                raise CatalogCycleError(f"Self-loop prerequisite on skill {slug!r}")
            if p_slug in seen_prereqs:
                continue
            seen_prereqs.add(p_slug)
            dependents[p_slug].append(slug)
            in_degree[slug] += 1

    queue: deque[str] = deque(sorted(sl for sl, deg in in_degree.items() if deg == 0))
    order: list[str] = []
    while queue:
        cur = queue.popleft()
        order.append(cur)
        for dep in sorted(dependents.get(cur, [])):
            in_degree[dep] -= 1
            if in_degree[dep] == 0:
                queue.append(dep)

    if len(order) != len(by_slug):
        remaining = sorted(sl for sl, deg in in_degree.items() if deg > 0)
        raise CatalogCycleError(f"Cycle detected involving skills: {remaining}")
    return order


def _normalize_cell(val: Any) -> Any:
    if isinstance(val, Decimal):
        return int(val) if val == int(val) else round(float(val), 4)
    if isinstance(val, float):
        return int(val) if val.is_integer() else round(val, 4)
    return val


def _normalize_rows(rows: list[tuple[Any, ...] | list[Any]]) -> list[list[Any]]:
    return [[_normalize_cell(c) for c in row] for row in rows]


def verify_sql_question_example(
    sql_verif: dict[str, Any],
    *,
    correct_option_text: str,
    pg_conn: Connection | None = None,
) -> None:
    """Execute SQL schema + query on SQLite (and optional PG rollback temp schema) to verify answer key."""
    schema_sql = str(sql_verif["schema_sql"]).strip()
    query_sql = str(sql_verif["query_sql"]).strip()
    expected = _normalize_rows(sql_verif["expected_rows"])
    expected_substr = str(sql_verif.get("expected_answer_contains", "")).strip()

    # 1. SQLite in-memory verification
    with sqlite3.connect(":memory:") as sconn:
        sconn.executescript(schema_sql)
        cur = sconn.execute(query_sql)
        sqlite_rows = _normalize_rows(cur.fetchall())

    if sqlite_rows != expected:
        raise SqlVerificationError(
            f"SQLite verification mismatch: got {sqlite_rows!r}, expected {expected!r} for query {query_sql!r}"
        )

    # 2. PostgreSQL isolated savepoint verification (optional)
    if pg_conn is not None:
        temp_schema = f"_sql_verif_{uuid.uuid4().hex[:12]}"
        nested = pg_conn.begin_nested()
        try:
            pg_conn.execute(text(f"CREATE SCHEMA {temp_schema}"))
            pg_conn.execute(text(f"SET LOCAL search_path TO {temp_schema}"))
            for stmt in [s.strip() for s in schema_sql.split(";") if s.strip()]:
                pg_conn.execute(text(stmt))
            pg_rows = _normalize_rows([tuple(r) for r in pg_conn.execute(text(query_sql)).all()])
        finally:
            nested.rollback()

        if pg_rows != expected:
            raise SqlVerificationError(
                f"PostgreSQL verification mismatch: got {pg_rows!r}, expected {expected!r} for query {query_sql!r}"
            )

    if expected_substr and expected_substr.lower() not in correct_option_text.lower():
        raise SqlVerificationError(
            f"Expected answer token {expected_substr!r} missing from correct option {correct_option_text!r}"
        )


def sync_catalog_to_db(
    migrator_engine: Engine,
    *,
    seed_dir: Path,
    verify_postgres: bool = True,
) -> dict[str, int]:
    """Validate DAG + SQL answer keys, then idempotently upsert catalog seeds via prepai_migrator.

    New items always enter as DRAFT. If an APPROVED item's content (or prerequisites/tags) changes,
    PostgreSQL triggers automatically revert it to DRAFT and clear approval metadata.
    """
    bundle = load_seed_bundle(seed_dir)
    skills = bundle["skills"]
    questions = bundle["questions"]
    check_items = bundle["check_items"]
    resources = bundle["resources"]

    topo = validate_skill_dag(skills)

    diag_prompts = {q["prompt"].strip().lower() for q in questions}
    diag_slugs = {q["slug"] for q in questions}
    for chk in check_items:
        if chk["slug"] in diag_slugs or chk["prompt"].strip().lower() in diag_prompts:
            raise ValueError(
                f"Check item {chk['slug']!r} must not reuse diagnostic question slug or prompt."
            )

    # Validate SQL examples against SQLite (+ optional PG savepoint) prior to touching tables
    with migrator_engine.connect() as vconn:
        with vconn.begin():
            for q in questions:
                if q.get("sql_verification"):
                    correct_opt = next(
                        (o["text"] for o in q["options"] if o["key"] == q["correct_option_key"]),
                        "",
                    )
                    verify_sql_question_example(
                        q["sql_verification"],
                        correct_option_text=correct_opt,
                        pg_conn=vconn if verify_postgres else None,
                    )

    skill_id_by_slug = {s["slug"]: deterministic_catalog_id("skill", s["slug"]) for s in skills}
    by_slug = {s["slug"]: s for s in skills}

    with migrator_engine.begin() as conn:
        # 1. Skills in topological order (preserve existing APPROVED iff trigger sees unchanged content hash)
        for slug in topo:
            s = by_slug[slug]
            sid = skill_id_by_slug[slug]
            conn.execute(
                text(
                    """
                    INSERT INTO skills (id, track, slug, name, pillar, difficulty, is_core, estimated_mins, status, author_note)
                    VALUES (:id, :track, :slug, :name, :pillar, :diff, :core, :mins, 'DRAFT', :note)
                    ON CONFLICT (slug) DO UPDATE SET
                        track = EXCLUDED.track,
                        name = EXCLUDED.name,
                        pillar = EXCLUDED.pillar,
                        difficulty = EXCLUDED.difficulty,
                        is_core = EXCLUDED.is_core,
                        estimated_mins = EXCLUDED.estimated_mins,
                        status = CASE WHEN skills.status = 'APPROVED' THEN 'APPROVED' ELSE 'DRAFT' END,
                        author_note = EXCLUDED.author_note
                    """
                ),
                {
                    "id": str(sid),
                    "track": s.get("track", "data_analyst"),
                    "slug": slug,
                    "name": s["name"],
                    "pillar": s["pillar"],
                    "diff": int(s["difficulty"]),
                    "core": bool(s.get("is_core", False)),
                    "mins": int(s.get("estimated_mins", 20)),
                    "note": s.get("author_note", ""),
                },
            )

        # 2. Skill prerequisites (diff edges cleanly so unchanged edges keep APPROVED skills intact)
        existing_prereqs = {
            (r["skill_id"], r["prerequisite_skill_id"]): r["strength"]
            for r in conn.execute(
                text(
                    "SELECT skill_id, prerequisite_skill_id, strength "
                    "FROM skill_prerequisites WHERE skill_id = ANY(CAST(:sids AS uuid[]))"
                ),
                {"sids": [str(sid) for sid in skill_id_by_slug.values()]},
            ).mappings().all()
        }
        desired_prereqs: dict[tuple[uuid.UUID, uuid.UUID], str] = {}
        for slug in topo:
            s = by_slug[slug]
            sid = skill_id_by_slug[slug]
            for prereq in s.get("prerequisites", []):
                p_slug = prereq["slug"] if isinstance(prereq, dict) else str(prereq)
                strength = prereq.get("strength", "must_have") if isinstance(prereq, dict) else "must_have"
                desired_prereqs[(sid, skill_id_by_slug[p_slug])] = strength

        for sid, pid in set(existing_prereqs) - set(desired_prereqs):
            conn.execute(
                text("DELETE FROM skill_prerequisites WHERE skill_id = :sid AND prerequisite_skill_id = :pid"),
                {"sid": str(sid), "pid": str(pid)},
            )
        for pair, strength in desired_prereqs.items():
            if existing_prereqs.get(pair) != strength:
                sid, pid = pair
                conn.execute(
                    text(
                        "INSERT INTO skill_prerequisites (skill_id, prerequisite_skill_id, strength) "
                        "VALUES (:sid, :pid, :str) "
                        "ON CONFLICT (skill_id, prerequisite_skill_id) DO UPDATE SET strength = EXCLUDED.strength"
                    ),
                    {"sid": str(sid), "pid": str(pid), "str": strength},
                )

        # 3. Diagnostic questions + question_skills (diff tags cleanly)
        for q in questions:
            qid = deterministic_catalog_id("question", q["slug"])
            conn.execute(
                text(
                    """
                    INSERT INTO questions (
                        id, track, slug, q_type, pillar, prompt, options_json, correct_option_key,
                        difficulty, explanation, sql_verification_json, status, source_author_note
                    )
                    VALUES (
                        :id, :track, :slug, :qtype, :pillar, :prompt, CAST(:opts AS jsonb), :ans,
                        :diff, :exp, CAST(:sqlv AS jsonb), 'DRAFT', :note
                    )
                    ON CONFLICT (slug) DO UPDATE SET
                        track = EXCLUDED.track,
                        q_type = EXCLUDED.q_type,
                        pillar = EXCLUDED.pillar,
                        prompt = EXCLUDED.prompt,
                        options_json = EXCLUDED.options_json,
                        correct_option_key = EXCLUDED.correct_option_key,
                        difficulty = EXCLUDED.difficulty,
                        explanation = EXCLUDED.explanation,
                        sql_verification_json = EXCLUDED.sql_verification_json,
                        status = CASE WHEN questions.status = 'APPROVED' THEN 'APPROVED' ELSE 'DRAFT' END,
                        source_author_note = EXCLUDED.source_author_note
                    """
                ),
                {
                    "id": str(qid),
                    "track": q.get("track", "data_analyst"),
                    "slug": q["slug"],
                    "qtype": q.get("q_type", "mcq"),
                    "pillar": q["pillar"],
                    "prompt": q["prompt"],
                    "opts": json.dumps(q["options"]),
                    "ans": q["correct_option_key"],
                    "diff": int(q["difficulty"]),
                    "exp": q["explanation"],
                    "sqlv": json.dumps(q["sql_verification"]) if q.get("sql_verification") else None,
                    "note": q["source_author_note"],
                },
            )
            existing_qskills = set(
                conn.execute(
                    text("SELECT skill_id FROM question_skills WHERE question_id = :qid"),
                    {"qid": str(qid)},
                ).scalars().all()
            )
            desired_qskills = {skill_id_by_slug[s_slug] for s_slug in q["skill_slugs"]}
            for rm_sid in existing_qskills - desired_qskills:
                conn.execute(
                    text("DELETE FROM question_skills WHERE question_id = :qid AND skill_id = :sid"),
                    {"qid": str(qid), "sid": str(rm_sid)},
                )
            for add_sid in desired_qskills - existing_qskills:
                conn.execute(
                    text(
                        "INSERT INTO question_skills (question_id, skill_id, weight) "
                        "VALUES (:qid, :sid, 1.00)"
                    ),
                    {"qid": str(qid), "sid": str(add_sid)},
                )

        # 4. Separate Stage 2 skill_check_items
        for chk in check_items:
            cid = deterministic_catalog_id("check_item", chk["slug"])
            conn.execute(
                text(
                    """
                    INSERT INTO skill_check_items (
                        id, skill_id, slug, prompt, options_json, correct_option_key,
                        difficulty, explanation, status, source_author_note
                    )
                    VALUES (
                        :id, :sid, :slug, :prompt, CAST(:opts AS jsonb), :ans,
                        :diff, :exp, 'DRAFT', :note
                    )
                    ON CONFLICT (slug) DO UPDATE SET
                        skill_id = EXCLUDED.skill_id,
                        prompt = EXCLUDED.prompt,
                        options_json = EXCLUDED.options_json,
                        correct_option_key = EXCLUDED.correct_option_key,
                        difficulty = EXCLUDED.difficulty,
                        explanation = EXCLUDED.explanation,
                        status = CASE WHEN skill_check_items.status = 'APPROVED' THEN 'APPROVED' ELSE 'DRAFT' END,
                        source_author_note = EXCLUDED.source_author_note
                    """
                ),
                {
                    "id": str(cid),
                    "sid": str(skill_id_by_slug[chk["skill_slug"]]),
                    "slug": chk["slug"],
                    "prompt": chk["prompt"],
                    "opts": json.dumps(chk["options"]),
                    "ans": chk["correct_option_key"],
                    "diff": int(chk["difficulty"]),
                    "exp": chk["explanation"],
                    "note": chk["source_author_note"],
                },
            )

        # 5. Curated resources
        for r in resources:
            rid = deterministic_catalog_id("resource", r["slug"])
            conn.execute(
                text(
                    """
                    INSERT INTO curated_resources (
                        id, skill_id, slug, title, url, source_type, duration_mins, difficulty, metadata_note, status
                    )
                    VALUES (:id, :sid, :slug, :title, :url, :stype, :mins, :diff, :meta, 'DRAFT')
                    ON CONFLICT (slug) DO UPDATE SET
                        skill_id = EXCLUDED.skill_id,
                        title = EXCLUDED.title,
                        url = EXCLUDED.url,
                        source_type = EXCLUDED.source_type,
                        duration_mins = EXCLUDED.duration_mins,
                        difficulty = EXCLUDED.difficulty,
                        metadata_note = EXCLUDED.metadata_note,
                        status = CASE WHEN curated_resources.status = 'APPROVED' THEN 'APPROVED' ELSE 'DRAFT' END
                    """
                ),
                {
                    "id": str(rid),
                    "sid": str(skill_id_by_slug[r["skill_slug"]]),
                    "slug": r["slug"],
                    "title": r["title"],
                    "url": r["url"],
                    "stype": r["source_type"],
                    "mins": int(r["duration_mins"]),
                    "diff": int(r["difficulty"]),
                    "meta": r.get("metadata_note", ""),
                },
            )

    return {
        "skills": len(skills),
        "questions": len(questions),
        "check_items": len(check_items),
        "resources": len(resources),
    }
