"""FastAPI application factory, auth routes, and minimal RBAC-protected shells."""

from __future__ import annotations

import logging
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from alembic.config import Config as AlembicConfig
from alembic.script import ScriptDirectory
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import create_engine, text

from app.core.config import Settings, get_settings
from app.core.logging import configure_logging
from app.core.middleware import RequestContextAndSecurityMiddleware
from app.core.rate_limit import InMemoryRateLimiter
from app.db.platform import enter_platform_admin_context, get_platform_engine
from app.db.session import check_db_health
from app.domains.ai.mock_provider import MockProvider
from app.domains.ai.provider import LLMProvider
from app.domains.ai.router import router as ai_router
from app.domains.ai.usage import InMemoryUsageRecorder
from app.domains.auth.dependencies import AuthenticatedPrincipal, require_roles
from app.domains.auth.email_sender import ConsoleEmailSender, EmailSender
from app.domains.auth.router import invites_router
from app.domains.auth.router import router as auth_router
from app.domains.auth.service import AuditWriteThrottle
from app.domains.consents.router import require_required_consents
from app.domains.consents.router import router as consents_router
from app.domains.learning.router import student_router as student_learning_router
from app.domains.learning.router import university_router as university_learning_router


startup_logger = logging.getLogger("prepai.startup")
BACKEND_ROOT = Path(__file__).resolve().parents[1]


def _read_db_alembic_heads(migration_database_url: str) -> list[str]:
    """Read current applied Alembic revision(s) using the migration connection."""
    engine = create_engine(migration_database_url, future=True)
    try:
        with engine.connect() as conn:
            return [str(v) for v in conn.execute(text("SELECT version_num FROM alembic_version")).scalars().all()]
    finally:
        engine.dispose()


def check_dev_migration_currency(settings: Settings) -> str | None:
    """In development startup, warn loudly if DB revision trails local Alembic code head."""
    if settings.app_env != "development":
        return None
    try:
        cfg = AlembicConfig(str(BACKEND_ROOT / "alembic.ini"))
        cfg.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
        code_heads = sorted(ScriptDirectory.from_config(cfg).get_heads())
        db_heads = sorted(_read_db_alembic_heads(settings.migration_database_url))
    except Exception as exc:
        msg = (
            f"WARNING: Could not verify Alembic migration currency in development ({exc}). "
            "Run: alembic upgrade head"
        )
        startup_logger.warning(msg)
        print(msg, file=sys.stderr, flush=True)
        return msg

    if set(db_heads) != set(code_heads):
        msg = (
            f"WARNING: Database migration version is behind code! "
            f"db_version={db_heads or ['<empty>']} expected_head={code_heads}. "
            f"Run: alembic upgrade head"
        )
        startup_logger.warning(msg)
        print(f"\n{'=' * 72}\n{msg}\n{'=' * 72}\n", file=sys.stderr, flush=True)
        return msg
    return None


class UniversityOverviewResponse(BaseModel):
    """Typed aggregate-only university shell response (no per-student data)."""

    simulated: bool
    tenant_id: str
    role: str
    readiness_summary: str


def create_app(
    settings: Settings | None = None,
    email_sender: EmailSender | None = None,
    llm_provider: LLMProvider | None = None,
) -> FastAPI:
    """Construct and configure the PrepAI FastAPI application."""
    active_settings = settings or get_settings()
    configure_logging(active_settings.log_level)

    @asynccontextmanager
    async def lifespan(app_instance: FastAPI):
        app_instance.state.migration_warning = check_dev_migration_currency(active_settings)
        yield

    app = FastAPI(title=active_settings.app_name, version="0.1.0", lifespan=lifespan)
    app.state.settings = active_settings
    app.state.migration_warning = None
    app.state.email_sender = email_sender or ConsoleEmailSender()
    app.state.llm_provider = llm_provider or MockProvider()
    app.state.llm_usage_recorder = InMemoryUsageRecorder()
    app.state.rate_limiter = InMemoryRateLimiter()
    app.state.audit_throttle = AuditWriteThrottle(
        max_events=active_settings.audit_failed_login_max_per_window,
        window_seconds=active_settings.audit_failed_login_window_seconds,
    )

    @app.exception_handler(HTTPException)
    async def structured_http_exception_handler(
        request: Request, exc: HTTPException
    ) -> JSONResponse:
        if isinstance(exc.detail, dict) and "error" in exc.detail:
            return JSONResponse(
                status_code=exc.status_code,
                content=exc.detail,
                headers=exc.headers,
            )
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": f"HTTP_{exc.status_code}",
                    "message": str(exc.detail),
                    "request_id": getattr(request.state, "request_id", ""),
                }
            },
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def structured_validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """Return generic structured 422 envelope without reflecting raw payload inputs (e.g. email batches)."""
        del exc
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Invalid request payload.",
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
    app.include_router(invites_router)
    app.include_router(consents_router)
    app.include_router(ai_router)
    app.include_router(student_learning_router)
    app.include_router(university_learning_router)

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
                "migration_warning": getattr(request.app.state, "migration_warning", None),
                "request_id": getattr(request.state, "request_id", ""),
            }
        else:
            payload = {"status": status_str}

        return JSONResponse(status_code=status_code, content=payload)

    @app.get("/api/v1/student/dashboard")
    def student_dashboard(
        principal: AuthenticatedPrincipal = Depends(require_required_consents),
    ) -> dict[str, object]:
        """Consent-gated Student Portal entrypoint; exposes debug AI card only in development."""
        is_dev = active_settings.app_env == "development"
        return {
            "simulated": False,
            "show_ai_provider_status": is_dev,
            "user_id": str(principal.user_id),
            "tenant_id": str(principal.tenant_id),
            "role": principal.role,
            "dashboard": "PHASE2_ACTIVE",
        }

    @app.get("/api/v1/university/overview", response_model=UniversityOverviewResponse)
    def university_overview(
        principal: AuthenticatedPrincipal = Depends(
            require_roles("university_staff", "university_admin")
        ),
    ) -> UniversityOverviewResponse:
        """Minimal RBAC-gated University Portal shell (SIMULATED)."""
        return UniversityOverviewResponse(
            simulated=True,
            tenant_id=str(principal.tenant_id),
            role=principal.role,
            readiness_summary="SIMULATED_SHELL",
        )

    @app.get("/api/v1/admin/tenants")
    def admin_tenants(
        principal: AuthenticatedPrincipal = Depends(require_roles("super_admin")),
    ) -> dict[str, object]:
        """Audited Super Admin tenant listing queried exclusively via prepai_platform (SIMULATED shell)."""
        platform_engine = get_platform_engine(active_settings.platform_database_url)
        with enter_platform_admin_context(
            actor_user_id=principal.user_id,
            platform_tenant_id=principal.tenant_id,
            target_tenant_id=principal.tenant_id,
            action="list_tenants",
            reason="Super admin tenant directory view",
            platform_engine=platform_engine,
        ) as conn:
            db_role = conn.execute(text("SELECT current_user")).scalar_one()
            rows = conn.execute(
                text(
                    "SELECT id, slug, name, status, is_platform "
                    "FROM tenants ORDER BY created_at ASC"
                )
            ).mappings().all()

        return {
            "simulated": True,
            "actor_id": str(principal.user_id),
            "role": principal.role,
            "db_role": db_role,
            "tenants": [
                {
                    "id": str(r["id"]),
                    "slug": r["slug"],
                    "name": r["name"],
                    "status": r["status"],
                    "is_platform": bool(r["is_platform"]),
                }
                for r in rows
            ],
        }

    return app


app = create_app()
