"""FastAPI authentication and RBAC dependencies with live active-membership recheck."""

from __future__ import annotations

import hmac
import uuid
from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException, Request, status
from jwt import InvalidTokenError
from sqlalchemy import text

from app.core.config import Settings
from app.core.rate_limit import RateLimiter
from app.core.security import decode_access_token, verify_signed_csrf_token
from app.db.session import get_runtime_engine, set_tenant_context
from app.domains.auth.service import _active_jwt_secret


@dataclass(frozen=True)
class AuthenticatedPrincipal:
    """Verified active user and membership context attached to an API request."""

    user_id: uuid.UUID
    tenant_id: uuid.UUID
    role: str
    email: str
    full_name: str


def _auth_error(status_code: int, code: str, message: str, request: Request) -> HTTPException:
    return HTTPException(
        status_code=status_code,
        detail={
            "error": {
                "code": code,
                "message": message,
                "request_id": getattr(request.state, "request_id", ""),
            }
        },
    )


def get_app_settings(request: Request) -> Settings:
    """Return active Settings bound to app.state."""
    return request.app.state.settings


def get_current_principal(
    request: Request,
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_app_settings),
) -> AuthenticatedPrincipal:
    """Validate pinned JWT bearer token and recheck active user+membership in PostgreSQL."""
    if not authorization or not authorization.startswith("Bearer "):
        raise _auth_error(
            status.HTTP_401_UNAUTHORIZED, "UNAUTHORIZED", "Authentication required.", request
        )

    token = authorization[len("Bearer ") :].strip()
    try:
        claims = decode_access_token(
            token,
            _active_jwt_secret(settings),
            issuer=settings.jwt_issuer,
            audience=settings.jwt_audience,
        )
        user_id = uuid.UUID(str(claims["sub"]))
        tenant_id = uuid.UUID(str(claims["tenant_id"]))
        claim_role = str(claims["role"])
    except (InvalidTokenError, ValueError, KeyError):
        raise _auth_error(
            status.HTTP_401_UNAUTHORIZED, "UNAUTHORIZED", "Invalid or expired token.", request
        )

    engine = get_runtime_engine(settings.database_url)
    with engine.connect() as conn:
        with conn.begin():
            set_tenant_context(conn, tenant_id)
            row = conn.execute(
                text(
                    """
                    SELECT u.email, u.full_name, u.is_email_verified, m.role, m.is_active
                    FROM users u
                    JOIN memberships m ON m.user_id = u.id AND m.tenant_id = u.tenant_id
                    WHERE u.id = :uid
                      AND u.deleted_at IS NULL
                      AND m.deleted_at IS NULL
                    """
                ),
                {"uid": str(user_id)},
            ).mappings().first()

    if (
        not row
        or not row["is_email_verified"]
        or not row["is_active"]
        or row["role"] != claim_role
    ):
        raise _auth_error(
            status.HTTP_401_UNAUTHORIZED, "UNAUTHORIZED", "Account or membership inactive.", request
        )

    return AuthenticatedPrincipal(
        user_id=user_id,
        tenant_id=tenant_id,
        role=row["role"],
        email=row["email"],
        full_name=row["full_name"],
    )


def require_roles(*allowed_roles: str):
    """Dependency factory enforcing RBAC role membership."""

    def _dependency(
        request: Request,
        principal: AuthenticatedPrincipal = Depends(get_current_principal),
    ) -> AuthenticatedPrincipal:
        if principal.role not in allowed_roles:
            raise _auth_error(
                status.HTTP_403_FORBIDDEN,
                "FORBIDDEN",
                "Insufficient role permissions.",
                request,
            )
        return principal

    return _dependency


def enforce_cookie_csrf(
    request: Request,
    settings: Settings = Depends(get_app_settings),
) -> None:
    """Enforce strict Origin presence/allowlist and signed double-submit CSRF on cookie routes."""
    origin = request.headers.get("origin")
    allowed_origins = {o.rstrip("/") for o in settings.cors_allowed_origins}
    if not origin or origin.rstrip("/") not in allowed_origins:
        raise _auth_error(
            status.HTTP_403_FORBIDDEN,
            "CSRF_ORIGIN_INVALID",
            "Missing or disallowed request origin.",
            request,
        )

    csrf_cookie = request.cookies.get(settings.csrf_cookie_name, "")
    csrf_header = request.headers.get(settings.csrf_header_name, "")
    secret = _active_jwt_secret(settings)
    if (
        not csrf_cookie
        or not csrf_header
        or not hmac.compare_digest(csrf_cookie, csrf_header)
        or not verify_signed_csrf_token(csrf_cookie, secret)
    ):
        raise _auth_error(
            status.HTTP_403_FORBIDDEN,
            "CSRF_TOKEN_INVALID",
            "Invalid or missing CSRF token.",
            request,
        )


def enforce_rate_limit(
    request: Request,
    *,
    scope: str,
    identifier: str,
    limit: int,
    window_seconds: int,
) -> None:
    """Evaluate RateLimiter bucket and raise HTTP 429 with Retry-After when exceeded."""
    limiter: RateLimiter = request.app.state.rate_limiter
    decision = limiter.check_and_consume(
        f"{scope}:{identifier}",
        limit=limit,
        window_seconds=window_seconds,
    )
    if not decision.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "error": {
                    "code": "RATE_LIMIT_EXCEEDED",
                    "message": "Too many requests. Please try again later.",
                    "request_id": getattr(request.state, "request_id", ""),
                }
            },
            headers={"Retry-After": str(decision.retry_after_seconds)},
        )
