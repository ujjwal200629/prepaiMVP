"""FastAPI application factory and Slice 1.1 health endpoint."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.middleware import RequestContextAndSecurityMiddleware
from app.db.session import check_db_health


def create_app() -> FastAPI:
    """Construct and configure the PrepAI FastAPI application."""
    settings = get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(title=settings.app_name, version="0.1.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", settings.csrf_header_name, "X-Request-ID"],
    )
    app.add_middleware(RequestContextAndSecurityMiddleware)

    @app.get("/api/v1/health")
    def health(request: Request) -> JSONResponse:
        """Return DB connectivity, active runtime role, and deferred service markers."""
        db_ok, db_role = check_db_health()
        payload = {
            "status": "ok" if db_ok else "degraded",
            "db_connected": db_ok,
            "db_role": db_role,
            "pgvector_status": "deferred_phase_2",
            "outbox_worker_status": "deferred",
            "request_id": getattr(request.state, "request_id", ""),
        }
        return JSONResponse(status_code=200 if db_ok else 503, content=payload)

    return app


app = create_app()
