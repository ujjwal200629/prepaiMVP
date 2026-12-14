"""Development-only synthetic demo cohort seed & single-command cleanup.

Creates a dedicated, isolated tenant (`demo-cohort-uni`) flagged `is_synthetic_demo=true`
so every portal screen visibly displays `SYNTHETIC DEMO DATA`. Never runs outside
`APP_ENV=development` and never modifies any other tenant.

Usage:
    # Step 1: ensure DB is current
    d:\\prepaiMVP\\.venv\\Scripts\\alembic.exe upgrade head

    # Seed (~67 synthetic students across 4 departments & 2 batches, interactive password prompt)
    d:\\prepaiMVP\\.venv\\Scripts\\python.exe scripts\\seed_synthetic_cohort.py --seed

    # Delete the synthetic cohort tenant cleanly in one command
    d:\\prepaiMVP\\.venv\\Scripts\\python.exe scripts\\seed_synthetic_cohort.py --delete
"""

from __future__ import annotations

import argparse
import getpass
import sys
import uuid
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, text

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import set_tenant_context


DEMO_TENANT_SLUG = "demo-cohort-uni"
DEMO_DOMAIN = "cohort-demo.example.test"
DEMO_TENANT_NAME = "SYNTHETIC DEMO DATA — Horizon Demo University"

# Total = 67 students across 4 departments & 2 batches.
# MECH (n=3 < 5) triggers <5 privacy suppression + complementary suppression on ECE (n=12).
_COHORT_BLUEPRINT: tuple[tuple[str, str, int, int], ...] = (
    ("CSE", "Computer Science", 28, 20),
    ("DSAI", "Data Science & AI", 24, 16),
    ("ECE", "Electronics Engineering", 12, 7),
    ("MECH", "Mechanical Engineering", 3, 2),
)


def prompt_demo_password() -> str:
    """Interactively prompt for synthetic cohort demo account password (>= 12 chars)."""
    pw = getpass.getpass(
        "Enter shared password for synthetic demo accounts (@cohort-demo.example.test, >=12 chars): "
    )
    if len(pw) < 12:
        raise ValueError("Password must be at least 12 characters.")
    confirm = getpass.getpass("Confirm password: ")
    if pw != confirm:
        raise ValueError("Passwords did not match.")
    return pw


def _purge_tenant_rows(conn: Any, tid: uuid.UUID) -> None:
    set_tenant_context(conn, tid)
    for tbl in (
        "audit_logs",
        "consent_records",
        "refresh_sessions",
        "email_otps",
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
        "invites",
        "tenant_departments",
        "tenant_batches",
        "memberships",
        "users",
    ):
        conn.execute(text(f"DELETE FROM {tbl} WHERE tenant_id = :tid"), {"tid": str(tid)})
    conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})


def delete_synthetic_cohort(
    *,
    app_env: str,
    migration_database_url: str,
) -> dict[str, object]:
    """Delete ONLY the dedicated demo-cohort-uni tenant cleanly in development."""
    if app_env != "development":
        raise SystemExit(
            f"Refusing synthetic cohort deletion outside APP_ENV=development (got {app_env!r})."
        )

    engine = create_engine(migration_database_url, future=True)
    deleted = False
    try:
        with engine.begin() as conn:
            row = conn.execute(
                text("SELECT id FROM tenants WHERE slug = :slug"),
                {"slug": DEMO_TENANT_SLUG},
            ).first()
            if row:
                _purge_tenant_rows(conn, row[0])
                deleted = True
    finally:
        engine.dispose()

    return {"deleted": deleted, "tenant_slug": DEMO_TENANT_SLUG}


def seed_synthetic_cohort(
    *,
    app_env: str,
    migration_database_url: str,
    demo_password: str,
) -> dict[str, Any]:
    """Seed isolated 67-student synthetic demo cohort (idempotently recreated in development only)."""
    if app_env != "development":
        raise SystemExit(
            f"Refusing synthetic cohort seed outside APP_ENV=development (got {app_env!r})."
        )
    if len(demo_password) < 12:
        raise ValueError("Demo password must be at least 12 characters.")

    pw_hash = hash_password(demo_password)
    engine = create_engine(migration_database_url, future=True)
    tid = uuid.uuid4()

    try:
        with engine.begin() as conn:
            old = conn.execute(
                text("SELECT id FROM tenants WHERE slug = :slug"),
                {"slug": DEMO_TENANT_SLUG},
            ).first()
            if old:
                _purge_tenant_rows(conn, old[0])

            conn.execute(
                text(
                    """
                    INSERT INTO tenants (id, slug, name, allowed_domains, is_synthetic_demo)
                    VALUES (:id, :slug, :name, :domains, true)
                    """
                ),
                {
                    "id": str(tid),
                    "slug": DEMO_TENANT_SLUG,
                    "name": DEMO_TENANT_NAME,
                    "domains": [DEMO_DOMAIN],
                },
            )
            set_tenant_context(conn, tid)

            dept_ids: dict[str, uuid.UUID] = {}
            for code, name, _tot, _comp in _COHORT_BLUEPRINT:
                did = uuid.uuid4()
                conn.execute(
                    text(
                        "INSERT INTO tenant_departments (id, tenant_id, code, name, is_active) "
                        "VALUES (:id, :tid, :code, :name, true)"
                    ),
                    {"id": str(did), "tid": str(tid), "code": code, "name": name},
                )
                dept_ids[code] = did

            batch_ids: list[uuid.UUID] = []
            for b_code, b_label in (("2026", "Batch 2026"), ("2027", "Batch 2027")):
                bid = uuid.uuid4()
                conn.execute(
                    text(
                        "INSERT INTO tenant_batches (id, tenant_id, code, label, is_active) "
                        "VALUES (:id, :tid, :code, :label, true)"
                    ),
                    {"id": str(bid), "tid": str(tid), "code": b_code, "label": b_label},
                )
                batch_ids.append(bid)

            def _insert_account(mail: str, full_name: str, role: str) -> uuid.UUID:
                uid = uuid.uuid4()
                conn.execute(
                    text(
                        "INSERT INTO users (id, tenant_id, email, full_name, password_hash, is_email_verified) "
                        "VALUES (:id, :tid, :mail, :name, :pw, true)"
                    ),
                    {"id": str(uid), "tid": str(tid), "mail": mail, "name": full_name, "pw": pw_hash},
                )
                conn.execute(
                    text(
                        "INSERT INTO memberships (id, tenant_id, user_id, role, is_active) "
                        "VALUES (:id, :tid, :uid, :role, true)"
                    ),
                    {"id": str(uuid.uuid4()), "tid": str(tid), "uid": str(uid), "role": role},
                )
                return uid

            adm_email = f"admin@{DEMO_DOMAIN}"
            stf_email = f"staff@{DEMO_DOMAIN}"
            _insert_account(adm_email, "Synthetic Demo Admin", "university_admin")
            _insert_account(stf_email, "Synthetic Demo Staff", "university_staff")

            # Varied baseline pillar bands (includes <5 insufficient_items in SQL to show pillar suppression too)
            pillar_profiles = (
                ("needs_foundation", 33.3),
                ("developing", 58.3),
                ("strong_baseline", 83.3),
            )
            student_idx = 0
            submitted_total = 0

            for code, _name, total_n, comp_n in _COHORT_BLUEPRINT:
                did = dept_ids[code]
                for idx_in_dept in range(total_n):
                    student_idx += 1
                    mail = f"student.{student_idx:02d}@{DEMO_DOMAIN}"
                    suid = _insert_account(mail, f"Synthetic Student {student_idx:02d}", "student")
                    bid = batch_ids[student_idx % 2]
                    conn.execute(
                        text(
                            "INSERT INTO student_profiles (id, tenant_id, user_id, target_track, daily_minutes_budget, department_id, batch_id) "
                            "VALUES (:id, :tid, :uid, 'data_analyst', 25, :did, :bid)"
                        ),
                        {"id": str(uuid.uuid4()), "tid": str(tid), "uid": str(suid), "did": str(did), "bid": str(bid)},
                    )
                    conn.execute(
                        text(
                            "INSERT INTO consent_records (id, tenant_id, user_id, purpose, granted, policy_version, policy_text_sha256) "
                            "VALUES (:id, :tid, :uid, 'core_analytics', true, 'v1.0', 'synthetic_demo_consent')"
                        ),
                        {"id": str(uuid.uuid4()), "tid": str(tid), "uid": str(suid)},
                    )

                    if idx_in_dept < comp_n:
                        submitted_total += 1
                        aid = uuid.uuid4()
                        conn.execute(
                            text(
                                "INSERT INTO diagnostic_attempts (id, tenant_id, student_id, track, status, question_order_json, submitted_at) "
                                "VALUES (:aid, :tid, :uid, 'data_analyst', 'submitted', '[]'::jsonb, now())"
                            ),
                            {"aid": str(aid), "tid": str(tid), "uid": str(suid)},
                        )
                        for p_offset, pillar in enumerate(("spreadsheets", "sql", "python_basics", "bi_storytelling")):
                            if pillar == "sql" and submitted_total <= 3:
                                band, pct, tested, correct = ("insufficient_items", 50.0, 2, 1)
                            else:
                                band, pct = pillar_profiles[(student_idx + p_offset) % len(pillar_profiles)]
                                tested, correct = (6, round((pct / 100.0) * 6))
                            conn.execute(
                                text(
                                    "INSERT INTO student_pillar_diagnostics "
                                    "(id, tenant_id, student_id, attempt_id, pillar, items_tested, items_correct, score_pct, provisional_band) "
                                    "VALUES (:id, :tid, :uid, :aid, :pil, :tested, :correct, :pct, :band)"
                                ),
                                {
                                    "id": str(uuid.uuid4()),
                                    "tid": str(tid),
                                    "uid": str(suid),
                                    "aid": str(aid),
                                    "pil": pillar,
                                    "tested": tested,
                                    "correct": int(correct),
                                    "pct": pct,
                                    "band": band,
                                },
                            )
    finally:
        engine.dispose()

    return {
        "tenant_slug": DEMO_TENANT_SLUG,
        "tenant_id": str(tid),
        "domain": DEMO_DOMAIN,
        "students_created": student_idx,
        "submitted_diagnostics": submitted_total,
        "departments": len(_COHORT_BLUEPRINT),
        "batches": 2,
        "admin_email": f"admin@{DEMO_DOMAIN}",
        "staff_email": f"staff@{DEMO_DOMAIN}",
        "sample_student_email": f"student.01@{DEMO_DOMAIN}",
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Manage development-only synthetic demo cohort tenant (67 students across 4 depts, 2 batches)."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--seed", action="store_true", help="Create/refresh synthetic demo cohort interactively.")
    group.add_argument("--delete", action="store_true", help="Delete synthetic demo cohort tenant cleanly.")
    args = parser.parse_args()

    settings = get_settings()
    if settings.app_env != "development":
        raise SystemExit(
            f"Refusing to run seed_synthetic_cohort outside APP_ENV=development (got {settings.app_env!r})."
        )

    if args.delete:
        res = delete_synthetic_cohort(
            app_env=settings.app_env,
            migration_database_url=settings.migration_database_url,
        )
        print(f"SYNTHETIC DEMO COHORT DELETE -> {res}")
        return

    pw = prompt_demo_password()
    res = seed_synthetic_cohort(
        app_env=settings.app_env,
        migration_database_url=settings.migration_database_url,
        demo_password=pw,
    )
    print(f"SYNTHETIC DEMO DATA SEEDED -> {res}")


if __name__ == "__main__":
    main()
