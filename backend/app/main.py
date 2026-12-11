"""FastAPI application factory, auth routes, and minimal RBAC-protected shells."""

from __future__ import annotations

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import Settings, get_settings
from app.core.logging import configure_logging
from app.core.middleware import RequestContextAndSecurityMiddleware
from app.db.session import check_db_health
from app.domains.auth.dependencies import AuthenticatedPrincipal, require_roles
from app.domains.auth.email_sender import ConsoleEmailSender, EmailSender
from app.domains.auth.router import router as auth_router
from app.domains.auth.service import AuditWriteThrottle


def create_app(
    settings: Settings | None = None,
    email_sender: EmailSender | None = None,
) -> FastAPI:
    """Construct and configure the PrepAI FastAPI application."""
    active_settings = settings or get_settings()
    configure_logging(active_settings.log_level)

    app = FastAPI(title=active_settings.app_name, version="0.1.0")
    app.state.settings = active_settings
    app.state.email_sender = email_sender or ConsoleEmailSender()
    app.state.audit_throttle = AuditWriteThrottle(
        max_events=active_settings.audit_failed_login_max_per_window,
        window_seconds=active_settings.audit_failed_login_window_seconds,
    )

    @app.exception_handler(HTTPException)
    async def structured_http_exception_handler(
        request: Request, exc: HTTPException
    ) -> JSONResponse:
        if isinstance(exc.detail, dict) and "error" in exc.detail:
            return JSONResponse(status_code=exc.status_code, content=exc.detail)
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": f"HTTP_{exc.status_code}",
                    "message": str(exc.detail),
                    "request_id": getattr(request.state, "request_id", ""),
                }
            },
        )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=active_settings.cors_allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            active_settings.csrf_header_name,
            "X-Request-ID",
        ],
    )
    app.add_middleware(RequestContextAndSecurityMiddleware)

    app.include_router(auth_router)

    @app.get("/api/v1/health")
    def health(request: Request) -> JSONResponse:
        """Return full diagnostics in development; minimal status outside development."""
        db_ok, db_role = check_db_health()
        status_str = "ok" if db_ok else "degraded"
        status_code = 200 if db_ok else 503

        if active_settings.app_env == "development":
            payload: dict[str, object] = {
                "status": status_str,
                "db_connected": db_ok,
                "db_role": db_role,
                "pgvector_status": "deferred_phase_2",
                "outbox_worker_status": "deferred",
                "request_id": getattr(request.state, "request_id", ""),
            }
        else:
            payload = {"status": status_str}

        return JSONResponse(status_code=status_code, content=payload)

    @app.get("/api/v1/university/overview")
    def university_overview(
        principal: AuthenticatedPrincipal = Depends(
            require_roles("university_staff", "university_admin")
        ),
    ) -> dict[str, object]:
        """Minimal RBAC-gated University Portal shell (SIMULATED)."""
        return {
            "simulated": True,
            "tenant_id": str(principal.tenant_id),
            "role": principal.role,
            "readiness_summary": "SIMULATED_SHELL",
        }

    @app.get("/api/v1/admin/tenants")
    def admin_tenants(
        principal: AuthenticatedPrincipal = Depends(require_roles("super_admin")),
    ) -> dict[str, object]:
        """Minimal RBAC-gated Super Admin Portal shell (SIMULATED)."""
        return {
            "simulated": True,
            "actor_id": str(principal.user_id),
            "role": principal.role,
            "tenants_summary": "SIMULATED_SHELL",
        }

    return app


app = create_app()
