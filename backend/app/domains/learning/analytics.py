"""Controlled university department/batch lists & privacy-preserving aggregate analytics (n<5 + differencing suppression)."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import Connection, text

from app.db.session import set_tenant_context
from app.domains.auth.service import _insert_audit_log


MIN_COHORT_SIZE = 5


def create_department(
    conn: Connection,
    *,
    tenant_id: uuid.UUID,
    actor_id: uuid.UUID,
    actor_role: str,
    code: str,
    name: str,
) -> dict[str, Any]:
    """Create or activate a controlled department entry inside a university tenant."""
    set_tenant_context(conn, tenant_id)
    clean_code = code.strip().upper()
    row = conn.execute(
        text(
            """
            INSERT INTO tenant_departments (id, tenant_id, code, name, is_active)
            VALUES (:id, :tid, :code, :name, true)
            RETURNING id, code, name, is_active
            """
        ),
        {"id": str(uuid.uuid4()), "tid": str(tenant_id), "code": clean_code, "name": name.strip()},
    ).mappings().one()
    _insert_audit_log(
        conn,
        tenant_id=tenant_id,
        actor_id=actor_id,
        actor_role=actor_role,
        action="department_created",
        reason="controlled_taxonomy_update",
        target_type="tenant_department",
        target_id=row["id"],
        metadata={"code": clean_code},
    )
    return {"id": str(row["id"]), "code": row["code"], "name": row["name"], "is_active": bool(row["is_active"])}


def list_departments(conn: Connection, *, tenant_id: uuid.UUID) -> list[dict[str, Any]]:
    set_tenant_context(conn, tenant_id)
    rows = conn.execute(
        text("SELECT id, code, name, is_active FROM tenant_departments ORDER BY code ASC")
    ).mappings().all()
    return [
        {"id": str(r["id"]), "code": r["code"], "name": r["name"], "is_active": bool(r["is_active"])}
        for r in rows
    ]


def create_batch(
    conn: Connection,
    *,
    tenant_id: uuid.UUID,
    actor_id: uuid.UUID,
    actor_role: str,
    code: str,
    label: str,
) -> dict[str, Any]:
    """Create a controlled batch entry inside a university tenant."""
    set_tenant_context(conn, tenant_id)
    clean_code = code.strip().upper()
    row = conn.execute(
        text(
            """
            INSERT INTO tenant_batches (id, tenant_id, code, label, is_active)
            VALUES (:id, :tid, :code, :label, true)
            RETURNING id, code, label, is_active
            """
        ),
        {"id": str(uuid.uuid4()), "tid": str(tenant_id), "code": clean_code, "label": label.strip()},
    ).mappings().one()
    _insert_audit_log(
        conn,
        tenant_id=tenant_id,
        actor_id=actor_id,
        actor_role=actor_role,
        action="batch_created",
        reason="controlled_taxonomy_update",
        target_type="tenant_batch",
        target_id=row["id"],
        metadata={"code": clean_code},
    )
    return {"id": str(row["id"]), "code": row["code"], "label": row["label"], "is_active": bool(row["is_active"])}


def list_batches(conn: Connection, *, tenant_id: uuid.UUID) -> list[dict[str, Any]]:
    set_tenant_context(conn, tenant_id)
    rows = conn.execute(
        text("SELECT id, code, label, is_active FROM tenant_batches ORDER BY code ASC")
    ).mappings().all()
    return [
        {"id": str(r["id"]), "code": r["code"], "label": r["label"], "is_active": bool(r["is_active"])}
        for r in rows
    ]


def assign_student_taxonomy(
    conn: Connection,
    *,
    tenant_id: uuid.UUID,
    actor_id: uuid.UUID,
    actor_role: str,
    student_user_id: uuid.UUID,
    department_id: uuid.UUID | None,
    batch_id: uuid.UUID | None,
) -> dict[str, Any]:
    """Assign admin-controlled department/batch FKs onto a verified student in the same tenant."""
    set_tenant_context(conn, tenant_id)
    member = conn.execute(
        text(
            """
            SELECT 1 FROM memberships m
            JOIN users u ON u.id = m.user_id AND u.tenant_id = m.tenant_id
            WHERE m.user_id = :uid AND m.role = 'student' AND m.deleted_at IS NULL AND u.deleted_at IS NULL
            """
        ),
        {"uid": str(student_user_id)},
    ).first()
    if not member:
        raise LookupError("Student membership not found in tenant.")

    if department_id is not None:
        dept_ok = conn.execute(
            text("SELECT 1 FROM tenant_departments WHERE id = :did"),
            {"did": str(department_id)},
        ).first()
        if not dept_ok:
            raise LookupError("Department not found in tenant.")

    if batch_id is not None:
        batch_ok = conn.execute(
            text("SELECT 1 FROM tenant_batches WHERE id = :bid"),
            {"bid": str(batch_id)},
        ).first()
        if not batch_ok:
            raise LookupError("Batch not found in tenant.")

    row = conn.execute(
        text(
            """
            INSERT INTO student_profiles (id, tenant_id, user_id, target_track, daily_minutes_budget, department_id, batch_id)
            VALUES (:id, :tid, :uid, 'data_analyst', 25, :did, :bid)
            ON CONFLICT (tenant_id, user_id) WHERE deleted_at IS NULL DO UPDATE SET
                department_id = EXCLUDED.department_id,
                batch_id = EXCLUDED.batch_id,
                updated_at = now()
            RETURNING user_id, department_id, batch_id
            """
        ),
        {
            "id": str(uuid.uuid4()),
            "tid": str(tenant_id),
            "uid": str(student_user_id),
            "did": str(department_id) if department_id else None,
            "bid": str(batch_id) if batch_id else None,
        },
    ).mappings().one()

    _insert_audit_log(
        conn,
        tenant_id=tenant_id,
        actor_id=actor_id,
        actor_role=actor_role,
        action="student_taxonomy_assigned",
        reason="controlled_cohort_assignment",
        target_type="user",
        target_id=student_user_id,
        metadata={
            "department_id": str(department_id) if department_id else None,
            "batch_id": str(batch_id) if batch_id else None,
        },
    )
    return {
        "assigned": True,
        "department_id": str(row["department_id"]) if row["department_id"] else None,
        "batch_id": str(row["batch_id"]) if row["batch_id"] else None,
    }


def assign_students_by_exact_emails(
    conn: Connection,
    *,
    tenant_id: uuid.UUID,
    actor_id: uuid.UUID,
    actor_role: str,
    emails: list[str],
    department_id: uuid.UUID | None,
    batch_id: uuid.UUID | None,
) -> dict[str, int]:
    """Narrow Option B assignment: assign existing verified student accounts by exact institutional email.

    Security properties:
    - Enforces SET LOCAL app.current_tenant_id + active allowlisted tenant domains check.
    - Non-existing, off-domain, unverified, non-student, and other-tenant emails all execute equal
      lookup work and increment assignments_applied by 0 with identical response shape and status.
    - Audits only counts and admin actor metadata (never stores email addresses in audit_logs).
    """
    set_tenant_context(conn, tenant_id)

    if department_id is not None:
        dept_ok = conn.execute(
            text("SELECT 1 FROM tenant_departments WHERE id = :did AND is_active IS TRUE"),
            {"did": str(department_id)},
        ).first()
        if not dept_ok:
            raise LookupError("Department not found in tenant.")

    if batch_id is not None:
        batch_ok = conn.execute(
            text("SELECT 1 FROM tenant_batches WHERE id = :bid AND is_active IS TRUE"),
            {"bid": str(batch_id)},
        ).first()
        if not batch_ok:
            raise LookupError("Batch not found in tenant.")

    raw_domains = conn.execute(
        text("SELECT public.get_tenant_allowed_domains(CAST(:tid AS uuid))"),
        {"tid": str(tenant_id)},
    ).scalar_one_or_none()
    allowed_set = {
        str(d).strip().lower()
        for d in (raw_domains or [])
        if str(d).strip()
    }

    seen_clean: set[str] = set()
    applied_count = 0
    for raw_email in emails:
        clean = raw_email.strip().lower()
        is_dup = clean in seen_clean
        seen_clean.add(clean)
        domain = clean.rsplit("@", 1)[1] if "@" in clean and not clean.startswith("@") else ""
        domain_ok = bool(domain) and (domain in allowed_set)

        # Execute an identical parameterized SELECT path for every slot so non-existent, off-domain,
        # and other-tenant slots execute matching DB work without distinguishing errors or timing shortcuts.
        lookup_mail = clean if (not is_dup and domain_ok) else f"__skip__{uuid.uuid4()}@invalid.local"
        student_uid = conn.execute(
            text(
                """
                SELECT u.id
                FROM users u
                JOIN memberships m ON m.user_id = u.id AND m.tenant_id = u.tenant_id
                WHERE lower(u.email) = :mail
                  AND u.is_email_verified IS TRUE
                  AND u.deleted_at IS NULL
                  AND m.role = 'student'
                  AND m.is_active IS TRUE
                  AND m.deleted_at IS NULL
                LIMIT 1
                """
            ),
            {"mail": lookup_mail},
        ).scalar_one_or_none()

        if student_uid is not None:
            conn.execute(
                text(
                    """
                    INSERT INTO student_profiles (
                        id, tenant_id, user_id, target_track, daily_minutes_budget, department_id, batch_id
                    )
                    VALUES (:id, :tid, :uid, 'data_analyst', 25, :did, :bid)
                    ON CONFLICT (tenant_id, user_id) WHERE deleted_at IS NULL DO UPDATE SET
                        department_id = EXCLUDED.department_id,
                        batch_id = EXCLUDED.batch_id,
                        updated_at = now()
                    """
                ),
                {
                    "id": str(uuid.uuid4()),
                    "tid": str(tenant_id),
                    "uid": str(student_uid),
                    "did": str(department_id) if department_id else None,
                    "bid": str(batch_id) if batch_id else None,
                },
            )
            applied_count += 1

    _insert_audit_log(
        conn,
        tenant_id=tenant_id,
        actor_id=actor_id,
        actor_role=actor_role,
        action="student_cohort_assigned_by_email",
        reason="controlled_email_cohort_assignment",
        target_type="tenant",
        target_id=tenant_id,
        metadata={
            "submitted_count": len(emails),
            "applied_count": applied_count,
            "department_id": str(department_id) if department_id else None,
            "batch_id": str(batch_id) if batch_id else None,
        },
    )
    return {"assignments_applied": applied_count}


def apply_complementary_suppression(
    groups: list[dict[str, Any]],
    *,
    min_size: int = MIN_COHORT_SIZE,
) -> list[dict[str, Any]]:
    """Apply n<5 primary suppression plus complementary secondary suppression across both group totals and completion cells."""
    out: list[dict[str, Any]] = []
    for g in groups:
        total = int(g.get("total_students", 0))
        comp = int(g.get("completed_students", 0))
        sup = total < min_size
        reason = "cohort_below_threshold_5" if sup else None
        out.append(
            {
                **g,
                "_raw_total": total,
                "_raw_completed": comp,
                "suppressed": sup,
                "suppression_reason": reason,
                "completion_suppressed": sup,
                "completion_suppression_reason": reason,
            }
        )

    # 1. Complementary secondary suppression across non-zero group totals
    while True:
        suppressed_nz = [x for x in out if x["suppressed"] and x["_raw_total"] > 0]
        suppressed_sum = sum(x["_raw_total"] for x in suppressed_nz)
        visible_nz = [x for x in out if not x["suppressed"] and x["_raw_total"] > 0]

        if not suppressed_nz or not visible_nz:
            break
        if len(suppressed_nz) == 1 or suppressed_sum < min_size:
            smallest = min(visible_nz, key=lambda x: x["_raw_total"])
            smallest["suppressed"] = True
            smallest["suppression_reason"] = "complementary_privacy_suppression"
            smallest["completion_suppressed"] = True
            smallest["completion_suppression_reason"] = "complementary_privacy_suppression"
            continue
        break

    # 2. Within visible (>=min_size) groups, suppress near-empty / near-full completion counts & secondary complement
    visible_groups = [x for x in out if not x["suppressed"]]
    for x in visible_groups:
        tot = x["_raw_total"]
        comp = x["_raw_completed"]
        inc = tot - comp
        if (0 < comp < min_size) or (0 < inc < min_size):
            x["completion_suppressed"] = True
            x["completion_suppression_reason"] = "complementary_privacy_suppression"

    while True:
        all_comp_sup = [x for x in out if x["completion_suppressed"]]
        comp_sup_visible = [x for x in visible_groups if x["completion_suppressed"]]
        comp_ok_visible = [x for x in visible_groups if not x["completion_suppressed"]]
        if not all_comp_sup or not comp_ok_visible:
            break
        sup_comp_sum = sum(x["_raw_completed"] for x in all_comp_sup)
        sup_inc_sum = sum(x["_raw_total"] - x["_raw_completed"] for x in all_comp_sup)
        if (
            len(comp_sup_visible) == 1
            or (0 < sup_comp_sum < min_size)
            or (0 < sup_inc_sum < min_size)
        ):
            smallest_ok = min(comp_ok_visible, key=lambda x: x["_raw_total"])
            smallest_ok["completion_suppressed"] = True
            smallest_ok["completion_suppression_reason"] = "complementary_privacy_suppression"
            continue
        break

    sanitized: list[dict[str, Any]] = []
    for x in out:
        tot = x["_raw_total"]
        comp = x["_raw_completed"]
        clean = {k: v for k, v in x.items() if not k.startswith("_raw_")}
        if x["suppressed"]:
            clean["total_students"] = None
            clean["completed_students"] = None
            clean["completion_rate_pct"] = None
        elif x["completion_suppressed"]:
            clean["total_students"] = tot
            clean["completed_students"] = None
            clean["completion_rate_pct"] = None
        else:
            clean["total_students"] = tot
            clean["completed_students"] = comp
            clean["completion_rate_pct"] = round((comp * 100.0) / tot, 1) if tot > 0 else 0.0
        sanitized.append(clean)
    return sanitized


def _suppress_stage_buckets(counts: dict[str, int], *, min_size: int = MIN_COHORT_SIZE) -> dict[str, int | None]:
    """Suppress <5 non-zero stage cells and complementary cell so totals cannot differencing-leak small cells."""
    suppressed = {k: (0 < v < min_size) for k, v in counts.items()}
    while True:
        sup_nz = [k for k, is_s in suppressed.items() if is_s and counts[k] > 0]
        vis_nz = [k for k, is_s in suppressed.items() if not is_s and counts[k] > 0]
        sup_sum = sum(counts[k] for k in sup_nz)
        if not sup_nz or not vis_nz:
            break
        if len(sup_nz) == 1 or sup_sum < min_size:
            smallest = min(vis_nz, key=lambda k: counts[k])
            suppressed[smallest] = True
            continue
        break
    return {k: (None if suppressed[k] else v) for k, v in counts.items()}


def get_university_aggregate_analytics(
    conn: Connection,
    *,
    tenant_id: uuid.UUID,
) -> dict[str, Any]:
    """Return strictly aggregate university metrics (no per-student views; n<5 & complementary suppression).

    Denominator definition: ALL active, email-verified registered student accounts in the tenant
    (not only students who started a diagnostic). Students without a department or batch appear only
    in Overall Institution totals (after internal complementary-suppression checks). Stage 2
    ('passed a short check') records are never counted here as verified or readiness evidence.
    """
    set_tenant_context(conn, tenant_id)

    overall_row = conn.execute(
        text(
            """
            WITH active_students AS (
                SELECT u.id
                FROM users u
                JOIN memberships m ON m.user_id = u.id AND m.tenant_id = u.tenant_id
                WHERE m.role = 'student'
                  AND m.is_active IS TRUE
                  AND m.deleted_at IS NULL
                  AND u.deleted_at IS NULL
                  AND u.is_email_verified IS TRUE
            ),
            submitted AS (
                SELECT DISTINCT student_id
                FROM diagnostic_attempts
                WHERE status = 'submitted'
            )
            SELECT
                (SELECT count(*) FROM active_students) AS total_students,
                (SELECT count(*) FROM active_students a JOIN submitted s ON s.student_id = a.id) AS completed_students
            """
        )
    ).mappings().one()

    total_n = int(overall_row["total_students"])
    comp_n = int(overall_row["completed_students"])
    overall_supp = apply_complementary_suppression(
        [{"key": "overall", "total_students": total_n, "completed_students": comp_n}]
    )[0]

    # Department 1-D breakdown: unassigned students factored into complementary suppression so
    # overall - sum(visible departments) never isolates <5, then excluded so they appear only in overall.
    dept_rows = conn.execute(
        text(
            """
            WITH active_students AS (
                SELECT u.id, sp.department_id
                FROM users u
                JOIN memberships m ON m.user_id = u.id AND m.tenant_id = u.tenant_id
                LEFT JOIN student_profiles sp ON sp.user_id = u.id AND sp.deleted_at IS NULL
                WHERE m.role = 'student'
                  AND m.is_active IS TRUE
                  AND m.deleted_at IS NULL
                  AND u.deleted_at IS NULL
                  AND u.is_email_verified IS TRUE
            ),
            submitted AS (
                SELECT DISTINCT student_id FROM diagnostic_attempts WHERE status = 'submitted'
            )
            SELECT
                td.id AS dept_id,
                td.code,
                td.name,
                count(a.id) AS total_students,
                count(s.student_id) AS completed_students
            FROM tenant_departments td
            LEFT JOIN active_students a ON a.department_id = td.id
            LEFT JOIN submitted s ON s.student_id = a.id
            GROUP BY td.id, td.code, td.name
            ORDER BY td.code ASC
            """
        )
    ).mappings().all()

    unassigned_dept = conn.execute(
        text(
            """
            WITH active_students AS (
                SELECT u.id
                FROM users u
                JOIN memberships m ON m.user_id = u.id AND m.tenant_id = u.tenant_id
                LEFT JOIN student_profiles sp ON sp.user_id = u.id AND sp.deleted_at IS NULL
                WHERE m.role = 'student'
                  AND m.is_active IS TRUE
                  AND m.deleted_at IS NULL
                  AND u.deleted_at IS NULL
                  AND u.is_email_verified IS TRUE
                  AND sp.department_id IS NULL
            ),
            submitted AS (
                SELECT DISTINCT student_id FROM diagnostic_attempts WHERE status = 'submitted'
            )
            SELECT count(a.id) AS total_students, count(s.student_id) AS completed_students
            FROM active_students a
            LEFT JOIN submitted s ON s.student_id = a.id
            """
        )
    ).mappings().one()

    dept_input = [
        {
            "key": r["code"],
            "department_id": str(r["dept_id"]),
            "code": r["code"],
            "name": r["name"],
            "total_students": int(r["total_students"]),
            "completed_students": int(r["completed_students"]),
        }
        for r in dept_rows
    ]
    if int(unassigned_dept["total_students"]) > 0:
        dept_input.append(
            {
                "key": "__UNASSIGNED__",
                "department_id": None,
                "code": "__UNASSIGNED__",
                "name": "__UNASSIGNED__",
                "total_students": int(unassigned_dept["total_students"]),
                "completed_students": int(unassigned_dept["completed_students"]),
            }
        )
    by_department = [
        d for d in apply_complementary_suppression(dept_input) if d["key"] != "__UNASSIGNED__"
    ]

    # Batch 1-D breakdown (unassigned included internally for differencing safety, excluded from output)
    batch_rows = conn.execute(
        text(
            """
            WITH active_students AS (
                SELECT u.id, sp.batch_id
                FROM users u
                JOIN memberships m ON m.user_id = u.id AND m.tenant_id = u.tenant_id
                LEFT JOIN student_profiles sp ON sp.user_id = u.id AND sp.deleted_at IS NULL
                WHERE m.role = 'student'
                  AND m.is_active IS TRUE
                  AND m.deleted_at IS NULL
                  AND u.deleted_at IS NULL
                  AND u.is_email_verified IS TRUE
            ),
            submitted AS (
                SELECT DISTINCT student_id FROM diagnostic_attempts WHERE status = 'submitted'
            )
            SELECT
                tb.id AS batch_id,
                tb.code,
                tb.label,
                count(a.id) AS total_students,
                count(s.student_id) AS completed_students
            FROM tenant_batches tb
            LEFT JOIN active_students a ON a.batch_id = tb.id
            LEFT JOIN submitted s ON s.student_id = a.id
            GROUP BY tb.id, tb.code, tb.label
            ORDER BY tb.code ASC
            """
        )
    ).mappings().all()

    unassigned_batch = conn.execute(
        text(
            """
            WITH active_students AS (
                SELECT u.id
                FROM users u
                JOIN memberships m ON m.user_id = u.id AND m.tenant_id = u.tenant_id
                LEFT JOIN student_profiles sp ON sp.user_id = u.id AND sp.deleted_at IS NULL
                WHERE m.role = 'student'
                  AND m.is_active IS TRUE
                  AND m.deleted_at IS NULL
                  AND u.deleted_at IS NULL
                  AND u.is_email_verified IS TRUE
                  AND sp.batch_id IS NULL
            ),
            submitted AS (
                SELECT DISTINCT student_id FROM diagnostic_attempts WHERE status = 'submitted'
            )
            SELECT count(a.id) AS total_students, count(s.student_id) AS completed_students
            FROM active_students a
            LEFT JOIN submitted s ON s.student_id = a.id
            """
        )
    ).mappings().one()

    batch_input = [
        {
            "key": r["code"],
            "batch_id": str(r["batch_id"]),
            "code": r["code"],
            "label": r["label"],
            "total_students": int(r["total_students"]),
            "completed_students": int(r["completed_students"]),
        }
        for r in batch_rows
    ]
    if int(unassigned_batch["total_students"]) > 0:
        batch_input.append(
            {
                "key": "__UNASSIGNED__",
                "batch_id": None,
                "code": "__UNASSIGNED__",
                "label": "__UNASSIGNED__",
                "total_students": int(unassigned_batch["total_students"]),
                "completed_students": int(unassigned_batch["completed_students"]),
            }
        )
    by_batch = [
        b for b in apply_complementary_suppression(batch_input) if b["key"] != "__UNASSIGNED__"
    ]

    # Aggregate pillar provisional band distribution across tenant (suppressed if overall < 5)
    pillar_summary: list[dict[str, Any]] = []
    if not overall_supp["suppressed"] and not overall_supp["completion_suppressed"]:
        band_rows = conn.execute(
            text(
                """
                WITH latest_per_student_pillar AS (
                    SELECT DISTINCT ON (student_id, pillar) student_id, pillar, provisional_band
                    FROM student_pillar_diagnostics
                    ORDER BY student_id, pillar, recorded_at DESC
                )
                SELECT pillar, provisional_band, count(*) AS cnt
                FROM latest_per_student_pillar
                GROUP BY pillar, provisional_band
                ORDER BY pillar ASC
                """
            )
        ).mappings().all()
        by_pil: dict[str, dict[str, int]] = {}
        for br in band_rows:
            d = by_pil.setdefault(
                br["pillar"],
                {"needs_foundation": 0, "developing": 0, "strong_baseline": 0, "insufficient_items": 0},
            )
            d[br["provisional_band"]] = int(br["cnt"])
        for pil, counts in sorted(by_pil.items()):
            pillar_summary.append(
                {
                    "pillar": pil,
                    "is_provisional": True,
                    "band_counts": _suppress_stage_buckets(counts),
                }
            )

    is_demo = bool(
        conn.execute(
            text("SELECT public.is_synthetic_demo_tenant(CAST(:tid AS uuid))"),
            {"tid": str(tenant_id)},
        ).scalar_one_or_none()
    )

    return {
        "is_synthetic_demo": is_demo,
        "privacy_policy": {
            "min_cohort_size": MIN_COHORT_SIZE,
            "complementary_suppression": True,
            "per_student_views_enabled": False,
        },
        "overall": overall_supp,
        "by_department": by_department,
        "by_batch": by_batch,
        "pillar_distribution": pillar_summary,
    }
