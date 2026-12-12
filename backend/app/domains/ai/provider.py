"""LLMProvider protocol, bounded task types, result schema, and disabled HostedProvider stub."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any, Literal, Protocol


LLMTaskType = Literal["explain", "generate", "grade", "summarise", "interview"]
VALID_TASK_TYPES: tuple[LLMTaskType, ...] = (
    "explain",
    "generate",
    "grade",
    "summarise",
    "interview",
)


@dataclass(frozen=True)
class LLMResult:
    """Normalized LLM completion output with token, latency, cost, and simulation markers."""

    provider: str
    model: str
    task_type: LLMTaskType
    content: str
    simulated: bool
    prompt_tokens: int
    completion_tokens: int
    estimated_cost_usd: float
    latency_ms: float
    structured_payload: dict[str, Any] | None = None


class LLMProvider(Protocol):
    """Unified vendor-agnostic interface across MockProvider, OllamaProvider, and HostedProvider."""

    provider_name: str

    def complete(
        self,
        *,
        task_type: LLMTaskType,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 512,
        tenant_id: uuid.UUID | None = None,
    ) -> LLMResult:
        """Execute a bounded task-typed completion and return standardized usage metadata."""


class HostedProviderDisabledError(RuntimeError):
    """Raised whenever the disabled HostedProvider stub is invoked prior to approval."""


class HostedProvider:
    """Disabled third-party hosted LLM stub (requires explicit founder + DPDP approval before enabling)."""

    provider_name = "hosted_disabled"

    def __init__(self, *, enabled: bool = False) -> None:
        self._enabled = enabled

    def complete(
        self,
        *,
        task_type: LLMTaskType,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 512,
        tenant_id: uuid.UUID | None = None,
    ) -> LLMResult:
        if not self._enabled:
            raise HostedProviderDisabledError(
                "HostedProvider is disabled until commercial API terms and DPDP vendor controls are approved."
            )
        raise NotImplementedError("HostedProvider HTTP transport is intentionally deferred.")
