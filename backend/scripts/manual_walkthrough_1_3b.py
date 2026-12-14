"""Manual HTTP walkthrough for Slice 1.3b auth, console OTP, consent gate, dashboard, refresh, and logout.

Step 1 (always run migrations first in development):
    cd d:\\prepaiMVP\\backend
    d:\\prepaiMVP\\.venv\\Scripts\\alembic.exe upgrade head

Step 2 — Run standalone (spins up an ephemeral localhost uvicorn server + temporary tenant):
    d:\\prepaiMVP\\.venv\\Scripts\\python.exe scripts\\manual_walkthrough_1_3b.py

Or against an already-running local uvicorn server (`APP_ENV=development` on 127.0.0.1:8000):
    d:\\prepaiMVP\\.venv\\Scripts\\python.exe scripts\\manual_walkthrough_1_3b.py --base-url http://127.0.0.1:8000 --tenant-slug <slug>
"""

from __future__ import annotations

import argparse
import io
import logging
import re
import socket
import sys
import threading
import time
import uuid
from pathlib import Path

import httpx
import uvicorn
from sqlalchemy import create_engine, text

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from app.db.session import set_tenant_context
from app.main import create_app


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _seed_walkthrough_tenant(migrator_url: str) -> tuple[uuid.UUID, str, str]:
    tid = uuid.uuid4()
    slug = f"walk-{tid.hex[:8]}"
    domain = f"{slug}.edu.in"
    engine = create_engine(migrator_url, future=True)
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO tenants (id, slug, name, allowed_domains) "
                    "VALUES (:id, :slug, :name, :domains)"
                ),
                {
                    "id": str(tid),
                    "slug": slug,
                    "name": f"Walkthrough Uni {slug}",
                    "domains": [domain],
                },
            )
    finally:
        engine.dispose()
    return tid, slug, domain


def _cleanup_walkthrough_tenant(migrator_url: str, tid: uuid.UUID) -> None:
    engine = create_engine(migrator_url, future=True)
    try:
        with engine.begin() as conn:
            set_tenant_context(conn, tid)
            for tbl in ("audit_logs", "consent_records", "invites", "email_otps", "refresh_sessions", "memberships", "users"):
                conn.execute(text(f"DELETE FROM {tbl} WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})
    finally:
        engine.dispose()


def run_walkthrough(*, base_url: str, tenant_slug: str, domain: str, log_buffer: io.StringIO | None) -> None:
    """Execute full student onboarding -> consent -> dashboard -> refresh -> logout HTTP walkthrough."""
    origin = "http://localhost:3000"
    email = f"demo.student@{domain}"
    password = "StrongWalkthroughPassword123!"

    with httpx.Client(base_url=base_url, timeout=15.0) as client:
        # 1. Self-register student on allowlisted domain
        r_reg = client.post(
            "/api/v1/auth/register",
            json={
                "tenant_slug": tenant_slug,
                "email": email,
                "full_name": "Demo Student",
                "password": password,
            },
        )
        print(f"1. POST /api/v1/auth/register -> {r_reg.status_code} {r_reg.json()}")
        assert r_reg.status_code == 202

        # 2. Extract SIMULATED OTP from console output (or prompt interactively)
        if log_buffer is not None:
            deadline = time.monotonic() + 3.0
            otp_code = ""
            while time.monotonic() < deadline:
                match = re.search(r"\[SIMULATED EMAIL\].*otp=(\d{6})", log_buffer.getvalue())
                if match:
                    otp_code = match.group(1)
                    print(f"2. Console email line captured: {match.group(0)}")
                    break
                time.sleep(0.05)
            assert otp_code, "Expected SIMULATED OTP in console output!"
        else:
            otp_code = input("2. Enter 6-digit OTP printed in uvicorn console logs: ").strip()

        # 3. Verify email OTP
        r_otp = client.post(
            "/api/v1/auth/verify-otp",
            json={"tenant_slug": tenant_slug, "email": email, "otp_code": otp_code},
        )
        print(f"3. POST /api/v1/auth/verify-otp -> {r_otp.status_code} {r_otp.json()}")
        assert r_otp.status_code == 200

        # 4. Login (JWT kept in memory; refresh cookie HttpOnly + CSRF cookie issued)
        r_login = client.post(
            "/api/v1/auth/login",
            json={"tenant_slug": tenant_slug, "email": email, "password": password},
        )
        assert r_login.status_code == 200
        access_token = r_login.json()["access_token"]
        csrf_token = r_login.cookies["prepai_csrf"]
        print(
            f"4. POST /api/v1/auth/login -> {r_login.status_code} "
            f"(expires_in={r_login.json()['expires_in']}s, cookies={list(r_login.cookies.keys())})"
        )

        # 5. Protected dashboard blocked prior to required core_analytics consent
        auth_headers = {"Authorization": f"Bearer {access_token}"}
        r_dash_blocked = client.get("/api/v1/student/dashboard", headers=auth_headers)
        print(f"5. GET /api/v1/student/dashboard (pre-consent) -> {r_dash_blocked.status_code} {r_dash_blocked.json()}")
        assert r_dash_blocked.status_code == 403

        # 6. Record required core_analytics consent (append-only)
        r_consent = client.post(
            "/api/v1/student/consent",
            headers=auth_headers,
            json={"purpose": "core_analytics", "granted": True},
        )
        print(f"6. POST /api/v1/student/consent -> {r_consent.status_code} {r_consent.json()}")
        assert r_consent.status_code == 201

        # 7. Dashboard now unlocked
        r_dash_ok = client.get("/api/v1/student/dashboard", headers=auth_headers)
        print(f"7. GET /api/v1/student/dashboard (post-consent) -> {r_dash_ok.status_code} {r_dash_ok.json()}")
        assert r_dash_ok.status_code == 200

        # 8. Refresh session using cookie + Origin + signed X-CSRF-Token
        r_refresh = client.post(
            "/api/v1/auth/refresh",
            headers={"Origin": origin, "X-CSRF-Token": csrf_token},
        )
        assert r_refresh.status_code == 200
        csrf_after_refresh = r_refresh.cookies.get("prepai_csrf", csrf_token)
        print(f"8. POST /api/v1/auth/refresh -> {r_refresh.status_code} (new access_token issued, rotated cookie)")

        # 9. Logout with Origin + X-CSRF-Token
        r_logout = client.post(
            "/api/v1/auth/logout",
            headers={"Origin": origin, "X-CSRF-Token": csrf_after_refresh},
        )
        print(f"9. POST /api/v1/auth/logout -> {r_logout.status_code} {r_logout.json()}")
        assert r_logout.status_code == 200

        # 10. Confirm cookies cleared and subsequent refresh fails cleanly
        r_post_logout = client.post(
            "/api/v1/auth/refresh",
            headers={"Origin": origin, "X-CSRF-Token": csrf_after_refresh},
        )
        print(f"10. POST /api/v1/auth/refresh (post-logout) -> {r_post_logout.status_code} {r_post_logout.json()}")
        assert r_post_logout.status_code in (401, 403)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run manual HTTP walkthrough for Slice 1.3b.")
    parser.add_argument("--base-url", default="", help="Existing local API URL (e.g. http://127.0.0.1:8000)")
    parser.add_argument("--tenant-slug", default="", help="Existing allowlisted tenant slug when --base-url is set")
    parser.add_argument("--domain", default="", help="Email domain allowed by --tenant-slug")
    args = parser.parse_args()

    settings = get_settings()
    if settings.app_env != "development":
        raise SystemExit(
            f"Refusing manual walkthrough: APP_ENV must equal 'development' (got {settings.app_env!r})."
        )

    if args.base_url:
        if not args.tenant_slug or not args.domain:
            raise SystemExit("--tenant-slug and --domain are required with --base-url")
        run_walkthrough(
            base_url=args.base_url.rstrip("/"),
            tenant_slug=args.tenant_slug,
            domain=args.domain,
            log_buffer=None,
        )
        return

    tid, slug, domain = _seed_walkthrough_tenant(settings.migration_database_url)
    port = _find_free_port()
    log_buffer = io.StringIO()
    handler = logging.StreamHandler(log_buffer)
    handler.setLevel(logging.INFO)
    email_logger = logging.getLogger("prepai.email")
    email_logger.addHandler(handler)

    app = create_app(settings=settings)
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    try:
        while not server.started:
            time.sleep(0.05)
        print(f"Walkthrough server bound to http://127.0.0.1:{port} (tenant={slug})")
        run_walkthrough(
            base_url=f"http://127.0.0.1:{port}",
            tenant_slug=slug,
            domain=domain,
            log_buffer=log_buffer,
        )
    finally:
        server.should_exit = True
        thread.join(timeout=5.0)
        email_logger.removeHandler(handler)
        _cleanup_walkthrough_tenant(settings.migration_database_url, tid)
        print("Walkthrough teardown and tenant cleanup completed.")


if __name__ == "__main__":
    main()
