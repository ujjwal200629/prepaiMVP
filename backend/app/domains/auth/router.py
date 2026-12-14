"""FastAPI routes for Slice 1.3a/1.3b auth, CSRF, rate-limited auth, invites, and RBAC."""

from __future__ import annotations

import uuid
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.core.config import Settings
from app.core.rate_limit import get_client_ip
from app.core.security import generate_signed_csrf_token
from app.db.session import get_runtime_engine
from app.domains.auth.dependencies import (
    AuthenticatedPrincipal,
    enforce_cookie_csrf,
    enforce_rate_limit,
    get_app_settings,
    get_current_principal,
    require_roles,
)
from app.domains.auth.service import (
    InvalidCredentialsError,
    InvalidInviteError,
    InvalidOtpError,
    InvalidRefreshSessionError,
    _active_jwt_secret,
    accept_invite,
    create_invite,
    list_invites,
    login_user,
    logout_refresh_session,
    register_student,
    revoke_invite,
    rotate_refresh_session,
    verify_email_otp,
)


router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
invites_router = APIRouter(prefix="/api/v1/admin/invites", tags=["invites"])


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


class CreateInviteRequest(BaseModel):
    """University admin invite creation payload (super_admin intentionally excluded)."""

    email: str = Field(min_length=5, max_length=320)
    role: Literal["student", "university_staff", "university_admin"]
    department_id: uuid.UUID | None = None
    batch_id: uuid.UUID | None = None


class AcceptInviteRequest(BaseModel):
    """Invite redemption payload requiring strong password (>=12 chars)."""

    tenant_slug: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=5, max_length=320)
    invite_token: str = Field(min_length=16, max_length=256)
    full_name: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=12, max_length=128)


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


def _set_csrf_cookie(
    response: JSONResponse, *, settings: Settings, csrf_token: str, max_age: int
) -> None:
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=csrf_token,
        max_age=max_age,
        httponly=False,
        secure=settings.effective_cookie_secure,
        samesite=settings.cookie_samesite,
        path="/",
        domain=settings.cookie_domain or None,
    )


def _clear_csrf_cookie(response: JSONResponse, *, settings: Settings) -> None:
    response.delete_cookie(
        key=settings.csrf_cookie_name,
        path="/",
        domain=settings.cookie_domain or None,
        httponly=False,
        secure=settings.effective_cookie_secure,
        samesite=settings.cookie_samesite,
    )


@router.get("/csrf")
def issue_csrf_token(settings: Settings = Depends(get_app_settings)) -> JSONResponse:
    """Issue a signed double-submit CSRF token cookie and body pair."""
    csrf_token = generate_signed_csrf_token(_active_jwt_secret(settings))
    resp = JSONResponse(status_code=status.HTTP_200_OK, content={"csrf_token": csrf_token})
    _set_csrf_cookie(
        resp,
        settings=settings,
        csrf_token=csrf_token,
        max_age=settings.refresh_token_ttl_days * 86400,
    )
    return resp


@router.post("/register", status_code=status.HTTP_202_ACCEPTED)
def register(
    payload: RegisterRequest,
    background_tasks: BackgroundTasks,
    request: Request,
    settings: Settings = Depends(get_app_settings),
) -> dict[str, str]:
    """Allowlisted-domain student signup returning a non-enumerating 202 response."""
    client_ip = get_client_ip(request, settings)
    norm_acct = f"{payload.tenant_slug.strip().lower()}:{payload.email.strip().lower()}"
    enforce_rate_limit(
        request,
        scope="register_ip",
        identifier=client_ip,
        limit=max(10, settings.login_rate_limit_max_attempts * 2),
        window_seconds=settings.login_rate_limit_window_seconds,
    )
    enforce_rate_limit(
        request,
        scope="register_acct",
        identifier=norm_acct,
        limit=max(5, settings.login_rate_limit_max_attempts),
        window_seconds=settings.login_rate_limit_window_seconds,
    )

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
    client_ip = get_client_ip(request, settings)
    norm_acct = f"{payload.tenant_slug.strip().lower()}:{payload.email.strip().lower()}"
    enforce_rate_limit(
        request,
        scope="verify_otp_ip",
        identifier=client_ip,
        limit=max(20, settings.login_rate_limit_max_attempts * 4),
        window_seconds=settings.login_rate_limit_window_seconds,
    )
    enforce_rate_limit(
        request,
        scope="verify_otp_acct",
        identifier=norm_acct,
        limit=max(10, settings.login_rate_limit_max_attempts * 2),
        window_seconds=settings.login_rate_limit_window_seconds,
    )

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


@router.post("/accept-invite")
def accept_user_invite(
    payload: AcceptInviteRequest,
    background_tasks: BackgroundTasks,
    request: Request,
    settings: Settings = Depends(get_app_settings),
) -> JSONResponse:
    """Redeem an email-bound single-use invite and dispatch email OTP for activation."""
    client_ip = get_client_ip(request, settings)
    norm_acct = f"{payload.tenant_slug.strip().lower()}:{payload.email.strip().lower()}"
    enforce_rate_limit(
        request,
        scope="accept_invite_ip",
        identifier=client_ip,
        limit=max(10, settings.login_rate_limit_max_attempts * 2),
        window_seconds=settings.login_rate_limit_window_seconds,
    )
    enforce_rate_limit(
        request,
        scope="accept_invite_acct",
        identifier=norm_acct,
        limit=max(5, settings.login_rate_limit_max_attempts),
        window_seconds=settings.login_rate_limit_window_seconds,
    )

    engine = get_runtime_engine(settings.database_url)
    with engine.connect() as conn:
        trans = conn.begin()
        try:
            outcome = accept_invite(
                conn,
                settings=settings,
                tenant_slug=payload.tenant_slug,
                email=payload.email,
                invite_token=payload.invite_token,
                full_name=payload.full_name,
                password=payload.password,
            )
            trans.commit()
        except InvalidInviteError as exc:
            trans.rollback()
            return _error_response(status.HTTP_400_BAD_REQUEST, exc.code, str(exc), request)
        except Exception:
            trans.rollback()
            raise

    email_sender = request.app.state.email_sender
    background_tasks.add_task(
        email_sender.send_otp,
        to_email=outcome.email,
        otp_code=outcome.otp_code,
        tenant_slug=outcome.tenant_slug,
        app_env=settings.app_env,
    )
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "message": "Invitation accepted. Please verify your email code before logging in.",
            "email": outcome.email,
            "role": outcome.role,
        },
    )


@router.post("/login")
def login(
    payload: LoginRequest,
    request: Request,
    settings: Settings = Depends(get_app_settings),
) -> JSONResponse:
    """Authenticate user, return memory-only JWT access token, and set HttpOnly refresh + CSRF cookies."""
    client_ip = get_client_ip(request, settings)
    norm_slug = payload.tenant_slug.strip().lower()
    norm_email = payload.email.strip().lower()
    is_platform = norm_slug == "prepai-platform"
    limit = (
        settings.platform_login_rate_limit_max_attempts
        if is_platform
        else settings.login_rate_limit_max_attempts
    )
    window = (
        settings.platform_login_rate_limit_window_seconds
        if is_platform
        else settings.login_rate_limit_window_seconds
    )

    enforce_rate_limit(
        request,
        scope="login_ip_platform" if is_platform else "login_ip",
        identifier=client_ip,
        limit=limit,
        window_seconds=window,
    )
    enforce_rate_limit(
        request,
        scope="login_acct",
        identifier=f"{norm_slug}:{norm_email}",
        limit=limit,
        window_seconds=window,
    )

    engine = get_runtime_engine(settings.database_url)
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
    _set_csrf_cookie(
        resp,
        settings=settings,
        csrf_token=generate_signed_csrf_token(_active_jwt_secret(settings)),
        max_age=outcome.refresh_max_age,
    )
    return resp


@router.post("/refresh", dependencies=[Depends(enforce_cookie_csrf)])
def refresh(
    request: Request,
    settings: Settings = Depends(get_app_settings),
) -> JSONResponse:
    """Rotate refresh cookie with CSRF check, grace window, and family-revocation on reuse."""
    client_ip = get_client_ip(request, settings)
    enforce_rate_limit(
        request,
        scope="refresh_ip",
        identifier=client_ip,
        limit=max(20, settings.login_rate_limit_max_attempts * 4),
        window_seconds=settings.login_rate_limit_window_seconds,
    )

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
            _clear_csrf_cookie(err, settings=settings)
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
    _set_csrf_cookie(
        resp,
        settings=settings,
        csrf_token=generate_signed_csrf_token(_active_jwt_secret(settings)),
        max_age=outcome.refresh_max_age,
    )
    return resp


@router.post("/logout", dependencies=[Depends(enforce_cookie_csrf)])
def logout(
    request: Request,
    settings: Settings = Depends(get_app_settings),
) -> JSONResponse:
    """Revoke refresh session and clear refresh and CSRF cookies."""
    raw_refresh = request.cookies.get(settings.refresh_cookie_name)
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        logout_refresh_session(conn, settings=settings, raw_refresh_token=raw_refresh)

    resp = JSONResponse(status_code=status.HTTP_200_OK, content={"logged_out": True})
    _clear_refresh_cookie(resp, settings=settings)
    _clear_csrf_cookie(resp, settings=settings)
    return resp


@router.get("/me")
def me(
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, object]:
    """Return active authenticated principal metadata including synthetic-demo tenant indicator."""
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        is_demo = bool(
            conn.execute(
                text("SELECT public.is_synthetic_demo_tenant(CAST(:tid AS uuid))"),
                {"tid": str(principal.tenant_id)},
            ).scalar_one_or_none()
        )
    return {
        "user_id": str(principal.user_id),
        "tenant_id": str(principal.tenant_id),
        "role": principal.role,
        "email": principal.email,
        "full_name": principal.full_name,
        "is_synthetic_demo": is_demo,
    }


@invites_router.post("", status_code=status.HTTP_201_CREATED)
def admin_create_invite(
    payload: CreateInviteRequest,
    background_tasks: BackgroundTasks,
    request: Request,
    principal: AuthenticatedPrincipal = Depends(require_roles("university_admin")),
    settings: Settings = Depends(get_app_settings),
) -> object:
    """Create a tenant-scoped, email-bound invitation (optionally binding cohort) and schedule invite email."""
    enforce_rate_limit(
        request,
        scope="admin_invite_send",
        identifier=f"{principal.tenant_id}:{principal.user_id}",
        limit=settings.admin_invite_rate_limit_max_requests,
        window_seconds=settings.admin_invite_rate_limit_window_seconds,
    )
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        try:
            outcome = create_invite(
                conn,
                settings=settings,
                tenant_id=principal.tenant_id,
                invited_by_user_id=principal.user_id,
                actor_role=principal.role,
                email=payload.email,
                role=payload.role,
                department_id=payload.department_id,
                batch_id=payload.batch_id,
            )
        except LookupError as exc:
            return _error_response(status.HTTP_404_NOT_FOUND, "COHORT_NOT_FOUND", str(exc), request)
        except ValueError as exc:
            return _error_response(status.HTTP_400_BAD_REQUEST, "INVALID_INVITE_REQUEST", str(exc), request)

    email_sender = request.app.state.email_sender
    background_tasks.add_task(
        email_sender.send_invite,
        to_email=outcome.email,
        invite_token=outcome.raw_token,
        tenant_slug=outcome.tenant_slug,
        role=outcome.role,
        app_env=settings.app_env,
    )
    return {
        "id": str(outcome.invite_id),
        "email": outcome.email,
        "role": outcome.role,
        "department_id": str(outcome.department_id) if outcome.department_id else None,
        "batch_id": str(outcome.batch_id) if outcome.batch_id else None,
        "expires_at": outcome.expires_at.isoformat(),
    }


@invites_router.get("")
def admin_list_invites(
    principal: AuthenticatedPrincipal = Depends(require_roles("university_admin")),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, object]:
    """Return invite status counts and pending-only revocable invites within the caller's tenant."""
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        return list_invites(conn, tenant_id=principal.tenant_id)


@invites_router.post("/{invite_id}/revoke")
def admin_revoke_invite(
    invite_id: uuid.UUID,
    request: Request,
    principal: AuthenticatedPrincipal = Depends(require_roles("university_admin")),
    settings: Settings = Depends(get_app_settings),
) -> object:
    """Revoke a pending tenant invitation and record an audit log entry."""
    enforce_rate_limit(
        request,
        scope="admin_invite_revoke",
        identifier=f"{principal.tenant_id}:{principal.user_id}",
        limit=settings.admin_invite_rate_limit_max_requests,
        window_seconds=settings.admin_invite_rate_limit_window_seconds,
    )
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        try:
            return revoke_invite(
                conn,
                tenant_id=principal.tenant_id,
                actor_id=principal.user_id,
                actor_role=principal.role,
                invite_id=invite_id,
            )
        except LookupError as exc:
            return _error_response(status.HTTP_404_NOT_FOUND, "INVITE_NOT_FOUND", str(exc), request)
