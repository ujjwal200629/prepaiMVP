"""Standalone headless Chromium E2E flow covering Steps C + D:
- Demo student login -> Roadmap -> Stage 2 check fails (attempt counter -> 24h cooldown + resource guidance)
- Check-item problem report action
- University admin dashboard (aggregates, 'hidden to protect privacy' labels, denominator/unassigned note, narrow Option B assign)
- University staff user read-only dashboard verification
- Strict zero-localStorage/sessionStorage & zero early answer-key/explanation network leak checks + RAM reporting.
"""

from __future__ import annotations

import ctypes
import json
import os
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.request
import uuid
from pathlib import Path

from alembic import command as alembic_command
from alembic.config import Config as AlembicConfig
from playwright.sync_api import Response, sync_playwright
from sqlalchemy import create_engine, text

BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = BACKEND_DIR.parent
FRONTEND_DIR = ROOT_DIR / "frontend"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import set_tenant_context
from app.domains.catalog.loader import sync_catalog_to_db


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def get_ram_gb() -> tuple[float, float]:
    stat = _MEMORYSTATUSEX()
    stat.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
    total = stat.ullTotalPhys / (1024**3)
    avail = stat.ullAvailPhys / (1024**3)
    return round(avail, 2), round(total, 2)


def _wait_http(url: str, timeout_s: int = 45) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=3) as resp:
                if resp.status < 500:
                    return
        except Exception:
            time.sleep(0.5)
    raise RuntimeError(f"Timed out waiting for {url}")


def _assert_web_storage_empty(page) -> None:
    ls_len = page.evaluate("window.localStorage.length")
    ss_len = page.evaluate("window.sessionStorage.length")
    assert ls_len == 0, f"Expected localStorage empty, found {ls_len} keys"
    assert ss_len == 0, f"Expected sessionStorage empty, found {ss_len} keys"


def _seed_e2e_tenant(migration_url: str, *, password: str) -> dict[str, object]:
    cfg = AlembicConfig(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", migration_url)
    alembic_command.upgrade(cfg, "head")

    engine = create_engine(migration_url, future=True)
    sync_catalog_to_db(engine, seed_dir=BACKEND_DIR / "content_seeds" / "data_analyst", verify_postgres=False)

    tid = uuid.uuid4()
    slug = f"e2e-cd-{tid.hex[:6]}"
    domain = f"e2e-{tid.hex[:6]}.edu.in"
    pw_hash = hash_password(password)

    stu_email = f"demo.student@{domain}"
    adm_email = f"tpo@{domain}"
    stf_email = f"staff@{domain}"

    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO tenants (id, slug, name, allowed_domains) VALUES (:id, :slug, :name, :domains)"),
            {"id": str(tid), "slug": slug, "name": f"E2E University {tid.hex[:4]}", "domains": [domain]},
        )
        set_tenant_context(conn, tid)

        # Controlled depts/batches so BOTH visible aggregates AND 'hidden to protect privacy' render:
        # CSE=12 (6 comp, 6 inc), ECE=4 (2 comp, 2 inc -> hidden), MECH=4 (3 comp, 1 inc -> hidden), Unassigned=2 (0 comp, 2 inc)
        # Hidden sums: total=10 (>=5), completed=5 (>=5), incomplete=5 (>=5) -> overall=11/22 (50%), CSE=6/12 (50%), ECE/MECH=hidden!
        dept_ids = {}
        for code, name in (("CSE", "Computer Science"), ("ECE", "Electronics"), ("MECH", "Mechanical")):
            did = uuid.uuid4()
            conn.execute(
                text("INSERT INTO tenant_departments (id, tenant_id, code, name, is_active) VALUES (:id, :tid, :c, :n, true)"),
                {"id": str(did), "tid": str(tid), "c": code, "n": name},
            )
            dept_ids[code] = str(did)

        batch_id = uuid.uuid4()
        conn.execute(
            text("INSERT INTO tenant_batches (id, tenant_id, code, label, is_active) VALUES (:id, :tid, '2027', 'Batch 2027', true)"),
            {"id": str(batch_id), "tid": str(tid)},
        )

        def _add_user(mail: str, full_name: str, role: str) -> uuid.UUID:
            uid = uuid.uuid4()
            conn.execute(
                text(
                    "INSERT INTO users (id, tenant_id, email, full_name, password_hash, is_email_verified) "
                    "VALUES (:id, :tid, :mail, :name, :pw, true)"
                ),
                {"id": str(uid), "tid": str(tid), "mail": mail, "name": full_name, "pw": pw_hash},
            )
            conn.execute(
                text("INSERT INTO memberships (id, tenant_id, user_id, role, is_active) VALUES (:id, :tid, :uid, :role, true)"),
                {"id": str(uuid.uuid4()), "tid": str(tid), "uid": str(uid), "role": role},
            )
            return uid

        demo_uid = _add_user(stu_email, "Demo Student", "student")
        conn.execute(
            text(
                "INSERT INTO consent_records (id, tenant_id, user_id, purpose, granted, policy_version, policy_text_sha256) "
                "VALUES (:id, :tid, :uid, 'core_analytics', true, 'v1.0', 'e2ecd_consent')"
            ),
            {"id": str(uuid.uuid4()), "tid": str(tid), "uid": str(demo_uid)},
        )
        _add_user(f"extra.unassigned@{domain}", "Extra Unassigned", "student")
        _add_user(adm_email, "Dean TPO", "university_admin")
        _add_user(stf_email, "Staff Observer", "university_staff")

        # Populate cohorts + diagnostic attempts + SQL pillar distribution (6 developing, 3 needs_foundation, 2 strong_baseline)
        band_queue = ["developing"] * 6 + ["needs_foundation"] * 3 + ["strong_baseline"] * 2
        band_idx = 0

        def _add_cohort_students(prefix: str, dept_code: str, total: int, completed: int) -> None:
            nonlocal band_idx
            for i in range(total):
                suid = _add_user(f"{prefix}{i}@{domain}", f"Student {prefix}{i}", "student")
                conn.execute(
                    text(
                        "INSERT INTO student_profiles (id, tenant_id, user_id, target_track, daily_minutes_budget, department_id, batch_id) "
                        "VALUES (:id, :tid, :uid, 'data_analyst', 25, :did, :bid)"
                    ),
                    {"id": str(uuid.uuid4()), "tid": str(tid), "uid": str(suid), "did": dept_ids[dept_code], "bid": str(batch_id)},
                )
                if i < completed:
                    aid = uuid.uuid4()
                    conn.execute(
                        text(
                            "INSERT INTO diagnostic_attempts (id, tenant_id, student_id, track, status, question_order_json, submitted_at) "
                            "VALUES (:aid, :tid, :uid, 'data_analyst', 'submitted', '[]'::jsonb, now())"
                        ),
                        {"aid": str(aid), "tid": str(tid), "uid": str(suid)},
                    )
                    band = band_queue[band_idx]
                    band_idx += 1
                    conn.execute(
                        text(
                            "INSERT INTO student_pillar_diagnostics (id, tenant_id, student_id, attempt_id, pillar, items_tested, items_correct, score_pct, provisional_band) "
                            "VALUES (:id, :tid, :uid, :aid, 'sql', 6, 3, 50.0, :band)"
                        ),
                        {"id": str(uuid.uuid4()), "tid": str(tid), "uid": str(suid), "aid": str(aid), "band": band},
                    )

        _add_cohort_students("cse", "CSE", total=12, completed=6)
        _add_cohort_students("ece", "ECE", total=4, completed=2)
        _add_cohort_students("mech", "MECH", total=4, completed=3)

        # Map check_item_id -> wrong option text so Playwright cleanly picks wrong options deterministically
        chk_rows = conn.execute(
            text("SELECT id, options_json, correct_option_key FROM skill_check_items")
        ).mappings().all()
        wrong_text_by_chk_id: dict[str, str] = {}
        for r in chk_rows:
            wrong_opts = [o["text"] for o in r["options_json"] if o["key"] != r["correct_option_key"]]
            wrong_text_by_chk_id[str(r["id"])] = wrong_opts[0]

    engine.dispose()
    return {
        "tid": tid,
        "slug": slug,
        "domain": domain,
        "stu_email": stu_email,
        "adm_email": adm_email,
        "stf_email": stf_email,
        "wrong_text_by_chk_id": wrong_text_by_chk_id,
    }


def _cleanup_tenant(migration_url: str, tid: uuid.UUID) -> None:
    engine = create_engine(migration_url, future=True)
    with engine.begin() as conn:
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
    engine.dispose()


def main() -> None:
    os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", r"D:\caches\ms-playwright")
    os.chdir(BACKEND_DIR)
    if not (FRONTEND_DIR / ".next").exists():
        raise SystemExit("Run `npm run build` in frontend/ before standalone E2E (`next start`).")

    settings = get_settings()
    if settings.app_env != "development":
        raise SystemExit(f"Step C+D E2E expects APP_ENV=development, got {settings.app_env!r}.")
    assert "http://localhost:3000" in settings.cors_allowed_origins

    ram_before = get_ram_gb()
    print(f"RAM BEFORE E2E: {ram_before[0]} GB free / {ram_before[1]} GB total")

    pw = f"E2eStepCD-{secrets.token_urlsafe(14)}!"
    seeded = _seed_e2e_tenant(settings.migration_database_url, password=pw)
    tid = seeded["tid"]
    slug = str(seeded["slug"])
    domain = str(seeded["domain"])
    stu_email = str(seeded["stu_email"])
    adm_email = str(seeded["adm_email"])
    stf_email = str(seeded["stf_email"])
    wrong_text_by_chk_id: dict[str, str] = seeded["wrong_text_by_chk_id"]  # type: ignore[assignment]

    uvicorn_log = tempfile.NamedTemporaryFile(mode="w+", delete=False, suffix=".log")
    uvicorn_log_path = Path(uvicorn_log.name)
    uvicorn_log.close()
    uvicorn_log_fh = open(uvicorn_log_path, "w", encoding="utf-8")

    backend_proc = subprocess.Popen(
        [
            str(ROOT_DIR / ".venv" / "Scripts" / "uvicorn.exe"),
            "app.main:create_app",
            "--factory",
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
        ],
        cwd=str(BACKEND_DIR),
        stdout=uvicorn_log_fh,
        stderr=subprocess.STDOUT,
    )

    next_bin = FRONTEND_DIR / "node_modules" / "next" / "dist" / "bin" / "next"
    frontend_proc = subprocess.Popen(
        ["node", str(next_bin), "start", "-p", "3000", "-H", "localhost"],
        cwd=str(FRONTEND_DIR),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    early_leaks: list[str] = []
    fail_count = 0

    try:
        _wait_http("http://127.0.0.1:8000/api/v1/health")
        _wait_http("http://localhost:3000/")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context()
            page = context.new_page()

            def _on_response(resp: Response) -> None:
                url = resp.url
                if "content-type" not in resp.headers or "application/json" not in resp.headers["content-type"]:
                    return
                try:
                    raw_body = resp.text()
                except Exception:
                    return
                if "/check-item" in url and resp.request.method == "GET":
                    if "correct_option_key" in raw_body or '"explanation"' in raw_body:
                        early_leaks.append(f"GET {url} exposed key/explanation early")
                elif "/complete-learning" in url and resp.request.method == "POST":
                    if fail_count < 3 and ('"explanation"' in raw_body or "correct_option_key" in raw_body):
                        early_leaks.append(f"POST {url} fail #{fail_count} exposed explanation/key early")

            page.on("response", _on_response)

            # 1. Demo student login -> lands on /student/dashboard -> open Roadmap
            page.goto("http://localhost:3000/login", wait_until="domcontentloaded")
            page.get_by_label("Institution Slug").fill(slug)
            page.get_by_label("Email").fill(stu_email)
            page.get_by_label("Password").fill(pw)
            page.get_by_role("button", name="Sign in").click()
            page.wait_for_url("**/student/dashboard", timeout=20_000)
            page.get_by_text("Today's Daily Plan").wait_for(timeout=15_000)
            _assert_web_storage_empty(page)

            page.get_by_role("link", name="Roadmap & Checks", exact=True).click()
            page.wait_for_url("**/student/roadmap", timeout=15_000)
            page.get_by_text("Learning completed (passed a short check)").wait_for(timeout=15_000)
            page.get_by_text("Available in a later phase").first.wait_for(timeout=10_000)
            _assert_web_storage_empty(page)

            # 2. Open Stage 2 short check on first skill -> fail 3 times (check counter, check-item problem report, 24h cooldown)
            with page.expect_response(lambda r: "/check-item" in r.url and r.status == 200) as chk1_resp:
                page.get_by_role("button", name="Start short check").first.click()
            chk1_id = json.loads(chk1_resp.value.text())["check_item"]["check_item_id"]

            page.get_by_text("0 of 2 items passed · 3 of 3 attempts remaining").wait_for(timeout=10_000)

            # Fail #1
            fail_count = 1
            page.locator("fieldset label", has_text=wrong_text_by_chk_id[chk1_id]).locator("input[type='radio']").click()
            page.get_by_role("button", name="Submit check answer").click()
            page.get_by_text("2 of 3 attempts remaining").first.wait_for(timeout=10_000)
            assert page.get_by_text("Explanation:").count() == 0, "Explanation appeared after early fail #1!"

            # Report problem on the Stage 2 check item
            page.get_by_role("button", name="Report a problem with this question").click()
            page.get_by_label("Short note (optional, max 280 chars)").fill("E2E verified check report test")
            page.get_by_role("button", name="Submit problem report").click()
            page.get_by_text("Thanks — problem report logged for reviewer check.").wait_for(timeout=10_000)
            _assert_web_storage_empty(page)

            # Fail #2
            with page.expect_response(lambda r: "/check-item" in r.url and r.status == 200) as chk2_resp:
                page.get_by_role("button", name="Try next check question").click()
            chk2_id = json.loads(chk2_resp.value.text())["check_item"]["check_item_id"]
            fail_count = 2
            page.locator("fieldset label", has_text=wrong_text_by_chk_id[chk2_id]).locator("input[type='radio']").click()
            page.get_by_role("button", name="Submit check answer").click()
            page.get_by_text("1 of 3 attempts remaining").first.wait_for(timeout=10_000)
            assert page.get_by_text("Explanation:").count() == 0, "Explanation appeared after early fail #2!"

            # Fail #3 -> 24h cooldown message + resource guidance + explanation only after exhaustion
            with page.expect_response(lambda r: "/check-item" in r.url and r.status == 200) as chk3_resp:
                page.get_by_role("button", name="Try next check question").click()
            chk3_id = json.loads(chk3_resp.value.text())["check_item"]["check_item_id"]
            fail_count = 3
            page.locator("fieldset label", has_text=wrong_text_by_chk_id[chk3_id]).locator("input[type='radio']").click()
            page.get_by_role("button", name="Submit check answer").click()
            page.get_by_text("24-hour cooldown active").first.wait_for(timeout=10_000)
            page.get_by_text("Review this skill's curated resources first").first.wait_for(timeout=10_000)
            page.get_by_text("Explanation:").first.wait_for(timeout=10_000)
            _assert_web_storage_empty(page)

            assert early_leaks == [], f"Early check leaks detected: {early_leaks}"

            ram_during = get_ram_gb()
            print(f"RAM DURING E2E (uvicorn + next start + chromium): {ram_during[0]} GB free / {ram_during[1]} GB total")

            # Sign out demo student cleanly
            page.get_by_role("button", name="Sign out").click()
            page.wait_for_url("**/login", timeout=15_000)
            _assert_web_storage_empty(page)

            # 3. University Admin Dashboard (aggregates, 'hidden to protect privacy', denominator note, admin forms)
            page.get_by_label("Institution Slug").fill(slug)
            page.get_by_label("Email").fill(adm_email)
            page.get_by_label("Password").fill(pw)
            page.get_by_role("button", name="Sign in").click()
            page.wait_for_url("**/university/dashboard", timeout=20_000)

            page.get_by_text("Group summaries only").wait_for(timeout=15_000)
            page.get_by_text("11 of 22 completed (50%)").first.wait_for(timeout=15_000)
            page.get_by_text("6 of 12 completed (50%)").first.wait_for(timeout=10_000)
            page.get_by_text("all active, email-verified students registered in your institution").wait_for(timeout=10_000)
            assert page.get_by_text("hidden to protect privacy").count() >= 4
            assert page.get_by_text("SIMULATED").count() == 0

            # Admin controls visible & Option B exact-email form functional
            page.get_by_role("button", name="Create department").wait_for(timeout=10_000)
            page.get_by_role("button", name="Create batch").wait_for(timeout=10_000)
            page.get_by_label("Target department").select_option(label="Computer Science (CSE)")
            page.get_by_label("Registered student emails (exact, max 200)").fill(f"extra.unassigned@{domain}\nmissing@other.org")
            with page.expect_response(lambda r: "/assignments/by-email" in r.url) as assign_resp:
                page.get_by_role("button", name="Assign to cohort").click()
            assert assign_resp.value.status == 200, f"Unexpected /assignments/by-email status {assign_resp.value.status}: {assign_resp.value.text()}"
            page.get_by_text("1 assignment(s) applied.").wait_for(timeout=10_000)
            page.wait_for_load_state("networkidle")
            _assert_web_storage_empty(page)

            page.get_by_role("button", name="Sign out").click()
            page.wait_for_url("**/login", timeout=15_000)

            # 4. University Staff Read-Only Dashboard verification
            page.get_by_label("Institution Slug").fill(slug)
            page.get_by_label("Email").fill(stf_email)
            page.get_by_label("Password").fill(pw)
            page.get_by_role("button", name="Sign in").click()
            page.wait_for_url("**/university/dashboard", timeout=20_000)

            page.get_by_text("Group summaries only").wait_for(timeout=15_000)
            page.get_by_text("Read-only access: only a University Admin").wait_for(timeout=10_000)
            assert page.get_by_role("button", name="Create department").count() == 0
            assert page.get_by_role("button", name="Create batch").count() == 0
            assert page.get_by_role("button", name="Assign to cohort").count() == 0
            _assert_web_storage_empty(page)

            context.close()
            browser.close()
            print("STEP C+D E2E BROWSER VERIFICATION PASSED (check counter, cooldown, report, admin aggregates+privacy, staff read-only, 0 storage, 0 early leaks).")
    except Exception:
        uvicorn_log_fh.flush()
        print("=== UVICORN LOG TAIL ON FAILURE ===")
        print(uvicorn_log_path.read_text(encoding="utf-8", errors="replace")[-4000:])
        raise
    finally:
        for proc in (frontend_proc, backend_proc):
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
        uvicorn_log_fh.close()
        uvicorn_log_path.unlink(missing_ok=True)
        _cleanup_tenant(settings.migration_database_url, tid)
        ram_after = get_ram_gb()
        print(f"RAM AFTER E2E CLEANUP: {ram_after[0]} GB free / {ram_after[1]} GB total")


if __name__ == "__main__":
    main()
