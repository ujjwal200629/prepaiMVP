"""Deterministic student profile, topological skill-gap engine, and <=4-item daily plan generator."""

from __future__ import annotations

import uuid
from collections import defaultdict, deque
from datetime import date, datetime, timedelta, timezone
from typing import Any

from sqlalchemy import Connection, text

from app.core.config import Settings
from app.db.session import set_tenant_context
from app.domains.auth.service import _insert_audit_log
from app.domains.learning.content_policy import resolve_content_policy
from app.domains.learning.diagnostic import STAGE_RANK


MAX_DAILY_PLAN_ITEMS = 4

STAGE_LABELS: dict[int, str] = {
    0: "not_tested",
    1: "self_reported",
    2: "learning_completed",
    3: "assessment_verified",
    4: "practically_demonstrated",
}


def get_or_create_student_profile(
    conn: Connection,
    *,
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
) -> dict[str, Any]:
    """Fetch or lazily initialize a student's Phase 2 goal profile (controlled dept/batch omitted)."""
    set_tenant_context(conn, tenant_id)
    row = conn.execute(
        text(
            """
            SELECT id, target_track, daily_minutes_budget, department_id, batch_id, goal_confirmed_at
            FROM student_profiles
            WHERE user_id = :uid AND deleted_at IS NULL
            """
        ),
        {"uid": str(user_id)},
    ).mappings().first()

    if not row:
        pid = uuid.uuid4()
        row = conn.execute(
            text(
                """
                INSERT INTO student_profiles (id, tenant_id, user_id, target_track, daily_minutes_budget)
                VALUES (:id, :tid, :uid, 'data_analyst', 25)
                ON CONFLICT (tenant_id, user_id) WHERE deleted_at IS NULL DO UPDATE SET updated_at = now()
                RETURNING id, target_track, daily_minutes_budget, department_id, batch_id, goal_confirmed_at
                """
            ),
            {"id": str(pid), "tid": str(tenant_id), "uid": str(user_id)},
        ).mappings().one()

    return {
        "profile_id": str(row["id"]),
        "target_track": row["target_track"],
        "daily_minutes_budget": int(row["daily_minutes_budget"]),
        "department_id": str(row["department_id"]) if row["department_id"] else None,
        "batch_id": str(row["batch_id"]) if row["batch_id"] else None,
        "goal_confirmed_at": row["goal_confirmed_at"].isoformat() if row["goal_confirmed_at"] else None,
    }


def update_student_goal_profile(
    conn: Connection,
    *,
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    target_track: str,
    daily_minutes_budget: int,
) -> dict[str, Any]:
    """Update student goal & daily time budget cleanly (never touches admin-controlled dept/batch)."""
    if target_track != "data_analyst":
        raise ValueError("MVP supports target_track='data_analyst' only.")
    if not (15 <= daily_minutes_budget <= 60):
        raise ValueError("daily_minutes_budget must be between 15 and 60 minutes.")

    set_tenant_context(conn, tenant_id)
    now = datetime.now(timezone.utc)
    row = conn.execute(
        text(
            """
            INSERT INTO student_profiles (id, tenant_id, user_id, target_track, daily_minutes_budget, goal_confirmed_at, updated_at)
            VALUES (:id, :tid, :uid, :track, :budget, :now, :now)
            ON CONFLICT (tenant_id, user_id) WHERE deleted_at IS NULL DO UPDATE SET
                target_track = EXCLUDED.target_track,
                daily_minutes_budget = EXCLUDED.daily_minutes_budget,
                goal_confirmed_at = COALESCE(student_profiles.goal_confirmed_at, EXCLUDED.goal_confirmed_at),
                updated_at = EXCLUDED.updated_at
            RETURNING id, target_track, daily_minutes_budget, department_id, batch_id, goal_confirmed_at
            """
        ),
        {"id": str(uuid.uuid4()), "tid": str(tenant_id), "uid": str(user_id), "track": target_track, "budget": daily_minutes_budget, "now": now},
    ).mappings().one()
    return {
        "profile_id": str(row["id"]),
        "target_track": row["target_track"],
        "daily_minutes_budget": int(row["daily_minutes_budget"]),
        "department_id": str(row["department_id"]) if row["department_id"] else None,
        "batch_id": str(row["batch_id"]) if row["batch_id"] else None,
        "goal_confirmed_at": row["goal_confirmed_at"].isoformat() if row["goal_confirmed_at"] else None,
    }


def _topological_order(
    skill_rows: list[Any],
    prereq_rows: list[Any],
) -> tuple[list[uuid.UUID], dict[uuid.UUID, list[tuple[uuid.UUID, str]]], dict[uuid.UUID, int]]:
    """Compute deterministic topological skill order + prerequisite map + downstream unlock counts."""
    visible_ids = {r["id"] for r in skill_rows}
    slug_by_id = {r["id"]: r["slug"] for r in skill_rows}

    in_degree: dict[uuid.UUID, int] = {sid: 0 for sid in visible_ids}
    dependents: dict[uuid.UUID, list[uuid.UUID]] = defaultdict(list)
    prereqs_of: dict[uuid.UUID, list[tuple[uuid.UUID, str]]] = defaultdict(list)

    for edge in prereq_rows:
        sid = edge["skill_id"]
        pid = edge["prerequisite_skill_id"]
        if sid in visible_ids and pid in visible_ids:
            prereqs_of[sid].append((pid, edge["strength"]))
            dependents[pid].append(sid)
            in_degree[sid] += 1

    queue: deque[uuid.UUID] = deque(
        sorted((sid for sid, deg in in_degree.items() if deg == 0), key=lambda x: slug_by_id[x])
    )
    order: list[uuid.UUID] = []
    while queue:
        cur = queue.popleft()
        order.append(cur)
        for dep in sorted(dependents.get(cur, []), key=lambda x: slug_by_id[x]):
            in_degree[dep] -= 1
            if in_degree[dep] == 0:
                queue.append(dep)

    # Transitive unlock counts (BFS downstream per skill)
    unlock_counts: dict[uuid.UUID, int] = {}
    for sid in visible_ids:
        seen: set[uuid.UUID] = set()
        q = deque(dependents.get(sid, []))
        while q:
            nxt = q.popleft()
            if nxt not in seen:
                seen.add(nxt)
                q.extend(dependents.get(nxt, []))
        unlock_counts[sid] = len(seen)

    return order, prereqs_of, unlock_counts


def compute_student_roadmap_and_gaps(
    conn: Connection,
    *,
    settings: Settings,
    tenant_id: uuid.UUID,
    student_id: uuid.UUID,
    track: str = "data_analyst",
) -> dict[str, Any]:
    """Build prerequisite-ordered Data Analyst skill roadmap, explicit Stage 0-4 states, and prioritized gaps."""
    set_tenant_context(conn, tenant_id)
    policy = resolve_content_policy(settings)

    skill_rows = conn.execute(
        text(
            """
            SELECT id, slug, name, pillar, difficulty, is_core, estimated_mins, status
            FROM skills
            WHERE track = :track AND status = ANY(CAST(:statuses AS text[]))
            ORDER BY pillar, difficulty, slug
            """
        ),
        {"track": track, "statuses": list(policy.allowed_statuses)},
    ).mappings().all()

    prereq_rows = conn.execute(
        text("SELECT skill_id, prerequisite_skill_id, strength FROM skill_prerequisites")
    ).mappings().all()

    ev_rows = conn.execute(
        text(
            """
            SELECT skill_id, stage, stage2_method, confidence, diagnostic_signal, diagnostic_score_pct, diagnostic_scope, diagnostic_recorded_at
            FROM student_skill_evidence
            WHERE student_id = :uid
            """
        ),
        {"uid": str(student_id)},
    ).mappings().all()
    ev_by_skill = {r["skill_id"]: r for r in ev_rows}

    pillar_rows = conn.execute(
        text(
            """
            SELECT DISTINCT ON (pillar) pillar, items_tested, items_correct, score_pct, provisional_band, recorded_at
            FROM student_pillar_diagnostics
            WHERE student_id = :uid
            ORDER BY pillar, recorded_at DESC
            """
        ),
        {"uid": str(student_id)},
    ).mappings().all()
    pillar_diag = {
        r["pillar"]: {
            "pillar": r["pillar"],
            "items_tested": int(r["items_tested"]),
            "items_correct": int(r["items_correct"]),
            "score_pct": float(r["score_pct"]),
            "provisional_band": r["provisional_band"],
            "is_provisional": True,
            "recorded_at": r["recorded_at"].isoformat(),
        }
        for r in pillar_rows
    }

    res_rows = conn.execute(
        text(
            """
            SELECT id, skill_id, slug, title, url, source_type, duration_mins, difficulty, metadata_note, status
            FROM curated_resources
            WHERE status = ANY(CAST(:statuses AS text[]))
            ORDER BY difficulty ASC, duration_mins ASC, slug ASC
            """
        ),
        {"statuses": list(policy.allowed_statuses)},
    ).mappings().all()
    res_by_skill: dict[uuid.UUID, list[dict[str, Any]]] = defaultdict(list)
    for rr in res_rows:
        res_by_skill[rr["skill_id"]].append(
            {
                "resource_id": str(rr["id"]),
                "slug": rr["slug"],
                "title": rr["title"],
                "url": rr["url"],
                "source_type": rr["source_type"],
                "duration_mins": int(rr["duration_mins"]),
                "difficulty": int(rr["difficulty"]),
                "metadata_note": rr["metadata_note"],
                "status": rr["status"],
            }
        )

    chk_rows = conn.execute(
        text(
            """
            SELECT skill_id, passed, attempted_at
            FROM skill_check_attempts
            WHERE student_id = :uid
            ORDER BY attempted_at DESC
            """
        ),
        {"uid": str(student_id)},
    ).mappings().all()
    chk_by_skill: dict[uuid.UUID, list[Any]] = defaultdict(list)
    for cr in chk_rows:
        chk_by_skill[cr["skill_id"]].append(cr)

    max_attempts = int(settings.learning_check_max_attempts)
    cooldown_delta = timedelta(minutes=int(settings.learning_check_retry_cooldown_minutes))
    now_utc = datetime.now(timezone.utc)

    order, prereqs_of, unlock_counts = _topological_order(skill_rows, prereq_rows)
    skill_by_id = {r["id"]: r for r in skill_rows}
    topo_rank_map = {sid: idx for idx, sid in enumerate(order)}

    stage_num_by_id: dict[uuid.UUID, int] = {}
    for sid in order:
        ev = ev_by_skill.get(sid)
        stage_num_by_id[sid] = STAGE_RANK.get(ev["stage"] if ev else None, 0)

    serialized_skills: list[dict[str, Any]] = []
    gaps: list[dict[str, Any]] = []

    for sid in order:
        s = skill_by_id[sid]
        ev = ev_by_skill.get(sid)
        stage_num = stage_num_by_id[sid]
        p_info = pillar_diag.get(s["pillar"])

        diag_estimate = None
        if ev and ev["diagnostic_signal"]:
            diag_estimate = {
                "signal": ev["diagnostic_signal"],
                "score_pct": float(ev["diagnostic_score_pct"]) if ev["diagnostic_score_pct"] is not None else None,
                "scope": ev["diagnostic_scope"],
                "is_provisional": True,
            }

        prereq_list = prereqs_of.get(sid, [])
        unmet_must_have = sum(
            1
            for pid, strength in prereq_list
            if strength == "must_have" and stage_num_by_id.get(pid, 0) < 2
        )

        # Compute per-skill Stage 2 check attempt & cooldown status
        s_chks = chk_by_skill.get(sid, [])
        consec_fails = 0
        for row in s_chks:
            if row["passed"]:
                break
            consec_fails += 1
        in_cooldown = False
        cooldown_next_iso: str | None = None
        cooldown_retry_secs = 0
        if consec_fails > 0 and consec_fails % max_attempts == 0:
            next_at = s_chks[0]["attempted_at"] + cooldown_delta
            if next_at > now_utc:
                in_cooldown = True
                cooldown_next_iso = next_at.isoformat()
                cooldown_retry_secs = max(1, int((next_at - now_utc).total_seconds()))
        used_in_batch = max_attempts if in_cooldown else (consec_fails % max_attempts)
        check_status = {
            "attempts_used": used_in_batch,
            "max_attempts": max_attempts,
            "attempts_remaining": max(0, max_attempts - used_in_batch),
            "in_cooldown": in_cooldown,
            "next_allowed_at": cooldown_next_iso,
            "retry_after_seconds": cooldown_retry_secs,
        }

        skill_payload = {
            "skill_id": str(sid),
            "slug": s["slug"],
            "name": s["name"],
            "pillar": s["pillar"],
            "difficulty": int(s["difficulty"]),
            "is_core": bool(s["is_core"]),
            "estimated_mins": int(s["estimated_mins"]),
            "status": s["status"],
            "stage": stage_num,
            "stage_code": ev["stage"] if ev else None,
            "stage_label": STAGE_LABELS[stage_num],
            "stage2_method": ev["stage2_method"] if ev else None,
            "confidence": float(ev["confidence"]) if (ev and ev["confidence"] is not None) else None,
            "diagnostic_estimate": diag_estimate,
            "pillar_provisional": p_info,
            "prerequisite_slugs": [skill_by_id[pid]["slug"] for pid, _ in prereq_list if pid in skill_by_id],
            "prerequisite_names": [skill_by_id[pid]["name"] for pid, _ in prereq_list if pid in skill_by_id],
            "unmet_must_have_prereqs": unmet_must_have,
            "downstream_unlocks": unlock_counts.get(sid, 0),
            "topo_rank": topo_rank_map[sid],
            "is_next_up": stage_num < 2 and unmet_must_have == 0,
            "check_status": check_status,
            "resources": res_by_skill.get(sid, []),
        }
        serialized_skills.append(skill_payload)

        if stage_num < 3:
            score = 0.0
            if s["is_core"]:
                score += 25.0
            if diag_estimate:
                if diag_estimate["signal"] == "needs_foundation":
                    score += 50.0
                elif diag_estimate["signal"] == "developing":
                    score += 25.0
            elif p_info:
                if p_info["provisional_band"] == "needs_foundation":
                    score += 35.0
                elif p_info["provisional_band"] == "developing":
                    score += 20.0
            if stage_num == 0:
                score += 15.0
            score += min(30.0, 5.0 * unlock_counts.get(sid, 0))
            score -= float(s["difficulty"]) * 2.0

            gaps.append(
                {
                    **skill_payload,
                    "priority_score": round(score, 2),
                    "topo_rank": topo_rank_map[sid],
                }
            )

    # Order gaps deterministically: prerequisite-ready first, then priority_score DESC, then topo_rank ASC
    gaps.sort(
        key=lambda g: (
            0 if g["unmet_must_have_prereqs"] == 0 else 1,
            g["unmet_must_have_prereqs"],
            -g["priority_score"],
            g["topo_rank"],
            g["slug"],
        )
    )

    return {
        "track": track,
        "draft_content_banner": policy.draft_content_banner,
        "pillar_diagnostics": list(pillar_diag.values()),
        "skills": serialized_skills,
        "gaps": gaps,
    }


def _build_reason_text(gap: dict[str, Any]) -> str:
    parts: list[str] = []
    if gap["unmet_must_have_prereqs"] == 0:
        parts.append("All prerequisites met")
    else:
        parts.append("Next available step in track")

    if gap["is_core"]:
        parts.append(f"core {gap['pillar']} skill")

    if gap.get("diagnostic_estimate"):
        parts.append(f"baseline signal: {gap['diagnostic_estimate']['signal']}")
    elif gap.get("pillar_provisional"):
        band = gap["pillar_provisional"]["provisional_band"].replace("_", " ")
        pct = gap["pillar_provisional"]["score_pct"]
        parts.append(f"{gap['pillar']} baseline {pct:.0f}% ({band}, provisional)")
    else:
        parts.append("not yet tested")

    unlocks = int(gap.get("downstream_unlocks", 0))
    if unlocks > 0:
        parts.append(f"unlocks {unlocks} downstream skill(s)")

    return "; ".join(parts).capitalize() + "."


def _load_plan_by_id(conn: Connection, *, plan_row: Any, draft_banner: bool) -> dict[str, Any]:
    items = conn.execute(
        text(
            """
            SELECT dpi.id, dpi.item_order, dpi.skill_id, s.slug AS skill_slug, s.name AS skill_name, s.pillar,
                   dpi.resource_id, cr.title AS resource_title, cr.url AS resource_url, cr.source_type AS resource_source_type,
                   dpi.item_type, dpi.estimated_mins, dpi.priority_score, dpi.reason_text, dpi.completed_at
            FROM daily_plan_items dpi
            JOIN skills s ON s.id = dpi.skill_id
            LEFT JOIN curated_resources cr ON cr.id = dpi.resource_id
            WHERE dpi.plan_id = :pid
            ORDER BY dpi.item_order ASC
            """
        ),
        {"pid": str(plan_row["id"])},
    ).mappings().all()

    return {
        "plan_id": str(plan_row["id"]),
        "plan_date": plan_row["plan_date"].isoformat(),
        "budget_mins": int(plan_row["budget_mins"]),
        "total_planned_mins": int(plan_row["total_planned_mins"]),
        "status": plan_row["status"],
        "draft_content_banner": draft_banner or plan_row["content_mode"] == "DRAFT",
        "items": [
            {
                "item_id": str(i["id"]),
                "item_order": int(i["item_order"]),
                "skill_id": str(i["skill_id"]),
                "skill_slug": i["skill_slug"],
                "skill_name": i["skill_name"],
                "pillar": i["pillar"],
                "resource_id": str(i["resource_id"]) if i["resource_id"] else None,
                "resource_title": i["resource_title"],
                "resource_url": i["resource_url"],
                "resource_source_type": i["resource_source_type"],
                "item_type": i["item_type"],
                "estimated_mins": int(i["estimated_mins"]),
                "priority_score": float(i["priority_score"]),
                "reason_text": i["reason_text"],
                "completed_at": i["completed_at"].isoformat() if i["completed_at"] else None,
            }
            for i in items
        ],
    }


def generate_or_get_daily_plan(
    conn: Connection,
    *,
    settings: Settings,
    tenant_id: uuid.UUID,
    student_id: uuid.UUID,
    plan_date: date | None = None,
    force_recompute: bool = False,
) -> dict[str, Any]:
    """Deterministically pack <=4 prioritized gap items within daily_minutes_budget (no LLM calls)."""
    set_tenant_context(conn, tenant_id)
    policy = resolve_content_policy(settings)
    target_date = plan_date or datetime.now(timezone.utc).date()
    profile = get_or_create_student_profile(conn, tenant_id=tenant_id, user_id=student_id)
    budget = int(profile["daily_minutes_budget"])

    existing = conn.execute(
        text(
            """
            SELECT id, plan_date, budget_mins, total_planned_mins, status, content_mode
            FROM daily_plans
            WHERE student_id = :uid AND plan_date = :dt AND status = 'active'
            LIMIT 1
            """
        ),
        {"uid": str(student_id), "dt": target_date},
    ).mappings().first()

    stale_draft_in_prod = bool(existing and existing["content_mode"] == "DRAFT" and policy.content_mode == "APPROVED")
    budget_changed = bool(existing and int(existing["budget_mins"]) != budget)
    if existing and not force_recompute and not stale_draft_in_prod and not budget_changed:
        return _load_plan_by_id(conn, plan_row=existing, draft_banner=policy.draft_content_banner)

    roadmap = compute_student_roadmap_and_gaps(
        conn, settings=settings, tenant_id=tenant_id, student_id=student_id, track=profile["target_track"]
    )
    gaps = roadmap["gaps"]

    selected: list[dict[str, Any]] = []
    total_mins = 0
    for gap in gaps:
        if len(selected) >= MAX_DAILY_PLAN_ITEMS:
            break

        resources = gap["resources"]
        chosen_res = resources[0] if resources else None
        est_mins = int(chosen_res["duration_mins"]) if chosen_res else min(15, int(gap["estimated_mins"]))
        item_type = "curated_lesson" if chosen_res else "foundation_review"

        if (total_mins + est_mins) > budget:
            shorter = next((r for r in resources if total_mins + int(r["duration_mins"]) <= budget), None)
            if shorter:
                chosen_res = shorter
                est_mins = int(shorter["duration_mins"])
            elif selected:
                continue
            else:
                est_mins = budget

        selected.append(
            {
                "skill_id": gap["skill_id"],
                "resource_id": chosen_res["resource_id"] if chosen_res else None,
                "item_type": item_type,
                "estimated_mins": est_mins,
                "priority_score": gap["priority_score"],
                "reason_text": _build_reason_text(gap),
            }
        )
        total_mins += est_mins

    if existing:
        existing_items = conn.execute(
            text(
                """
                SELECT skill_id, resource_id, item_type, estimated_mins
                FROM daily_plan_items
                WHERE plan_id = :pid
                ORDER BY item_order ASC
                """
            ),
            {"pid": str(existing["id"])},
        ).mappings().all()
        existing_sig = [
            (
                str(r["skill_id"]),
                str(r["resource_id"]) if r["resource_id"] else None,
                str(r["item_type"]),
                int(r["estimated_mins"]),
            )
            for r in existing_items
        ]
        candidate_sig = [
            (
                str(item["skill_id"]),
                str(item["resource_id"]) if item["resource_id"] else None,
                str(item["item_type"]),
                int(item["estimated_mins"]),
            )
            for item in selected
        ]
        if not stale_draft_in_prod and not budget_changed and existing_sig == candidate_sig:
            return _load_plan_by_id(conn, plan_row=existing, draft_banner=policy.draft_content_banner)

        conn.execute(
            text("UPDATE daily_plans SET status = 'superseded' WHERE id = :pid"),
            {"pid": str(existing["id"])},
        )

    plan_id = uuid.uuid4()
    plan_row = conn.execute(
        text(
            """
            INSERT INTO daily_plans (
                id, tenant_id, student_id, plan_date, budget_mins, total_planned_mins, status, content_mode
            )
            VALUES (:id, :tid, :uid, :dt, :budget, :total, 'active', :cmode)
            RETURNING id, plan_date, budget_mins, total_planned_mins, status, content_mode
            """
        ),
        {
            "id": str(plan_id),
            "tid": str(tenant_id),
            "uid": str(student_id),
            "dt": target_date,
            "budget": budget,
            "total": total_mins,
            "cmode": policy.content_mode,
        },
    ).mappings().one()

    for idx, item in enumerate(selected, start=1):
        conn.execute(
            text(
                """
                INSERT INTO daily_plan_items (
                    id, tenant_id, plan_id, student_id, item_order, skill_id, resource_id,
                    item_type, estimated_mins, priority_score, reason_text
                )
                VALUES (
                    :id, :tid, :pid, :uid, :ord, :sid, :rid, :itype, :mins, :prio, :reason
                )
                """
            ),
            {
                "id": str(uuid.uuid4()),
                "tid": str(tenant_id),
                "pid": str(plan_id),
                "uid": str(student_id),
                "ord": idx,
                "sid": item["skill_id"],
                "rid": item["resource_id"],
                "itype": item["item_type"],
                "mins": item["estimated_mins"],
                "prio": item["priority_score"],
                "reason": item["reason_text"],
            },
        )

    _insert_audit_log(
        conn,
        tenant_id=tenant_id,
        actor_id=student_id,
        actor_role="student",
        action="daily_plan_generated",
        reason="deterministic_planner",
        target_type="daily_plan",
        target_id=plan_id,
        metadata={"item_count": len(selected), "total_planned_mins": total_mins, "recomputed": force_recompute},
    )
    return _load_plan_by_id(conn, plan_row=plan_row, draft_banner=policy.draft_content_banner)


def mark_plan_item_done(
    conn: Connection,
    *,
    tenant_id: uuid.UUID,
    student_id: uuid.UUID,
    item_id: uuid.UUID,
) -> dict[str, Any]:
    """Record daily task completion timestamp idempotently without promoting Stage 0 skills to Stage 2."""
    set_tenant_context(conn, tenant_id)
    existing = conn.execute(
        text(
            """
            SELECT id, plan_id, skill_id, completed_at
            FROM daily_plan_items
            WHERE id = :iid AND student_id = :uid
            FOR UPDATE
            """
        ),
        {"iid": str(item_id), "uid": str(student_id)},
    ).mappings().first()
    if not existing:
        raise LookupError("Daily plan item not found.")

    if existing["completed_at"] is not None:
        return {
            "item_id": str(existing["id"]),
            "plan_id": str(existing["plan_id"]),
            "skill_id": str(existing["skill_id"]),
            "completed_at": existing["completed_at"].isoformat(),
            "already_completed": True,
            "stage2_promoted": False,
        }

    now = datetime.now(timezone.utc)
    row = conn.execute(
        text(
            """
            UPDATE daily_plan_items
            SET completed_at = :now
            WHERE id = :iid AND student_id = :uid
            RETURNING id, plan_id, skill_id, completed_at
            """
        ),
        {"iid": str(item_id), "uid": str(student_id), "now": now},
    ).mappings().one()

    _insert_audit_log(
        conn,
        tenant_id=tenant_id,
        actor_id=student_id,
        actor_role="student",
        action="daily_plan_item_marked_done",
        reason="task_checklist_completion",
        target_type="daily_plan_item",
        target_id=item_id,
        metadata={"skill_id": str(row["skill_id"]), "stage2_promoted": False},
    )
    return {
        "item_id": str(row["id"]),
        "plan_id": str(row["plan_id"]),
        "skill_id": str(row["skill_id"]),
        "completed_at": row["completed_at"].isoformat(),
        "already_completed": False,
        "stage2_promoted": False,
    }
