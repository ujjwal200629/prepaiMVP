"""FastAPI application factory and Slice 1.1 health endpoint."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import Settings, get_settings
from app.core.logging import configure_logging
from app.core.middleware import RequestContextAndSecurityMiddleware
from app.db.session import check_db_health


def create_app(settings: Settings | None = None) -> FastAPI:
    """Construct and configure the PrepAI FastAPI application."""
    active_settings = settings or get_settings()
    configure_logging(active_settings.log_level)

    app = FastAPI(title=active_settings.app_name, version="0.1.0")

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

    return app


app = create_app()
