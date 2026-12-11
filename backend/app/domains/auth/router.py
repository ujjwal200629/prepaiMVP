"""FastAPI routes for Slice 1.3a authentication and RBAC-verified /me endpoint."""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.core.config import Settings
from app.db.session import get_runtime_engine
from app.domains.auth.dependencies import (
    AuthenticatedPrincipal,
    get_app_settings,
    get_current_principal,
)
from app.domains.auth.service import (
    InvalidCredentialsError,
    InvalidOtpError,
    InvalidRefreshSessionError,
    login_user,
    logout_refresh_session,
    register_student,
    rotate_refresh_session,
    verify_email_otp,
)


router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    """Self-registration payload for allowlisted tenant domains."""

    tenant_slug: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=5, max_length=320)
    full_name: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=12, max_length=128)


class VerifyOtpRequest(BaseModel):
    """OTP verification payload."""

    tenant_slug: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=5, max_length=320)
    otp_code: str = Field(min_length=6, max_length=12)


class LoginRequest(BaseModel):
    """Tenant-scoped login credentials."""

    tenant_slug: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=5, max_length=320)
    password: str = Field(min_length=1, max_length=128)


def _error_response(
    status_code: int, code: str, message: str, request: Request
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "request_id": getattr(request.state, "request_id", ""),
            }
        },
    )


def _set_refresh_cookie(
    response: JSONResponse, *, settings: Settings, raw_token: str, max_age: int
) -> None:
    response.set_cookie(
        key=settings.refresh_cookie_name,
        value=raw_token,
        max_age=max_age,
        httponly=True,
        secure=settings.effective_cookie_secure,
        samesite=settings.cookie_samesite,
        path="/api/v1/auth",
        domain=settings.cookie_domain or None,
    )


def _clear_refresh_cookie(response: JSONResponse, *, settings: Settings) -> None:
    response.delete_cookie(
        key=settings.refresh_cookie_name,
        path="/api/v1/auth",
        domain=settings.cookie_domain or None,
        httponly=True,
        secure=settings.effective_cookie_secure,
        samesite=settings.cookie_samesite,
    )


@router.post("/register", status_code=status.HTTP_202_ACCEPTED)
def register(
    payload: RegisterRequest,
    background_tasks: BackgroundTasks,
    request: Request,
    settings: Settings = Depends(get_app_settings),
) -> dict[str, str]:
    """Allowlisted-domain student signup returning a non-enumerating 202 response."""
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        outcome = register_student(
            conn,
            settings=settings,
            tenant_slug=payload.tenant_slug,
            email=payload.email,
            full_name=payload.full_name,
            password=payload.password,
        )

    if outcome.should_send_otp and outcome.otp_code:
        email_sender = request.app.state.email_sender
        background_tasks.add_task(
            email_sender.send_otp,
            to_email=outcome.email,
            otp_code=outcome.otp_code,
            tenant_slug=outcome.tenant_slug,
            app_env=settings.app_env,
        )

    return {"message": "If eligible, a verification code has been sent."}


@router.post("/verify-otp")
def verify_otp(
    payload: VerifyOtpRequest,
    request: Request,
    settings: Settings = Depends(get_app_settings),
) -> JSONResponse:
    """Verify email OTP code cleanly; commits attempt increments even on failure."""
    engine = get_runtime_engine(settings.database_url)
    with engine.connect() as conn:
        trans = conn.begin()
        try:
            verify_email_otp(
                conn,
                settings=settings,
                tenant_slug=payload.tenant_slug,
                email=payload.email,
                otp_code=payload.otp_code,
            )
            trans.commit()
        except InvalidOtpError as exc:
            trans.commit()
            return _error_response(status.HTTP_400_BAD_REQUEST, exc.code, str(exc), request)
        except Exception:
            trans.rollback()
            raise

    return JSONResponse(status_code=status.HTTP_200_OK, content={"verified": True})


@router.post("/login")
def login(
    payload: LoginRequest,
    request: Request,
    settings: Settings = Depends(get_app_settings),
) -> JSONResponse:
    """Authenticate user, return memory-only JWT access token, and set HttpOnly refresh cookie."""
    engine = get_runtime_engine(settings.database_url)
    client_ip = request.client.host if request.client else "unknown"
    audit_throttle = request.app.state.audit_throttle

    with engine.connect() as conn:
        trans = conn.begin()
        try:
            outcome = login_user(
                conn,
                settings=settings,
                audit_throttle=audit_throttle,
                client_ip=client_ip,
                tenant_slug=payload.tenant_slug,
                email=payload.email,
                password=payload.password,
            )
            trans.commit()
        except InvalidCredentialsError as exc:
            trans.commit()
            return _error_response(status.HTTP_401_UNAUTHORIZED, exc.code, str(exc), request)
        except Exception:
            trans.rollback()
            raise

    resp = JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "access_token": outcome.access_token,
            "token_type": "bearer",
            "expires_in": outcome.expires_in,
        },
    )
    _set_refresh_cookie(
        resp,
        settings=settings,
        raw_token=outcome.refresh_token,
        max_age=outcome.refresh_max_age,
    )
    return resp


@router.post("/refresh")
def refresh(
    request: Request,
    settings: Settings = Depends(get_app_settings),
) -> JSONResponse:
    """Rotate refresh cookie with grace window and family-revocation on reuse."""
    raw_refresh = request.cookies.get(settings.refresh_cookie_name, "")
    engine = get_runtime_engine(settings.database_url)

    with engine.connect() as conn:
        trans = conn.begin()
        try:
            outcome = rotate_refresh_session(
                conn,
                settings=settings,
                raw_refresh_token=raw_refresh,
            )
            trans.commit()
        except InvalidRefreshSessionError as exc:
            trans.commit()
            err = _error_response(status.HTTP_401_UNAUTHORIZED, exc.code, str(exc), request)
            _clear_refresh_cookie(err, settings=settings)
            return err
        except Exception:
            trans.rollback()
            raise

    resp = JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "access_token": outcome.access_token,
            "token_type": "bearer",
            "expires_in": outcome.expires_in,
        },
    )
    _set_refresh_cookie(
        resp,
        settings=settings,
        raw_token=outcome.refresh_token,
        max_age=outcome.refresh_max_age,
    )
    return resp


@router.post("/logout")
def logout(
    request: Request,
    settings: Settings = Depends(get_app_settings),
) -> JSONResponse:
    """Revoke refresh session and clear cookie."""
    raw_refresh = request.cookies.get(settings.refresh_cookie_name)
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        logout_refresh_session(conn, settings=settings, raw_refresh_token=raw_refresh)

    resp = JSONResponse(status_code=status.HTTP_200_OK, content={"logged_out": True})
    _clear_refresh_cookie(resp, settings=settings)
    return resp


@router.get("/me")
def me(principal: AuthenticatedPrincipal = Depends(get_current_principal)) -> dict[str, str]:
    """Return active authenticated principal metadata."""
    return {
        "user_id": str(principal.user_id),
        "tenant_id": str(principal.tenant_id),
        "role": principal.role,
        "email": principal.email,
        "full_name": principal.full_name,
    }
