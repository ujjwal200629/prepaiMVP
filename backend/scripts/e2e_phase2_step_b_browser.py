"""Standalone Playwright E2E walkthrough for Phase 2 Step B (localhost only, browser cache on D:).

Covers in one standalone flow:
  1. Ephemeral verified student login in APP_ENV=development
  2. Consent gate (403 CONSENT_REQUIRED -> /student/consent -> Accept core_analytics)
  3. Goal setup (/student/goal -> 45-min Data Analyst budget)
  4. Diagnostic start (/student/diagnostic privacy notice, DRAFT banner, no countdown timer)
  5. Answer Q1 & Q2, advance to Q3, refresh mid-way (HttpOnly silent refresh + cursor resume on Q3)
  6. Finish Q3..Q24 and submit -> verify PROVISIONAL results page (no single readiness score, itemised explanations)
  7. Return to /student/diagnostic -> trigger & confirm 409 Retake Cooldown message + link back to Today's Plan
  8. Verify ZERO localStorage/sessionStorage entries & ZERO correct_option_key/explanation in pre-submit responses.

Usage (run ALONE with other heavy apps/servers closed):
    $env:PLAYWRIGHT_BROWSERS_PATH="D:\\caches\\ms-playwright"
    d:\\prepaiMVP\\.venv\\Scripts\\python.exe backend\\scripts\\e2e_phase2_step_b_browser.py
"""

from __future__ import annotations

import ctypes
import json
import os
import secrets
import subprocess
import sys
import time
import uuid
from pathlib import Path

import httpx
from playwright.sync_api import Response, sync_playwright
from sqlalchemy import create_engine, text

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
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
        ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def get_ram_gb() -> tuple[float, float]:
    """Return (available_gb, total_gb) physical RAM."""
    stat = _MEMORYSTATUSEX()
    stat.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
    gb = 1024**3
    return round(stat.ullAvailPhys / gb, 2), round(stat.ullTotalPhys / gb, 2)


def _seed_e2e_student(migrator_url: str, *, password: str) -> tuple[uuid.UUID, str, str]:
    tid = uuid.uuid4()
    slug = f"e2eb-{tid.hex[:8]}"
    email = f"demo.e2e@{slug}.edu.in"
    engine = create_engine(migrator_url, future=True)
    try:
        sync_catalog_to_db(engine, seed_dir=BACKEND_DIR / "content_seeds" / "data_analyst", verify_postgres=False)
        uid = uuid.uuid4()
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO tenants (id, slug, name, allowed_domains) "
                    "VALUES (:id, :slug, :name, :domains)"
                ),
                {"id": str(tid), "slug": slug, "name": f"E2E Uni {slug}", "domains": [f"{slug}.edu.in"]},
            )
            set_tenant_context(conn, tid)
            conn.execute(
                text(
                    "INSERT INTO users (id, tenant_id, email, full_name, password_hash, is_email_verified) "
                    "VALUES (:id, :tid, :mail, 'Demo StepB Student', :pw, true)"
                ),
                {"id": str(uid), "tid": str(tid), "mail": email, "pw": hash_password(password)},
            )
            conn.execute(
                text(
                    "INSERT INTO memberships (id, tenant_id, user_id, role, is_active) "
                    "VALUES (:id, :tid, :uid, 'student', true)"
                ),
                {"id": str(uuid.uuid4()), "tid": str(tid), "uid": str(uid)},
            )
    finally:
        engine.dispose()
    return tid, slug, email


def _cleanup_e2e_tenant(migrator_url: str, tid: uuid.UUID) -> None:
    engine = create_engine(migrator_url, future=True)
    try:
        with engine.begin() as conn:
            set_tenant_context(conn, tid)
            for tbl in (
                "audit_logs",
                "consent_records",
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
                "email_otps",
                "refresh_sessions",
                "memberships",
                "users",
            ):
                conn.execute(text(f"DELETE FROM {tbl} WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})
    finally:
        engine.dispose()


def _wait_http(url: str, timeout: float = 25.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            r = httpx.get(url, timeout=2.0)
            if r.status_code < 500:
                return
        except Exception:
            pass
        time.sleep(0.25)
    raise RuntimeError(f"Timed out waiting for {url}")


def _assert_web_storage_empty(page) -> None:
    ls_len = page.evaluate("window.localStorage.length")
    ss_len = page.evaluate("window.sessionStorage.length")
    assert ls_len == 0, f"Expected localStorage empty, found {ls_len} keys"
    assert ss_len == 0, f"Expected sessionStorage empty, found {ss_len} keys"


def main() -> None:
    os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", r"D:\caches\ms-playwright")
    os.chdir(BACKEND_DIR)
    if not (FRONTEND_DIR / ".next").exists():
        raise SystemExit("Run `npm run build` in frontend/ before standalone E2E (`next start`).")

    settings = get_settings()
    if settings.app_env != "development":
        raise SystemExit(f"Step B E2E expects APP_ENV=development, got {settings.app_env!r}.")
    assert "http://localhost:3000" in settings.cors_allowed_origins

    ram_before = get_ram_gb()
    print(f"RAM BEFORE E2E: {ram_before[0]} GB free / {ram_before[1]} GB total")

    ephemeral_password = f"E2eStepB-{secrets.token_urlsafe(14)}!"
    tid, slug, email = _seed_e2e_student(settings.migration_database_url, password=ephemeral_password)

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
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    next_bin = FRONTEND_DIR / "node_modules" / "next" / "dist" / "bin" / "next"
    frontend_proc = subprocess.Popen(
        ["node", str(next_bin), "start", "-p", "3000", "-H", "localhost"],
        cwd=str(FRONTEND_DIR),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    pre_submit_leaks: list[str] = []
    submitted_phase = False

    try:
        _wait_http("http://127.0.0.1:8000/api/v1/health")
        _wait_http("http://localhost:3000/")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context()
            page = context.new_page()

            def _on_response(resp: Response) -> None:
                url = resp.url
                if submitted_phase:
                    return
                if "/api/v1/student/diagnostic" not in url:
                    return
                if url.endswith("/submit"):
                    return
                if resp.request.method not in {"GET", "POST", "PATCH"}:
                    return
                ctype = resp.headers.get("content-type", "")
                if "application/json" not in ctype:
                    return
                try:
                    raw_body = resp.text()
                except Exception:
                    return
                if "correct_option_key" in raw_body or "explanation" in raw_body:
                    pre_submit_leaks.append(f"{resp.request.method} {url} leaked key/explanation before submit")

            page.on("response", _on_response)

            # 1. Demo student login -> lands on /student/consent (403 CONSENT_REQUIRED)
            page.goto("http://localhost:3000/login", wait_until="domcontentloaded")
            page.get_by_label("Institution Slug").fill(slug)
            page.get_by_label("Email").fill(email)
            page.get_by_label("Password").fill(ephemeral_password)
            page.get_by_role("button", name="Sign in").click()
            page.wait_for_url("**/student/consent", timeout=20_000)
            page.get_by_text("Onboarding Privacy Controls").wait_for(timeout=15_000)
            _assert_web_storage_empty(page)

            # 2. Grant required core_analytics consent -> dashboard
            page.get_by_role("button", name="Accept").first.click()
            dash_link = page.get_by_role("link", name="Open Student Dashboard →")
            dash_link.wait_for(timeout=15_000)
            dash_link.click()
            page.wait_for_url("**/student/dashboard", timeout=15_000)
            page.get_by_text("Today's Daily Plan").wait_for(timeout=15_000)
            _assert_web_storage_empty(page)

            # 3. Goal setup (/student/goal) -> pick 45 min preset & save
            page.get_by_role("link", name="Goal & Daily Budget").click()
            page.wait_for_url("**/student/goal", timeout=15_000)
            page.get_by_role("button", name="45 min").click()
            page.get_by_role("button", name="Save goal & daily budget").click()
            page.get_by_text("Goal & 45-minute daily budget saved").wait_for(timeout=15_000)
            _assert_web_storage_empty(page)

            # 4. Baseline Diagnostic Start Screen & Launch
            page.get_by_role("link", name="Baseline Diagnostic").click()
            page.wait_for_url("**/student/diagnostic", timeout=15_000)
            page.get_by_text("Your university sees only group summaries").wait_for(timeout=15_000)
            page.get_by_text("This content is still being reviewed. Do not rely on it yet.").wait_for(timeout=15_000)
            assert page.locator('[role="timer"]').count() == 0, "Unexpected countdown timer on baseline diagnostic"

            page.get_by_role("button", name="Start baseline diagnostic").click()
            page.get_by_text("Question 1 of 24").wait_for(timeout=15_000)
            assert page.locator('[role="timer"]').count() == 0, "Unexpected countdown timer during active diagnostic"

            # 5. Answer Q1 & Q2, advance to Q3 (cursor index 2), confirm saved to server before refresh
            with page.expect_response(lambda r: "/save" in r.url and r.status == 200):
                page.locator("fieldset input[type='radio']").first.click()
            with page.expect_response(lambda r: "/save" in r.url and r.status == 200):
                page.get_by_role("button", name="Next question").click()
            page.get_by_text("Question 2 of 24").wait_for(timeout=15_000)

            with page.expect_response(lambda r: "/save" in r.url and r.status == 200):
                page.locator("fieldset input[type='radio']").first.click()
            with page.expect_response(
                lambda r: "/save" in r.url
                and r.status == 200
                and json.loads(r.text()).get("current_question_index") == 2
            ):
                page.get_by_role("button", name="Next question").click()
            page.get_by_text("Question 3 of 24").wait_for(timeout=15_000)
            page.get_by_text("2 of 24 answered").wait_for(timeout=15_000)
            _assert_web_storage_empty(page)

            # 6. Refresh page mid-way -> silent HttpOnly cookie refresh + server cursor resume at Question 3!
            page.reload(wait_until="domcontentloaded")
            page.get_by_text("Question 3 of 24").wait_for(timeout=20_000)
            page.get_by_text("2 of 24 answered").wait_for(timeout=15_000)
            _assert_web_storage_empty(page)

            # Confirm pre-submit network traffic leaked ZERO answer keys or explanations
            assert pre_submit_leaks == [], f"Pre-submit answer leak detected: {pre_submit_leaks}"

            ram_during = get_ram_gb()
            print(f"RAM DURING E2E (uvicorn + next start + chromium): {ram_during[0]} GB free / {ram_during[1]} GB total")

            # 7. Answer remaining Q3..Q24 and submit
            for q_num in range(3, 25):
                page.get_by_text(f"Question {q_num} of 24").wait_for(timeout=10_000)
                with page.expect_response(lambda r: "/save" in r.url and r.status == 200):
                    page.locator("fieldset input[type='radio']").first.click()
                if q_num < 24:
                    page.get_by_role("button", name="Next question").click()

            submitted_phase = True
            page.get_by_role("button", name="Submit baseline diagnostic").click()
            page.wait_for_url("**/student/diagnostic/results/*", timeout=20_000)

            # 8. Verify Results Page: PROVISIONAL, no readiness score, pillar cards & explanations
            page.get_by_text("a starting estimate, not a verified skill").wait_for(timeout=15_000)
            assert page.get_by_text("PROVISIONAL").count() >= 1
            body_text = page.locator("main").inner_text().lower()
            assert "readiness score" not in body_text
            assert "overall score" not in body_text
            page.get_by_text("Explanation:").first.wait_for(timeout=10_000)
            _assert_web_storage_empty(page)

            # 9. Confirm 409 Retake Cooldown on second start attempt + link back to Today's Plan
            page.get_by_role("link", name="Baseline Diagnostic").click()
            page.wait_for_url("**/student/diagnostic", timeout=15_000)
            page.get_by_role("button", name="Start baseline diagnostic").click()
            page.get_by_text("Retake Cooldown Active").wait_for(timeout=15_000)
            page.get_by_text("Next allowed date:").wait_for(timeout=10_000)
            cooldown_section = page.locator("section").filter(has_text="Retake Cooldown Active")
            back_link = cooldown_section.get_by_role("link", name="Back to Today's Plan")
            assert back_link.get_attribute("href") == "/student/dashboard"
            _assert_web_storage_empty(page)

            context.close()
            browser.close()
        print(
            "Step B E2E PASSED: login -> consent -> goal -> diagnostic -> Q1-Q2 -> reload resume Q3 -> "
            "finish & submit -> PROVISIONAL results -> retake cooldown -> zero storage & zero pre-submit key leaks."
        )
    finally:
        for proc in (frontend_proc, backend_proc):
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
        _cleanup_e2e_tenant(settings.migration_database_url, tid)

    time.sleep(1.5)
    ram_after = get_ram_gb()
    print(f"RAM AFTER E2E (all processes stopped): {ram_after[0]} GB free / {ram_after[1]} GB total")


if __name__ == "__main__":
    main()
