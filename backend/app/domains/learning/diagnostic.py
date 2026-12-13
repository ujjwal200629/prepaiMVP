"""Baseline diagnostic lifecycle: randomized option order, save/resume, 14-day cooldown, grader, and Stage 2 check."""

from __future__ import annotations

import json
import random
import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import Connection, text

from app.core.config import Settings
from app.db.session import set_tenant_context
from app.domains.auth.service import _insert_audit_log
from app.domains.learning.content_policy import resolve_content_policy


STAGE_RANK: dict[str | None, int] = {
    None: 0,
    "self_reported": 1,
    "learning_completed": 2,
    "assessment_verified": 3,
    "practically_demonstrated": 4,
}


class ContentUnavailableError(Exception):
    """Raised when zero eligible questions match the environment content status policy."""

    code = "CONTENT_UNAVAILABLE"


class RetakeCooldownError(Exception):
    """Raised when a student attempts a baseline retake within the 14-day cooldown window."""

    code = "RETAKE_COOLDOWN_ACTIVE"

    def __init__(self, *, next_eligible_at: datetime, retry_after_seconds: int) -> None:
        self.next_eligible_at = next_eligible_at
        self.retry_after_seconds = retry_after_seconds
        super().__init__(
            f"Baseline diagnostic retake is allowed every 14 days (next eligible: {next_eligible_at.isoformat()})."
        )


class AttemptNotFoundError(Exception):
    """Raised when a diagnostic attempt does not exist for this student/tenant."""

    code = "ATTEMPT_NOT_FOUND"


class AttemptAlreadySubmittedError(Exception):
    """Raised when mutating or re-submitting an already submitted attempt."""

    code = "ATTEMPT_ALREADY_SUBMITTED"


class LearningCheckCooldownError(Exception):
    """Raised when Stage 2 comprehension check attempts exceed the limit within the short retry cooldown."""

    code = "LEARNING_CHECK_COOLDOWN_ACTIVE"

    def __init__(
        self,
        *,
        next_eligible_at: datetime,
        retry_after_seconds: int,
        attempts_used: int,
        max_attempts: int,
    ) -> None:
        self.next_eligible_at = next_eligible_at
        self.retry_after_seconds = retry_after_seconds
        self.attempts_used = attempts_used
        self.max_attempts = max_attempts
        super().__init__(
            f"Stage 2 short check limit ({max_attempts} failed attempts) reached; "
            f"review this skill's resources before retrying after {next_eligible_at.isoformat()}."
        )


def _compute_pillar_band(*, items_tested: int, score_pct: float) -> str:
    if items_tested < 3:
        return "insufficient_items"
    if score_pct >= 75.0:
        return "strong_baseline"
    if score_pct >= 40.0:
        return "developing"
    return "needs_foundation"


def _compute_signal(score_pct: float) -> str:
    if score_pct >= 75.0:
        return "strong"
    if score_pct >= 40.0:
        return "developing"
    return "needs_foundation"


def _serialize_questions_for_attempt(
    conn: Connection,
    *,
    question_order_json: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Load attempt questions strictly omitting correct_option_key and explanation."""
    if not question_order_json:
        return []
    q_ids = [str(item["question_id"]) for item in question_order_json]
    rows = conn.execute(
        text(
            """
            SELECT id, slug, pillar, q_type, difficulty, prompt, options_json, status
            FROM questions
            WHERE id = ANY(CAST(:qids AS uuid[]))
            """
        ),
        {"qids": q_ids},
    ).mappings().all()
    by_id = {str(r["id"]): r for r in rows}

    serialized: list[dict[str, Any]] = []
    for entry in question_order_json:
        qid = str(entry["question_id"])
        row = by_id.get(qid)
        if not row:
            continue
        opt_map = {o["key"]: o["text"] for o in row["options_json"]}
        ordered_opts = [
            {"key": k, "text": opt_map[k]}
            for k in entry["option_order"]
            if k in opt_map
        ]
        serialized.append(
            {
                "question_id": qid,
                "slug": row["slug"],
                "pillar": row["pillar"],
                "q_type": row["q_type"],
                "difficulty": row["difficulty"],
                "status": row["status"],
                "prompt": row["prompt"],
                "options": ordered_opts,
            }
        )
    return serialized


def start_or_resume_diagnostic(
    conn: Connection,
    *,
    settings: Settings,
    tenant_id: uuid.UUID,
    student_id: uuid.UUID,
    track: str = "data_analyst",
) -> dict[str, Any]:
    """Resume active in_progress attempt or start a fresh randomized baseline diagnostic."""
    set_tenant_context(conn, tenant_id)
    policy = resolve_content_policy(settings)

    active = conn.execute(
        text(
            """
            SELECT id, status, question_order_json, draft_answers_json, current_question_index, content_mode, started_at, last_saved_at
            FROM diagnostic_attempts
            WHERE student_id = :uid AND track = :track AND status = 'in_progress'
            LIMIT 1
            """
        ),
        {"uid": str(student_id), "track": track},
    ).mappings().first()

    if active:
        order_list = list(active["question_order_json"])
        max_idx = max(0, len(order_list) - 1)
        cur_idx = min(max(0, int(active["current_question_index"] or 0)), max_idx)
        return {
            "attempt_id": str(active["id"]),
            "status": active["status"],
            "track": track,
            "resumed": True,
            "draft_content_banner": policy.draft_content_banner or active["content_mode"] == "DRAFT",
            "started_at": active["started_at"].isoformat(),
            "last_saved_at": active["last_saved_at"].isoformat(),
            "current_question_index": cur_idx,
            "draft_answers": dict(active["draft_answers_json"] or {}),
            "questions": _serialize_questions_for_attempt(conn, question_order_json=order_list),
        }

    # Check 14-day retake limit
    last_submitted = conn.execute(
        text(
            """
            SELECT submitted_at
            FROM diagnostic_attempts
            WHERE student_id = :uid AND track = :track AND status = 'submitted' AND submitted_at IS NOT NULL
            ORDER BY submitted_at DESC
            LIMIT 1
            """
        ),
        {"uid": str(student_id), "track": track},
    ).scalar_one_or_none()

    now = datetime.now(timezone.utc)
    cooldown_delta = timedelta(days=settings.diagnostic_retake_cooldown_days)
    if last_submitted is not None and (last_submitted + cooldown_delta) > now:
        next_at = last_submitted + cooldown_delta
        retry_secs = max(1, int((next_at - now).total_seconds()))
        raise RetakeCooldownError(next_eligible_at=next_at, retry_after_seconds=retry_secs)

    # Fetch eligible questions filtered strictly by content status policy
    q_rows = conn.execute(
        text(
            """
            SELECT id, options_json
            FROM questions
            WHERE track = :track
              AND status = ANY(CAST(:statuses AS text[]))
            ORDER BY pillar ASC, difficulty ASC, slug ASC
            """
        ),
        {"track": track, "statuses": list(policy.allowed_statuses)},
    ).mappings().all()

    if not q_rows:
        raise ContentUnavailableError("No diagnostic questions are available for the active content policy.")

    rng = random.SystemRandom()
    order_spec: list[dict[str, Any]] = []
    for row in q_rows:
        keys = [str(o["key"]) for o in row["options_json"]]
        # Guarantee randomized shuffle (never leak author index pattern cleanly)
        if len(keys) > 1:
            shuffled = list(keys)
            rng.shuffle(shuffled)
            if shuffled == keys:
                shuffled = keys[1:] + keys[:1]
        else:
            shuffled = keys
        order_spec.append({"question_id": str(row["id"]), "option_order": shuffled})

    attempt_id = uuid.uuid4()
    row = conn.execute(
        text(
            """
            INSERT INTO diagnostic_attempts (
                id, tenant_id, student_id, track, status, question_order_json, draft_answers_json, content_mode
            )
            VALUES (
                :id, :tid, :uid, :track, 'in_progress', CAST(:qorder AS jsonb), CAST('{}' AS jsonb), :cmode
            )
            RETURNING started_at, last_saved_at
            """
        ),
        {
            "id": str(attempt_id),
            "tid": str(tenant_id),
            "uid": str(student_id),
            "track": track,
            "qorder": json.dumps(order_spec),
            "cmode": policy.content_mode,
        },
    ).mappings().one()

    _insert_audit_log(
        conn,
        tenant_id=tenant_id,
        actor_id=student_id,
        actor_role="student",
        action="diagnostic_started",
        reason="baseline_attempt_created",
        target_type="diagnostic_attempt",
        target_id=attempt_id,
        metadata={"question_count": len(order_spec), "content_mode": policy.content_mode},
    )

    return {
        "attempt_id": str(attempt_id),
        "status": "in_progress",
        "track": track,
        "resumed": False,
        "draft_content_banner": policy.draft_content_banner,
        "started_at": row["started_at"].isoformat(),
        "last_saved_at": row["last_saved_at"].isoformat(),
        "current_question_index": 0,
        "draft_answers": {},
        "questions": _serialize_questions_for_attempt(conn, question_order_json=order_spec),
    }


def _build_submitted_result_payload(
    conn: Connection,
    *,
    attempt: Any,
    already_submitted: bool,
) -> dict[str, Any]:
    """Build deterministic post-submit diagnostic review payload (never callable while in_progress)."""
    order_spec = list(attempt["question_order_json"])
    q_ids = [str(item["question_id"]) for item in order_spec]
    q_rows = conn.execute(
        text(
            """
            SELECT id, slug, pillar, prompt, options_json, correct_option_key, explanation
            FROM questions
            WHERE id = ANY(CAST(:qids AS uuid[]))
            """
        ),
        {"qids": q_ids},
    ).mappings().all()
    q_by_id = {str(r["id"]): r for r in q_rows}

    ans_rows = conn.execute(
        text(
            """
            SELECT question_id, selected_option_key, is_correct
            FROM attempt_answers
            WHERE attempt_id = :aid
            """
        ),
        {"aid": str(attempt["id"])},
    ).mappings().all()
    ans_by_qid = {str(r["question_id"]): r for r in ans_rows}

    item_feedback: list[dict[str, Any]] = []
    total_correct = 0
    for item in order_spec:
        qid = str(item["question_id"])
        q = q_by_id.get(qid)
        if not q:
            continue
        ans = ans_by_qid.get(qid)
        selected = str(ans["selected_option_key"]) if ans else ""
        is_corr = bool(ans["is_correct"]) if ans else False
        if is_corr:
            total_correct += 1
        opt_map = {o["key"]: o["text"] for o in q["options_json"]}
        ordered_opts = [
            {"key": k, "text": opt_map[k]}
            for k in item["option_order"]
            if k in opt_map
        ]
        item_feedback.append(
            {
                "question_id": qid,
                "slug": q["slug"],
                "pillar": q["pillar"],
                "prompt": q["prompt"],
                "options": ordered_opts,
                "selected_option_key": selected,
                "correct_option_key": q["correct_option_key"],
                "is_correct": is_corr,
                "explanation": q["explanation"],
            }
        )

    return {
        "attempt_id": str(attempt["id"]),
        "status": "submitted",
        "track": attempt["track"],
        "is_provisional": True,
        "already_submitted": already_submitted,
        "draft_content_banner": attempt["content_mode"] == "DRAFT",
        "overall_score_pct": float(attempt["overall_score_pct"] or 0.0),
        "items_correct": total_correct,
        "items_total": len(order_spec),
        "pillar_results": list(attempt["pillar_scores_json"] or []),
        "item_feedback": item_feedback,
        "submitted_at": attempt["submitted_at"].isoformat() if attempt["submitted_at"] else None,
    }


def get_diagnostic_attempt_view(
    conn: Connection,
    *,
    tenant_id: uuid.UUID,
    student_id: uuid.UUID,
    attempt_id: uuid.UUID,
) -> dict[str, Any]:
    """Fetch a student's attempt without exposing correct_option_key/explanation while in_progress."""
    set_tenant_context(conn, tenant_id)
    attempt = conn.execute(
        text(
            """
            SELECT id, track, status, question_order_json, draft_answers_json, current_question_index,
                   overall_score_pct, pillar_scores_json, content_mode, started_at, last_saved_at, submitted_at
            FROM diagnostic_attempts
            WHERE id = :aid AND student_id = :uid
            """
        ),
        {"aid": str(attempt_id), "uid": str(student_id)},
    ).mappings().first()
    if not attempt:
        raise AttemptNotFoundError("Diagnostic attempt not found.")

    if attempt["status"] == "submitted":
        return _build_submitted_result_payload(conn, attempt=attempt, already_submitted=True)

    order_list = list(attempt["question_order_json"])
    max_idx = max(0, len(order_list) - 1)
    cur_idx = min(max(0, int(attempt["current_question_index"] or 0)), max_idx)
    return {
        "attempt_id": str(attempt["id"]),
        "track": attempt["track"],
        "status": attempt["status"],
        "draft_content_banner": attempt["content_mode"] == "DRAFT",
        "started_at": attempt["started_at"].isoformat(),
        "last_saved_at": attempt["last_saved_at"].isoformat(),
        "submitted_at": None,
        "current_question_index": cur_idx,
        "draft_answers": dict(attempt["draft_answers_json"] or {}),
        "questions": _serialize_questions_for_attempt(conn, question_order_json=order_list),
    }


def save_diagnostic_draft(
    conn: Connection,
    *,
    tenant_id: uuid.UUID,
    student_id: uuid.UUID,
    attempt_id: uuid.UUID,
    answers: dict[str, str],
    current_question_index: int | None = None,
) -> dict[str, Any]:
    """Persist partial in-progress answers and active question cursor without grading or revealing keys."""
    set_tenant_context(conn, tenant_id)
    attempt = conn.execute(
        text(
            """
            SELECT id, status, question_order_json, draft_answers_json, current_question_index
            FROM diagnostic_attempts
            WHERE id = :aid AND student_id = :uid
            FOR UPDATE
            """
        ),
        {"aid": str(attempt_id), "uid": str(student_id)},
    ).mappings().first()

    if not attempt:
        raise AttemptNotFoundError("Diagnostic attempt not found.")
    if attempt["status"] != "in_progress":
        raise AttemptAlreadySubmittedError("Attempt has already been submitted.")

    order_list = list(attempt["question_order_json"])
    allowed_options = {
        str(e["question_id"]): set(e["option_order"]) for e in order_list
    }
    merged = dict(attempt["draft_answers_json"] or {})
    for qid, choice in answers.items():
        if qid in allowed_options and choice in allowed_options[qid]:
            merged[qid] = choice

    max_idx = max(0, len(order_list) - 1)
    if current_question_index is not None:
        next_idx = min(max(0, int(current_question_index)), max_idx)
    else:
        next_idx = min(max(0, int(attempt["current_question_index"] or 0)), max_idx)

    now = datetime.now(timezone.utc)
    conn.execute(
        text(
            """
            UPDATE diagnostic_attempts
            SET draft_answers_json = CAST(:draft AS jsonb),
                current_question_index = :cidx,
                last_saved_at = :now
            WHERE id = :aid
            """
        ),
        {"draft": json.dumps(merged), "cidx": next_idx, "now": now, "aid": str(attempt_id)},
    )
    return {
        "attempt_id": str(attempt_id),
        "status": "in_progress",
        "current_question_index": next_idx,
        "draft_answers": merged,
        "last_saved_at": now.isoformat(),
    }


def submit_diagnostic_attempt(
    conn: Connection,
    *,
    settings: Settings,
    tenant_id: uuid.UUID,
    student_id: uuid.UUID,
    attempt_id: uuid.UUID,
    answers: dict[str, str],
) -> dict[str, Any]:
    """Grade baseline diagnostic idempotently, writing pillar diagnostics & min-3 skill signals (never Stage 2-4)."""
    del settings  # Attempt already locked content_mode at creation
    set_tenant_context(conn, tenant_id)

    attempt = conn.execute(
        text(
            """
            SELECT id, track, status, question_order_json, draft_answers_json, overall_score_pct,
                   pillar_scores_json, content_mode, submitted_at
            FROM diagnostic_attempts
            WHERE id = :aid AND student_id = :uid
            FOR UPDATE
            """
        ),
        {"aid": str(attempt_id), "uid": str(student_id)},
    ).mappings().first()

    if not attempt:
        raise AttemptNotFoundError("Diagnostic attempt not found.")
    if attempt["status"] == "submitted":
        # Strictly idempotent: double submission returns existing graded results with zero duplicate writes
        return _build_submitted_result_payload(conn, attempt=attempt, already_submitted=True)
    if attempt["status"] != "in_progress":
        raise AttemptAlreadySubmittedError("Attempt cannot be submitted.")

    merged_answers = dict(attempt["draft_answers_json"] or {})
    # Submitted answers explicitly win over saved draft answers when keys overlap;
    # non-empty submitted values overwrite prior draft choices while omitted items retain saved drafts.
    for qid_key, val_key in answers.items():
        if val_key:
            merged_answers[str(qid_key)] = str(val_key)

    order_spec = list(attempt["question_order_json"])
    q_ids = [str(item["question_id"]) for item in order_spec]

    q_rows = conn.execute(
        text(
            """
            SELECT id, slug, pillar, prompt, options_json, correct_option_key, explanation
            FROM questions
            WHERE id = ANY(CAST(:qids AS uuid[]))
            """
        ),
        {"qids": q_ids},
    ).mappings().all()
    q_by_id = {str(r["id"]): r for r in q_rows}

    qs_rows = conn.execute(
        text(
            """
            SELECT question_id, skill_id
            FROM question_skills
            WHERE question_id = ANY(CAST(:qids AS uuid[]))
            """
        ),
        {"qids": q_ids},
    ).mappings().all()
    skills_for_question: dict[str, list[uuid.UUID]] = {}
    for row in qs_rows:
        skills_for_question.setdefault(str(row["question_id"]), []).append(row["skill_id"])

    now = datetime.now(timezone.utc)
    pillar_totals: dict[str, list[int]] = {}  # pillar -> [correct, tested]
    skill_totals: dict[uuid.UUID, list[int]] = {}  # skill_id -> [correct, tested]
    item_feedback: list[dict[str, Any]] = []
    total_correct = 0

    for item in order_spec:
        qid = str(item["question_id"])
        q = q_by_id[qid]
        selected = merged_answers.get(qid, "")
        is_correct = bool(selected) and selected == q["correct_option_key"]
        if is_correct:
            total_correct += 1

        p_bucket = pillar_totals.setdefault(q["pillar"], [0, 0])
        p_bucket[1] += 1
        if is_correct:
            p_bucket[0] += 1

        for sid in skills_for_question.get(qid, []):
            s_bucket = skill_totals.setdefault(sid, [0, 0])
            s_bucket[1] += 1
            if is_correct:
                s_bucket[0] += 1

        conn.execute(
            text(
                """
                INSERT INTO attempt_answers (
                    id, tenant_id, attempt_id, student_id, question_id, selected_option_key, is_correct, answered_at
                )
                VALUES (:id, :tid, :aid, :uid, :qid, :sel, :ok, :now)
                """
            ),
            {
                "id": str(uuid.uuid4()),
                "tid": str(tenant_id),
                "aid": str(attempt_id),
                "uid": str(student_id),
                "qid": qid,
                "sel": selected,
                "ok": is_correct,
                "now": now,
            },
        )
        opt_map = {o["key"]: o["text"] for o in q["options_json"]}
        ordered_opts = [
            {"key": k, "text": opt_map[k]}
            for k in item["option_order"]
            if k in opt_map
        ]
        item_feedback.append(
            {
                "question_id": qid,
                "slug": q["slug"],
                "pillar": q["pillar"],
                "prompt": q["prompt"],
                "options": ordered_opts,
                "selected_option_key": selected,
                "correct_option_key": q["correct_option_key"],
                "is_correct": is_correct,
                "explanation": q["explanation"],
            }
        )

    total_items = len(order_spec)
    overall_pct = round((total_correct * 100.0) / total_items, 2) if total_items else 0.0

    # 1. Store provisional pillar-level diagnostics
    pillar_results: list[dict[str, Any]] = []
    for pillar, (corr, tested) in sorted(pillar_totals.items()):
        p_pct = round((corr * 100.0) / tested, 2)
        band = _compute_pillar_band(items_tested=tested, score_pct=p_pct)
        conn.execute(
            text(
                """
                INSERT INTO student_pillar_diagnostics (
                    id, tenant_id, student_id, attempt_id, pillar, items_tested, items_correct, score_pct, provisional_band, recorded_at
                )
                VALUES (:id, :tid, :uid, :aid, :pil, :tested, :corr, :pct, :band, :now)
                """
            ),
            {
                "id": str(uuid.uuid4()),
                "tid": str(tenant_id),
                "uid": str(student_id),
                "aid": str(attempt_id),
                "pil": pillar,
                "tested": tested,
                "corr": corr,
                "pct": p_pct,
                "band": band,
                "now": now,
            },
        )
        pillar_results.append(
            {
                "pillar": pillar,
                "items_tested": tested,
                "items_correct": corr,
                "score_pct": p_pct,
                "provisional_band": band,
                "is_provisional": True,
            }
        )

    # 2. Per-skill diagnostic signals ONLY when >= 3 items tested that skill directly!
    # Untested (<3 items) skills receive NO row and NO fabricated confidence/stage.
    # Existing Stages 1-4 are NEVER overwritten or downgraded by baseline diagnostic signals.
    skills_updated_min3 = 0
    for sid, (corr, tested) in skill_totals.items():
        if tested < 3:
            continue
        skills_updated_min3 += 1
        s_pct = round((corr * 100.0) / tested, 2)
        sig = _compute_signal(s_pct)

        conn.execute(
            text(
                """
                INSERT INTO student_skill_evidence (
                    id, tenant_id, student_id, skill_id,
                    stage, confidence,
                    diagnostic_signal, diagnostic_score_pct, diagnostic_scope,
                    diagnostic_attempt_id, diagnostic_recorded_at,
                    source_type, source_id, recorded_at
                )
                VALUES (
                    :id, :tid, :uid, :sid,
                    NULL, NULL,
                    :sig, :pct, 'skill_min3',
                    :aid, :now,
                    'baseline_diagnostic', :aid, :now
                )
                ON CONFLICT (tenant_id, student_id, skill_id) DO UPDATE SET
                    diagnostic_signal = EXCLUDED.diagnostic_signal,
                    diagnostic_score_pct = EXCLUDED.diagnostic_score_pct,
                    diagnostic_scope = EXCLUDED.diagnostic_scope,
                    diagnostic_attempt_id = EXCLUDED.diagnostic_attempt_id,
                    diagnostic_recorded_at = EXCLUDED.diagnostic_recorded_at
                """
            ),
            {
                "id": str(uuid.uuid4()),
                "tid": str(tenant_id),
                "uid": str(student_id),
                "sid": str(sid),
                "sig": sig,
                "pct": s_pct,
                "aid": str(attempt_id),
                "now": now,
            },
        )
        conn.execute(
            text(
                """
                INSERT INTO evidence_records (
                    id, tenant_id, student_id, skill_id, stage, diagnostic_signal, source_type, source_id, verifier_type, captured_at
                )
                VALUES (:id, :tid, :uid, :sid, NULL, :sig, 'baseline_diagnostic', :aid, 'provisional_diagnostic', :now)
                """
            ),
            {"id": str(uuid.uuid4()), "tid": str(tenant_id), "uid": str(student_id), "sid": str(sid), "sig": sig, "aid": str(attempt_id), "now": now},
        )

    conn.execute(
        text(
            """
            UPDATE diagnostic_attempts
            SET status = 'submitted',
                draft_answers_json = CAST(:draft AS jsonb),
                overall_score_pct = :pct,
                pillar_scores_json = CAST(:pillars AS jsonb),
                submitted_at = :now,
                last_saved_at = :now
            WHERE id = :aid
            """
        ),
        {
            "draft": json.dumps(merged_answers),
            "pct": overall_pct,
            "pillars": json.dumps(pillar_results),
            "now": now,
            "aid": str(attempt_id),
        },
    )

    _insert_audit_log(
        conn,
        tenant_id=tenant_id,
        actor_id=student_id,
        actor_role="student",
        action="diagnostic_submitted",
        reason="baseline_diagnostic_graded",
        target_type="diagnostic_attempt",
        target_id=attempt_id,
        metadata={
            "overall_score_pct": overall_pct,
            "items_tested": total_items,
            "skills_min3_signaled": skills_updated_min3,
        },
    )

    return {
        "attempt_id": str(attempt_id),
        "status": "submitted",
        "track": attempt["track"],
        "is_provisional": True,
        "already_submitted": False,
        "draft_content_banner": attempt["content_mode"] == "DRAFT",
        "overall_score_pct": overall_pct,
        "items_correct": total_correct,
        "items_total": total_items,
        "pillar_results": pillar_results,
        "skills_min3_signaled": skills_updated_min3,
        "item_feedback": item_feedback,
        "submitted_at": now.isoformat(),
    }


def get_diagnostic_history(
    conn: Connection,
    *,
    tenant_id: uuid.UUID,
    student_id: uuid.UUID,
) -> list[dict[str, Any]]:
    """Return full diagnostic attempt history for a student."""
    set_tenant_context(conn, tenant_id)
    rows = conn.execute(
        text(
            """
            SELECT id, track, status, overall_score_pct, pillar_scores_json, content_mode, started_at, submitted_at
            FROM diagnostic_attempts
            WHERE student_id = :uid
            ORDER BY started_at DESC
            """
        ),
        {"uid": str(student_id)},
    ).mappings().all()
    return [
        {
            "attempt_id": str(r["id"]),
            "track": r["track"],
            "status": r["status"],
            "overall_score_pct": float(r["overall_score_pct"]) if r["overall_score_pct"] is not None else None,
            "pillar_results": r["pillar_scores_json"],
            "content_mode": r["content_mode"],
            "started_at": r["started_at"].isoformat(),
            "submitted_at": r["submitted_at"].isoformat() if r["submitted_at"] else None,
        }
        for r in rows
    ]


def evaluate_check_round_state(
    rows_asc: list[Any],
    *,
    max_attempts: int,
    required_items: int,
    cooldown_delta: timedelta,
    now: datetime,
) -> dict[str, Any]:
    """Chronologically compute active Stage 2 check round progress (2-of-2 items) and cooldown lock."""
    failed_count = 0
    passed_item_ids: set[uuid.UUID] = set()
    cooldown_until: datetime | None = None

    for row in rows_asc:
        attempted_at = row["attempted_at"]
        if cooldown_until is not None and attempted_at >= cooldown_until:
            failed_count = 0
            passed_item_ids = set()
            cooldown_until = None

        if row["passed"]:
            passed_item_ids.add(row["check_item_id"])
        else:
            failed_count += 1
            if failed_count >= max_attempts:
                cooldown_until = attempted_at + cooldown_delta

    in_cooldown = False
    cooldown_next_at: datetime | None = None
    retry_after_secs = 0
    if cooldown_until is not None:
        if now < cooldown_until:
            in_cooldown = True
            cooldown_next_at = cooldown_until
            retry_after_secs = max(1, int((cooldown_until - now).total_seconds()))
        else:
            # Cooldown expired: cleanly reset round attempts and partial passes
            failed_count = 0
            passed_item_ids = set()

    return {
        "attempts_used": failed_count,
        "max_attempts": max_attempts,
        "attempts_remaining": max(0, max_attempts - failed_count),
        "items_passed_in_round": len(passed_item_ids),
        "items_required": required_items,
        "passed_item_ids": passed_item_ids,
        "in_cooldown": in_cooldown,
        "next_allowed_at": cooldown_next_at,
        "retry_after_seconds": retry_after_secs,
    }


def _get_check_attempt_state(
    conn: Connection,
    *,
    settings: Settings,
    student_id: uuid.UUID,
    skill_id: uuid.UUID,
) -> dict[str, Any]:
    """Evaluate active Stage 2 check round state and enforce cooldown if 3 fails reached."""
    rows = conn.execute(
        text(
            """
            SELECT check_item_id, passed, attempted_at
            FROM skill_check_attempts
            WHERE student_id = :uid AND skill_id = :sid
            ORDER BY attempted_at ASC
            """
        ),
        {"uid": str(student_id), "sid": str(skill_id)},
    ).mappings().all()

    state = evaluate_check_round_state(
        list(rows),
        max_attempts=int(settings.learning_check_max_attempts),
        required_items=int(settings.learning_check_required_items),
        cooldown_delta=timedelta(minutes=int(settings.learning_check_retry_cooldown_minutes)),
        now=datetime.now(timezone.utc),
    )
    if state["in_cooldown"]:
        raise LearningCheckCooldownError(
            next_eligible_at=state["next_allowed_at"],
            retry_after_seconds=state["retry_after_seconds"],
            attempts_used=state["max_attempts"],
            max_attempts=state["max_attempts"],
        )
    return state


def get_skill_check_item(
    conn: Connection,
    *,
    settings: Settings,
    tenant_id: uuid.UUID,
    student_id: uuid.UUID,
    skill_id: uuid.UUID,
) -> dict[str, Any]:
    """Serve one Stage 2 check item (excluding already-passed items in round; never counts attempts on GET)."""
    set_tenant_context(conn, tenant_id)
    policy = resolve_content_policy(settings)
    attempt_state = _get_check_attempt_state(
        conn, settings=settings, student_id=student_id, skill_id=skill_id
    )

    items = conn.execute(
        text(
            """
            SELECT id, slug, prompt, options_json, difficulty, status
            FROM skill_check_items
            WHERE skill_id = :sid AND status = ANY(CAST(:statuses AS text[]))
            ORDER BY difficulty ASC, slug ASC
            """
        ),
        {"sid": str(skill_id), "statuses": list(policy.allowed_statuses)},
    ).mappings().all()

    if not items:
        raise ContentUnavailableError(
            "No Stage 2 comprehension check items are available for this skill under active content policy."
        )

    attempted_ids = list(
        conn.execute(
            text(
                """
                SELECT check_item_id
                FROM skill_check_attempts
                WHERE student_id = :uid AND skill_id = :sid
                ORDER BY attempted_at DESC
                LIMIT 10
                """
            ),
            {"uid": str(student_id), "sid": str(skill_id)},
        ).scalars().all()
    )

    passed_in_round: set[uuid.UUID] = set(attempt_state["passed_item_ids"])
    candidate_items = [it for it in items if it["id"] not in passed_in_round] or list(items)

    last_item_id = attempted_ids[0] if attempted_ids else None
    last_seen_rank: dict[Any, int] = {}
    for idx_rev, cid in enumerate(attempted_ids):
        if cid not in last_seen_rank:
            last_seen_rank[cid] = idx_rev

    attempted_set = set(attempted_ids)
    unseen = [it for it in candidate_items if it["id"] not in attempted_set]
    if unseen:
        chosen = unseen[0]
    elif len(candidate_items) > 1:
        chosen = max(
            (it for it in candidate_items if it["id"] != last_item_id),
            key=lambda it: last_seen_rank.get(it["id"], 999),
        )
    else:
        chosen = candidate_items[0]

    res_rows = conn.execute(
        text(
            """
            SELECT id, slug, title, url, duration_mins, difficulty, status
            FROM curated_resources
            WHERE skill_id = :sid AND status = ANY(CAST(:statuses AS text[]))
            ORDER BY difficulty ASC, duration_mins ASC, slug ASC
            """
        ),
        {"sid": str(skill_id), "statuses": list(policy.allowed_statuses)},
    ).mappings().all()
    if not res_rows:
        res_rows = conn.execute(
            text(
                """
                SELECT cr.id, cr.slug, cr.title, cr.url, cr.duration_mins, cr.difficulty, cr.status
                FROM curated_resources cr
                JOIN skills sk ON sk.id = cr.skill_id
                WHERE sk.pillar = (SELECT pillar FROM skills WHERE id = :sid)
                  AND cr.status = ANY(CAST(:statuses AS text[]))
                ORDER BY cr.difficulty ASC, cr.duration_mins ASC, cr.slug ASC
                LIMIT 2
                """
            ),
            {"sid": str(skill_id), "statuses": list(policy.allowed_statuses)},
        ).mappings().all()

    opts = [{"key": o["key"], "text": o["text"]} for o in chosen["options_json"]]
    random.SystemRandom().shuffle(opts)

    return {
        "skill_id": str(skill_id),
        "draft_content_banner": policy.draft_content_banner or chosen["status"] == "DRAFT",
        "attempts_used": attempt_state["attempts_used"],
        "max_attempts": attempt_state["max_attempts"],
        "attempts_remaining": attempt_state["attempts_remaining"],
        "items_passed_in_round": attempt_state["items_passed_in_round"],
        "items_required": attempt_state["items_required"],
        "resources": [
            {
                "resource_id": str(r["id"]),
                "slug": r["slug"],
                "title": r["title"],
                "url": r["url"],
                "duration_mins": int(r["duration_mins"]),
                "difficulty": int(r["difficulty"]),
                "status": r["status"],
            }
            for r in res_rows
        ],
        "check_item": {
            "check_item_id": str(chosen["id"]),
            "slug": chosen["slug"],
            "difficulty": int(chosen["difficulty"]),
            "status": chosen["status"],
            "prompt": chosen["prompt"],
            "options": opts,
        },
    }


def complete_learning_check(
    conn: Connection,
    *,
    settings: Settings,
    tenant_id: uuid.UUID,
    student_id: uuid.UUID,
    skill_id: uuid.UUID,
    check_item_id: uuid.UUID,
    selected_option_key: str,
) -> dict[str, Any]:
    """Grade one Stage 2 check submission; requires 2-of-2 distinct items passed before setting learning_completed (confidence 0.35)."""
    set_tenant_context(conn, tenant_id)
    policy = resolve_content_policy(settings)
    pre_state = _get_check_attempt_state(
        conn, settings=settings, student_id=student_id, skill_id=skill_id
    )

    chk = conn.execute(
        text(
            """
            SELECT correct_option_key, explanation
            FROM skill_check_items
            WHERE id = :cid
              AND skill_id = :sid
              AND status = ANY(CAST(:statuses AS text[]))
            """
        ),
        {
            "cid": str(check_item_id),
            "sid": str(skill_id),
            "statuses": list(policy.allowed_statuses),
        },
    ).mappings().first()
    if not chk:
        raise ValueError(
            "Check item is not available for the target skill in the separate Stage 2 check bank."
        )

    passed = selected_option_key == chk["correct_option_key"]
    now = datetime.now(timezone.utc)

    conn.execute(
        text(
            """
            INSERT INTO skill_check_attempts (
                id, tenant_id, student_id, skill_id, check_item_id, selected_option_key, passed, attempted_at
            )
            VALUES (:id, :tid, :uid, :sid, :cid, :sel, :passed, :now)
            """
        ),
        {
            "id": str(uuid.uuid4()),
            "tid": str(tenant_id),
            "uid": str(student_id),
            "sid": str(skill_id),
            "cid": str(check_item_id),
            "sel": selected_option_key,
            "passed": passed,
            "now": now,
        },
    )

    existing = conn.execute(
        text(
            "SELECT stage, stage2_method, confidence FROM student_skill_evidence WHERE student_id = :uid AND skill_id = :sid"
        ),
        {"uid": str(student_id), "sid": str(skill_id)},
    ).mappings().first()
    cur_stage = existing["stage"] if existing else None
    cur_method = existing["stage2_method"] if existing else None
    required_items = int(settings.learning_check_required_items)

    if not passed:
        _insert_audit_log(
            conn,
            tenant_id=tenant_id,
            actor_id=student_id,
            actor_role="student",
            action="skill_learning_check_failed",
            reason="stage_2_short_check_incorrect",
            target_type="skill",
            target_id=skill_id,
            metadata={"check_item_id": str(check_item_id)},
        )
        next_allowed_iso: str | None = None
        try:
            post_state = _get_check_attempt_state(
                conn, settings=settings, student_id=student_id, skill_id=skill_id
            )
            remaining = int(post_state["attempts_remaining"])
            passed_in_round = int(post_state["items_passed_in_round"])
            cooldown_secs = 0
        except LearningCheckCooldownError as exc:
            remaining = 0
            passed_in_round = int(pre_state["items_passed_in_round"])
            cooldown_secs = exc.retry_after_seconds
            next_allowed_iso = exc.next_eligible_at.isoformat()

        fail_payload: dict[str, Any] = {
            "passed": False,
            "skill_promoted": False,
            "items_passed_in_round": passed_in_round,
            "items_required": required_items,
            "stage": cur_stage,
            "stage2_method": cur_method,
            "attempts_remaining": remaining,
            "retry_cooldown_seconds": cooldown_secs,
            "attempts_exhausted": remaining == 0,
        }
        # Only reveal the explanation once attempts in this round are exhausted (never after early failures)
        if remaining == 0:
            fail_payload["explanation"] = chk["explanation"]
            fail_payload["next_allowed_at"] = next_allowed_iso
            fail_payload["review_resources_first"] = True
        return fail_payload

    post_pass_state = _get_check_attempt_state(
        conn, settings=settings, student_id=student_id, skill_id=skill_id
    )
    items_passed_now = int(post_pass_state["items_passed_in_round"])
    if items_passed_now < required_items:
        _insert_audit_log(
            conn,
            tenant_id=tenant_id,
            actor_id=student_id,
            actor_role="student",
            action="skill_learning_check_item_passed",
            reason="stage_2_partial_check_item_passed",
            target_type="skill",
            target_id=skill_id,
            metadata={"check_item_id": str(check_item_id), "items_passed_in_round": items_passed_now},
        )
        return {
            "passed": True,
            "skill_promoted": False,
            "items_passed_in_round": items_passed_now,
            "items_required": required_items,
            "stage": cur_stage,
            "stage2_method": cur_method,
            "attempts_remaining": int(post_pass_state["attempts_remaining"]),
            "explanation": chk["explanation"],
        }

    cur_rank = STAGE_RANK.get(cur_stage, 0)
    if cur_rank >= STAGE_RANK["learning_completed"]:
        # Preserve higher existing stage (Stage 2, 3, or 4) without downgrade
        return {
            "passed": True,
            "skill_promoted": True,
            "items_passed_in_round": items_passed_now,
            "items_required": required_items,
            "stage": cur_stage,
            "stage2_method": cur_method or "other",
            "confidence": float(existing["confidence"]) if (existing and existing["confidence"] is not None) else 0.35,
            "explanation": chk["explanation"],
        }

    conn.execute(
        text(
            """
            INSERT INTO student_skill_evidence (
                id, tenant_id, student_id, skill_id, stage, stage2_method, confidence, source_type, source_id, recorded_at
            )
            VALUES (:id, :tid, :uid, :sid, 'learning_completed', 'check_passed', 0.350, 'learning_check', :cid, :now)
            ON CONFLICT (tenant_id, student_id, skill_id) DO UPDATE SET
                stage = 'learning_completed',
                stage2_method = 'check_passed',
                confidence = GREATEST(COALESCE(student_skill_evidence.confidence, 0), 0.350),
                source_type = 'learning_check',
                source_id = EXCLUDED.source_id,
                recorded_at = EXCLUDED.recorded_at
            """
        ),
        {
            "id": str(uuid.uuid4()),
            "tid": str(tenant_id),
            "uid": str(student_id),
            "sid": str(skill_id),
            "cid": str(check_item_id),
            "now": now,
        },
    )
    conn.execute(
        text(
            """
            INSERT INTO evidence_records (
                id, tenant_id, student_id, skill_id, stage, stage2_method, source_type, source_id, verifier_type, captured_at
            )
            VALUES (:id, :tid, :uid, :sid, 'learning_completed', 'check_passed', 'learning_check', :cid, 'short_check_rule', :now)
            """
        ),
        {
            "id": str(uuid.uuid4()),
            "tid": str(tenant_id),
            "uid": str(student_id),
            "sid": str(skill_id),
            "cid": str(check_item_id),
            "now": now,
        },
    )
    _insert_audit_log(
        conn,
        tenant_id=tenant_id,
        actor_id=student_id,
        actor_role="student",
        action="skill_learning_check_passed",
        reason="stage_2_short_check_2_of_2_passed",
        target_type="skill",
        target_id=skill_id,
        metadata={"check_item_id": str(check_item_id), "stage2_method": "check_passed", "confidence": 0.35},
    )
    return {
        "passed": True,
        "skill_promoted": True,
        "items_passed_in_round": items_passed_now,
        "items_required": required_items,
        "stage": "learning_completed",
        "stage2_method": "check_passed",
        "confidence": 0.35,
        "explanation": chk["explanation"],
    }


VALID_REPORT_REASONS = frozenset(
    {"unclear_prompt", "wrong_answer_key", "typo_or_formatting", "broken_example", "other"}
)


def _validate_report_input(reason_code: str, short_note: str) -> str:
    """Validate report reason and preserve unmodified plain text up to 280 chars (HTML escaping only at output)."""
    if reason_code not in VALID_REPORT_REASONS:
        raise ValueError(f"Invalid reason_code {reason_code!r}.")
    cleaned_note = re.sub(r"[\x00-\x1f\x7f]", " ", short_note or "").strip()
    if len(cleaned_note) > 280:
        raise ValueError("short_note must be at most 280 characters.")
    return cleaned_note


def report_question_problem(
    conn: Connection,
    *,
    tenant_id: uuid.UUID,
    student_id: uuid.UUID,
    question_id: uuid.UUID,
    reason_code: str,
    short_note: str = "",
    attempt_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    """Record a student question problem report idempotently inside the tenant scope."""
    cleaned_note = _validate_report_input(reason_code, short_note)

    set_tenant_context(conn, tenant_id)
    q_exists = conn.execute(
        text("SELECT 1 FROM questions WHERE id = :qid"),
        {"qid": str(question_id)},
    ).first()
    if not q_exists:
        raise LookupError("Question not found.")

    if attempt_id is not None:
        own_attempt = conn.execute(
            text("SELECT 1 FROM diagnostic_attempts WHERE id = :aid AND student_id = :uid"),
            {"aid": str(attempt_id), "uid": str(student_id)},
        ).first()
        if not own_attempt:
            raise LookupError("Diagnostic attempt not found.")

        existing = conn.execute(
            text(
                """
                SELECT id, reason_code, short_note, status, created_at
                FROM question_problem_reports
                WHERE student_id = :uid AND attempt_id = :aid AND question_id = :qid
                LIMIT 1
                """
            ),
            {"uid": str(student_id), "aid": str(attempt_id), "qid": str(question_id)},
        ).mappings().first()
        if existing:
            return {
                "report_id": str(existing["id"]),
                "question_id": str(question_id),
                "attempt_id": str(attempt_id),
                "reason_code": existing["reason_code"],
                "short_note": existing["short_note"],
                "status": existing["status"],
                "already_reported": True,
                "created_at": existing["created_at"].isoformat(),
            }

    rid = uuid.uuid4()
    now = datetime.now(timezone.utc)
    row = conn.execute(
        text(
            """
            INSERT INTO question_problem_reports (
                id, tenant_id, student_id, question_id, attempt_id, reason_code, short_note, status, created_at
            )
            VALUES (:id, :tid, :uid, :qid, :aid, :rc, :note, 'open', :now)
            RETURNING id, created_at
            """
        ),
        {
            "id": str(rid),
            "tid": str(tenant_id),
            "uid": str(student_id),
            "qid": str(question_id),
            "aid": str(attempt_id) if attempt_id else None,
            "rc": reason_code,
            "note": cleaned_note,
            "now": now,
        },
    ).mappings().one()

    _insert_audit_log(
        conn,
        tenant_id=tenant_id,
        actor_id=student_id,
        actor_role="student",
        action="question_problem_reported",
        reason=reason_code,
        target_type="question",
        target_id=question_id,
        metadata={"reason_code": reason_code, "note_length": len(cleaned_note)},
    )
    return {
        "report_id": str(row["id"]),
        "question_id": str(question_id),
        "attempt_id": str(attempt_id) if attempt_id else None,
        "reason_code": reason_code,
        "short_note": cleaned_note,
        "status": "open",
        "already_reported": False,
        "created_at": row["created_at"].isoformat(),
    }


def report_check_item_problem(
    conn: Connection,
    *,
    tenant_id: uuid.UUID,
    student_id: uuid.UUID,
    check_item_id: uuid.UUID,
    reason_code: str,
    short_note: str = "",
) -> dict[str, Any]:
    """Record a Stage 2 check-item problem report in the shared append-only report table."""
    cleaned_note = _validate_report_input(reason_code, short_note)

    set_tenant_context(conn, tenant_id)
    chk_exists = conn.execute(
        text("SELECT 1 FROM skill_check_items WHERE id = :cid"),
        {"cid": str(check_item_id)},
    ).first()
    if not chk_exists:
        raise LookupError("Check item not found.")

    existing = conn.execute(
        text(
            """
            SELECT id, reason_code, short_note, status, created_at
            FROM question_problem_reports
            WHERE student_id = :uid AND check_item_id = :cid
            LIMIT 1
            """
        ),
        {"uid": str(student_id), "cid": str(check_item_id)},
    ).mappings().first()
    if existing:
        return {
            "report_id": str(existing["id"]),
            "check_item_id": str(check_item_id),
            "reason_code": existing["reason_code"],
            "short_note": existing["short_note"],
            "status": existing["status"],
            "already_reported": True,
            "created_at": existing["created_at"].isoformat(),
        }

    rid = uuid.uuid4()
    now = datetime.now(timezone.utc)
    row = conn.execute(
        text(
            """
            INSERT INTO question_problem_reports (
                id, tenant_id, student_id, question_id, check_item_id, attempt_id, reason_code, short_note, status, created_at
            )
            VALUES (:id, :tid, :uid, NULL, :cid, NULL, :rc, :note, 'open', :now)
            RETURNING id, created_at
            """
        ),
        {
            "id": str(rid),
            "tid": str(tenant_id),
            "uid": str(student_id),
            "cid": str(check_item_id),
            "rc": reason_code,
            "note": cleaned_note,
            "now": now,
        },
    ).mappings().one()

    _insert_audit_log(
        conn,
        tenant_id=tenant_id,
        actor_id=student_id,
        actor_role="student",
        action="check_item_problem_reported",
        reason=reason_code,
        target_type="skill_check_item",
        target_id=check_item_id,
        metadata={"reason_code": reason_code, "note_length": len(cleaned_note)},
    )
    return {
        "report_id": str(row["id"]),
        "check_item_id": str(check_item_id),
        "reason_code": reason_code,
        "short_note": cleaned_note,
        "status": "open",
        "already_reported": False,
        "created_at": row["created_at"].isoformat(),
    }
