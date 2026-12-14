"""Standalone Playwright E2E walkthrough for Phase 2 Step E (Synthetic Demo Experience, localhost only).

Covers in one standalone flow (low-RAM single-run harness, browser cache on D:):
  1. Ensure Alembic is at head and seed isolated synthetic demo cohort (APP_ENV=development only)
  2. Login as demo university_admin -> /university/dashboard:
     - Confirm visible SYNTHETIC DEMO DATA badge & banner
     - Confirm visible completion denominator & unassigned-student note
     - Confirm visible 'hidden to protect privacy' cells including MECH (n=3<5) & complementary ECE
  3. Open /university/invites:
     - Confirm SYNTHETIC DEMO DATA banner + initial counts
     - Send an invite (student + CSE + Batch 2027), confirm Pending count increments
     - Revoke the pending invite, confirm Pending returns to 0 and Revoked becomes 1
  4. Sign out and login as demo university_staff -> /university/dashboard:
     - Confirm read-only view (read-only banner, zero admin forms or invite link)
     - Confirm SYNTHETIC DEMO DATA + privacy suppression cells still visible
  5. Confirm localStorage and sessionStorage remain completely empty at every checkpoint
  6. Stop all servers, delete demo cohort via single command (`scripts/seed_synthetic_cohort.py --delete`),
     confirm zero leftover DB rows, and report RAM BEFORE / DURING / AFTER.

Usage (run ALONE with other heavy apps/servers closed):
    $env:PLAYWRIGHT_BROWSERS_PATH="D:\\caches\\ms-playwright"
    d:\\prepaiMVP\\.venv\\Scripts\\python.exe backend\\scripts\\e2e_phase2_demo_experience_browser.py
"""

from __future__ import annotations

import ctypes
import os
import secrets
import subprocess
import sys
import time
from pathlib import Path

import httpx
from playwright.sync_api import Page, sync_playwright
from sqlalchemy import create_engine, text

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
FRONTEND_DIR = ROOT_DIR / "frontend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from scripts.seed_synthetic_cohort import (
    DEMO_TENANT_SLUG,
    delete_synthetic_cohort,
    seed_synthetic_cohort,
)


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


def _wait_http(url: str, timeout_seconds: float = 40.0) -> None:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        try:
            resp = httpx.get(url, timeout=2.0)
            if resp.status_code < 500:
                return
        except Exception:
            pass
        time.sleep(0.5)
    raise RuntimeError(f"Service failed to respond at {url} within {timeout_seconds}s")


def _assert_web_storage_empty(page: Page) -> None:
    sizes = page.evaluate(
        "() => ({ local: window.localStorage.length, session: window.sessionStorage.length })"
    )
    assert sizes["local"] == 0, f"Unexpected localStorage keys found: {sizes}"
    assert sizes["session"] == 0, f"Unexpected sessionStorage keys found: {sizes}"


def _stop_process(proc: subprocess.Popen[bytes] | None) -> None:
    if proc is None:
        return
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=8.0)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5.0)


def main() -> None:
    os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", r"D:\caches\ms-playwright")
    ram_before = get_ram_gb()
    print(f"RAM BEFORE: {ram_before[0]} GB free / {ram_before[1]} GB total")

    settings = get_settings()
    if settings.app_env != "development":
        raise RuntimeError(
            f"Demo E2E script requires APP_ENV=development (got {settings.app_env!r})."
        )

    venv_dir = Path(sys.executable).parent
    alembic_bin = venv_dir / "alembic.exe"
    uvicorn_bin = venv_dir / "uvicorn.exe"
    next_bin = FRONTEND_DIR / "node_modules" / "next" / "dist" / "bin" / "next"

    # Ensure dev DB schema is cleanly at Alembic head
    subprocess.run(
        [str(alembic_bin), "upgrade", "head"],
        cwd=str(BACKEND_DIR),
        check=True,
    )

    # Clean up any leftover demo cohort prior to seeding fresh
    delete_synthetic_cohort(
        app_env=settings.app_env,
        migration_database_url=settings.migration_database_url,
    )

    ephemeral_password = f"Demo-{secrets.token_urlsafe(12)}!9a"
    seed_summary = seed_synthetic_cohort(
        app_env=settings.app_env,
        migration_database_url=settings.migration_database_url,
        demo_password=ephemeral_password,
    )
    print(
        f"Seeded synthetic demo cohort: slug={seed_summary['tenant_slug']} "
        f"students={seed_summary['students_created']} "
        f"submitted_diagnostics={seed_summary['submitted_diagnostics']}"
    )

    backend_proc: subprocess.Popen[bytes] | None = None
    frontend_proc: subprocess.Popen[bytes] | None = None

    try:
        backend_proc = subprocess.Popen(
            [
                str(uvicorn_bin),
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
        frontend_proc = subprocess.Popen(
            ["node", str(next_bin), "start", "-p", "3000", "-H", "localhost"],
            cwd=str(FRONTEND_DIR),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        _wait_http("http://127.0.0.1:8000/api/v1/health")
        _wait_http("http://localhost:3000/")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context()
            page = context.new_page()

            # 1. Login as demo university_admin -> /university/dashboard
            page.goto("http://localhost:3000/login", wait_until="domcontentloaded")
            page.get_by_label("Institution Slug").fill(DEMO_TENANT_SLUG)
            page.get_by_label("Email").fill(str(seed_summary["admin_email"]))
            page.get_by_label("Password").fill(ephemeral_password)
            page.get_by_role("button", name="Sign in").click()
            page.wait_for_url("**/university/dashboard", timeout=20_000)

            # Assert SYNTHETIC DEMO DATA badge + banner
            assert page.get_by_text("SYNTHETIC DEMO DATA", exact=True).count() >= 2, (
                "Expected visible SYNTHETIC DEMO DATA badge and banner on university dashboard"
            )
            page.locator('[role="note"]').filter(
                has_text="This isolated tenant contains synthetic development accounts"
            ).wait_for(timeout=15_000)

            # Assert denominator + unassigned-student note
            page.get_by_text(
                "Completion denominator includes all active, email-verified students registered in your institution"
            ).wait_for(timeout=15_000)
            page.get_by_text(
                "Students without an assigned department or batch appear only in Overall Institution totals."
            ).wait_for(timeout=15_000)

            # Assert visible 'hidden to protect privacy' cells including MECH (n=3<5) & complementary ECE
            page.get_by_text("Mechanical Engineering").first.wait_for(timeout=15_000)
            mech_hidden = page.locator("li", has_text="Mechanical Engineering").filter(
                has_text="hidden to protect privacy"
            )
            assert mech_hidden.count() >= 1, (
                "Expected MECH (Mechanical Engineering, n=3) row to display 'hidden to protect privacy'"
            )
            ece_hidden = page.locator("li", has_text="Electronics Engineering").filter(
                has_text="hidden to protect privacy"
            )
            assert ece_hidden.count() >= 1, (
                "Expected complementary suppression on ECE (Electronics Engineering)"
            )
            assert page.get_by_text("hidden to protect privacy").count() >= 2
            _assert_web_storage_empty(page)

            ram_during = get_ram_gb()
            print(
                f"RAM DURING (uvicorn + next start + chromium): "
                f"{ram_during[0]} GB free / {ram_during[1]} GB total"
            )

            # 2. Navigate to /university/invites -> verify counts -> send invite -> revoke invite
            page.get_by_role("link", name="Manage Invites →").click()
            page.wait_for_url("**/university/invites", timeout=15_000)
            page.locator('[role="note"]').filter(has_text="SYNTHETIC DEMO DATA").wait_for(timeout=15_000)
            page.get_by_test_id("invite-count-pending").wait_for(timeout=15_000)
            page.wait_for_function(
                "() => (document.querySelector('#invite-dept')?.options.length || 0) > 1 "
                "&& (document.querySelector('#invite-batch')?.options.length || 0) > 1",
                timeout=15_000,
            )

            assert page.get_by_test_id("invite-count-pending").inner_text().strip() == "0"
            assert page.get_by_test_id("invite-count-accepted").inner_text().strip() == "0"
            assert page.get_by_test_id("invite-count-revoked").inner_text().strip() == "0"
            assert page.get_by_test_id("invite-count-expired").inner_text().strip() == "0"

            invite_email = "e2e.invite.target@cohort-demo.example.test"
            page.get_by_label("Recipient email").fill(invite_email)
            page.get_by_label("Department (optional)").select_option(index=1)
            page.get_by_label("Batch (optional)").select_option(index=1)
            page.get_by_role("button", name="Send invite").click()

            page.get_by_text(f"Invite created for {invite_email}").wait_for(timeout=15_000)
            page.wait_for_function(
                "() => document.querySelector('[data-testid=\"invite-count-pending\"]')?.textContent?.trim() === '1'",
                timeout=15_000,
            )
            _assert_web_storage_empty(page)

            page.get_by_role("button", name="Revoke invite").first.click()
            page.get_by_text("Pending invite revoked cleanly.").wait_for(timeout=15_000)
            page.wait_for_function(
                "() => document.querySelector('[data-testid=\"invite-count-pending\"]')?.textContent?.trim() === '0' "
                "&& document.querySelector('[data-testid=\"invite-count-revoked\"]')?.textContent?.trim() === '1'",
                timeout=15_000,
            )
            _assert_web_storage_empty(page)

            # 3. Sign out and log in as demo university_staff -> confirm strictly read-only UI
            page.get_by_role("button", name="Sign out").click()
            page.wait_for_url("**/login", timeout=15_000)
            _assert_web_storage_empty(page)

            page.get_by_label("Institution Slug").fill(DEMO_TENANT_SLUG)
            page.get_by_label("Email").fill(str(seed_summary["staff_email"]))
            page.get_by_label("Password").fill(ephemeral_password)
            page.get_by_role("button", name="Sign in").click()
            page.wait_for_url("**/university/dashboard", timeout=20_000)

            assert page.get_by_text("SYNTHETIC DEMO DATA", exact=True).count() >= 2
            page.locator("li", has_text="Mechanical Engineering").filter(
                has_text="hidden to protect privacy"
            ).first.wait_for(timeout=15_000)
            page.get_by_text(
                "Read-only access: only a University Admin can create departments or batches."
            ).wait_for(timeout=15_000)

            assert page.get_by_role("link", name="Manage Invites →").count() == 0
            assert page.get_by_role("button", name="Create department").count() == 0
            assert page.get_by_role("button", name="Create batch").count() == 0
            assert page.get_by_role("button", name="Assign to cohort").count() == 0
            _assert_web_storage_empty(page)

            context.close()
            browser.close()
    finally:
        _stop_process(frontend_proc)
        _stop_process(backend_proc)
        # 4. Always delete demo cohort using the single CLI command after stopping servers
        del_cmd = [sys.executable, "scripts/seed_synthetic_cohort.py", "--delete"]
        del_proc = subprocess.run(
            del_cmd,
            cwd=str(BACKEND_DIR),
            capture_output=True,
            text=True,
            check=True,
        )
        print(f"CLI delete output: {del_proc.stdout.strip()}")

    engine = create_engine(settings.migration_database_url, future=True)
    try:
        with engine.connect() as conn:
            remaining_tenants = int(
                conn.execute(
                    text("SELECT count(*) FROM tenants WHERE slug = :slug"),
                    {"slug": DEMO_TENANT_SLUG},
                ).scalar_one()
            )
            assert remaining_tenants == 0, (
                f"Expected 0 remaining tenants for {DEMO_TENANT_SLUG!r}, got {remaining_tenants}"
            )
    finally:
        engine.dispose()

    ram_after = get_ram_gb()
    print(f"RAM AFTER (servers stopped + cohort deleted): {ram_after[0]} GB free / {ram_after[1]} GB total")
    print(
        "Demo Experience E2E PASSED: admin dashboard (SYNTHETIC DEMO DATA, MECH/ECE hidden to protect privacy, "
        "denominator/unassigned note) -> /university/invites (send + pending=1 -> revoke + revoked=1) -> "
        "staff read-only -> empty storage -> single-command CLI delete verified (0 remaining rows)."
    )


if __name__ == "__main__":
    main()
