"""Standalone Playwright E2E walkthrough for Slice 1.4 (localhost only, browser cache on D:).

Covers:
  1. Direct /api/* proxy checks through live Next.js (`Origin` missing -> 403 on refresh/logout; /openapi.json -> 404).
  2. Browser flow: /register -> console OTP -> /verify-otp -> /login -> /student/consent ->
     /student/dashboard (SIMULATED + MockProvider) -> Silent Refresh -> Sign out -> guard redirect.
  3. Confirms localStorage and sessionStorage stay completely empty of tokens.

Usage (run ALONE with other apps/servers stopped):
    $env:PLAYWRIGHT_BROWSERS_PATH="D:\\caches\\ms-playwright"
    d:\\prepaiMVP\\.venv\\Scripts\\python.exe backend\\scripts\\e2e_slice_1_4_browser.py
"""

from __future__ import annotations

import ctypes
import os
import queue
import re
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

import httpx
from playwright.sync_api import sync_playwright
from sqlalchemy import create_engine, text

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
FRONTEND_DIR = ROOT_DIR / "frontend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from app.db.session import set_tenant_context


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


def _seed_e2e_tenant(migrator_url: str) -> tuple[uuid.UUID, str, str]:
    tid = uuid.uuid4()
    slug = f"e2e-{tid.hex[:8]}"
    domain = f"{slug}.edu.in"
    engine = create_engine(migrator_url, future=True)
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO tenants (id, slug, name, allowed_domains) "
                    "VALUES (:id, :slug, :name, :domains)"
                ),
                {"id": str(tid), "slug": slug, "name": f"E2E Uni {slug}", "domains": [domain]},
            )
    finally:
        engine.dispose()
    return tid, slug, domain


def _cleanup_e2e_tenant(migrator_url: str, tid: uuid.UUID) -> None:
    engine = create_engine(migrator_url, future=True)
    try:
        with engine.begin() as conn:
            set_tenant_context(conn, tid)
            for tbl in ("audit_logs", "consent_records", "invites", "email_otps", "refresh_sessions", "memberships", "users"):
                conn.execute(text(f"DELETE FROM {tbl} WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})
    finally:
        engine.dispose()


def _pump_output(stream, out_queue: queue.Queue[str]) -> None:
    for raw in iter(stream.readline, ""):
        out_queue.put(raw)
    stream.close()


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


def main() -> None:
    os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", r"D:\caches\ms-playwright")
    os.chdir(BACKEND_DIR)
    if not (FRONTEND_DIR / ".next").exists():
        raise SystemExit("Run `npm run build` in frontend/ before standalone E2E (`next start`).")

    settings = get_settings()
    if settings.app_env != "development":
        raise SystemExit(f"E2E expects APP_ENV=development for local console OTP capture, got {settings.app_env!r}.")
    assert "http://localhost:3000" in settings.cors_allowed_origins

    ram_before = get_ram_gb()
    print(f"RAM before starting E2E stack: {ram_before[0]} GB free / {ram_before[1]} GB total")

    tid, slug, domain = _seed_e2e_tenant(settings.migration_database_url)
    email = f"student@{domain}"
    password = "StrongE2EPassword123!"
    log_q: queue.Queue[str] = queue.Queue()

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
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    threading.Thread(target=_pump_output, args=(backend_proc.stdout, log_q), daemon=True).start()

    next_bin = FRONTEND_DIR / "node_modules" / "next" / "dist" / "bin" / "next"
    frontend_proc = subprocess.Popen(
        ["node", str(next_bin), "start", "-p", "3000", "-H", "localhost"],
        cwd=str(FRONTEND_DIR),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        _wait_http("http://127.0.0.1:8000/api/v1/health")
        _wait_http("http://localhost:3000/")

        # 1. Verify Next /api/* proxy bounds + missing-Origin rejection directly through proxy
        with httpx.Client(base_url="http://localhost:3000", timeout=10.0) as client:
            assert client.get("/openapi.json").status_code == 404
            csrf_res = client.get("/api/v1/auth/csrf")
            assert csrf_res.status_code == 200
            csrf_val = csrf_res.json()["csrf_token"]
            for ep in ("/api/v1/auth/refresh", "/api/v1/auth/logout"):
                r_no_orig = client.post(ep, headers={"X-CSRF-Token": csrf_val})
                assert r_no_orig.status_code == 403, f"Expected 403 without Origin on {ep}, got {r_no_orig.status_code}"
                assert r_no_orig.json()["error"]["code"] == "CSRF_ORIGIN_INVALID"
        print("Proxy bounds verified: /openapi.json -> 404; /refresh & /logout without Origin -> 403.")

        # 2. Browser flow via Playwright Chromium on D:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context()
            page = context.new_page()

            # Register
            page.goto("http://localhost:3000/register", wait_until="domcontentloaded")
            page.get_by_label("Institution Slug").fill(slug)
            page.get_by_label("Full Name").fill("E2E Student")
            page.get_by_label("University Email").fill(email)
            page.get_by_label("Password (min 12 characters)").fill(password)
            page.get_by_role("button", name="Create account").click()
            page.get_by_text("If eligible, a verification code has been sent.").wait_for(timeout=15_000)

            otp_code = ""
            deadline = time.monotonic() + 8.0
            while time.monotonic() < deadline and not otp_code:
                try:
                    line = log_q.get(timeout=0.1)
                except queue.Empty:
                    continue
                m = re.search(r"\[SIMULATED EMAIL\].*otp=(\d{6})", line)
                if m:
                    otp_code = m.group(1)
            assert otp_code, "Failed to capture SIMULATED OTP from uvicorn console output"

            # Verify OTP
            page.get_by_role("link", name="Continue to Verify OTP →").click()
            page.get_by_label("Verification Code").fill(otp_code)
            page.get_by_role("button", name="Verify code").click()
            page.get_by_text("Email verified cleanly.").wait_for(timeout=15_000)

            # Login -> redirects to /student/dashboard -> redirects to /student/consent (403 CONSENT_REQUIRED)
            page.get_by_role("link", name="Proceed to Sign in →").click()
            page.get_by_label("Institution Slug").fill(slug)
            page.get_by_label("Email").fill(email)
            page.get_by_label("Password").fill(password)
            page.get_by_role("button", name="Sign in").click()
            page.wait_for_url("**/student/consent", timeout=25_000)
            page.get_by_text("Onboarding Privacy Controls").wait_for(timeout=15_000)

            # Confirm access token never leaked into Web Storage
            assert page.evaluate("window.localStorage.length") == 0
            assert page.evaluate("window.sessionStorage.length") == 0

            # Accept required core_analytics -> unlock dashboard
            page.get_by_role("button", name="Accept").first.click()
            dash_link = page.get_by_role("link", name="Open Student Dashboard →")
            dash_link.wait_for(timeout=15_000)
            dash_link.click()
            page.wait_for_url("**/student/dashboard", timeout=15_000)
            page.get_by_text("Data Analyst Track").wait_for(timeout=15_000)
            page.get_by_text("SIMULATED SHELL").wait_for(timeout=15_000)

            # Silent refresh with CSRF verified
            page.get_by_role("button", name="Silent Refresh").click()
            page.get_by_text("Session refreshed (CSRF verified)").wait_for(timeout=15_000)

            ram_peak = get_ram_gb()
            print(f"RAM during active E2E (uvicorn + next start + chromium): {ram_peak[0]} GB free / {ram_peak[1]} GB total")

            # Logout & confirm session invalidated
            page.get_by_role("button", name="Sign out").click()
            page.wait_for_url("**/login", timeout=15_000)
            page.goto("http://localhost:3000/student/dashboard", wait_until="domcontentloaded")
            page.wait_for_url("**/login", timeout=15_000)

            context.close()
            browser.close()
        print("E2E browser walkthrough PASSED: register -> OTP -> login -> consent -> dashboard -> refresh -> logout.")
    finally:
        for proc in (frontend_proc, backend_proc):
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
        _cleanup_e2e_tenant(settings.migration_database_url, tid)

    time.sleep(1.0)
    ram_after = get_ram_gb()
    print(f"RAM after stopping all E2E processes: {ram_after[0]} GB free / {ram_after[1]} GB total")


if __name__ == "__main__":
    main()
