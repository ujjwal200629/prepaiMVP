"""Minimal authenticated AI provider status route for Phase 1 SIMULATED shells."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.domains.ai.provider import VALID_TASK_TYPES
from app.domains.auth.dependencies import AuthenticatedPrincipal, get_current_principal


router = APIRouter(prefix="/api/v1/ai", tags=["ai"])


@router.get("/provider-status")
def ai_provider_status(
    request: Request,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
) -> dict[str, object]:
    """Report active LLMProvider metadata and tenant usage summary without invoking models."""
    provider = request.app.state.llm_provider
    recorder = request.app.state.llm_usage_recorder
    return {
        "provider": provider.provider_name,
        "simulated": provider.provider_name == "mock",
        "ollama_enabled": False,
        "hosted_enabled": False,
        "task_types": list(VALID_TASK_TYPES),
        "tenant_usage_stub": recorder.summary_for_tenant(principal.tenant_id),
    }
