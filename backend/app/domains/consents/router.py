"""Student consent API endpoints and onboarding consent-gate dependency."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field

from app.core.config import Settings
from app.db.session import get_runtime_engine
from app.domains.auth.dependencies import (
    AuthenticatedPrincipal,
    get_app_settings,
    require_roles,
)
from app.domains.consents.service import (
    UnknownConsentPurposeError,
    get_student_consent_state,
    has_required_consents,
    record_student_consent,
)


router = APIRouter(prefix="/api/v1/student", tags=["consents"])


class ConsentActionRequest(BaseModel):
    """Append-only student consent grant or withdrawal payload."""

    purpose: str = Field(min_length=1, max_length=64)
    granted: bool


def require_required_consents(
    request: Request,
    principal: AuthenticatedPrincipal = Depends(require_roles("student")),
    settings: Settings = Depends(get_app_settings),
) -> AuthenticatedPrincipal:
    """Block protected student routes until all required onboarding consents are active."""
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        ok = has_required_consents(
            conn,
            tenant_id=principal.tenant_id,
            user_id=principal.user_id,
        )
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": {
                    "code": "CONSENT_REQUIRED",
                    "message": "Required onboarding consents must be accepted before accessing student features.",
                    "request_id": getattr(request.state, "request_id", ""),
                }
            },
        )
    return principal


@router.get("/consent")
def get_consent_status(
    principal: AuthenticatedPrincipal = Depends(require_roles("student")),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, object]:
    """Return consent policy definitions, active flags, missing purposes, and append-only history."""
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        return get_student_consent_state(
            conn,
            tenant_id=principal.tenant_id,
            user_id=principal.user_id,
        )


@router.post("/consent", status_code=status.HTTP_201_CREATED)
def submit_consent(
    payload: ConsentActionRequest,
    request: Request,
    principal: AuthenticatedPrincipal = Depends(require_roles("student")),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, object]:
    """Append a consent grant or withdrawal record without deleting student history."""
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        try:
            record = record_student_consent(
                conn,
                tenant_id=principal.tenant_id,
                user_id=principal.user_id,
                actor_role=principal.role,
                purpose=payload.purpose,
                granted=payload.granted,
            )
        except UnknownConsentPurposeError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "error": {
                        "code": exc.code,
                        "message": str(exc),
                        "request_id": getattr(request.state, "request_id", ""),
                    }
                },
            ) from exc
    return {"record": record}
