"""Tenant-scoped bounded AI usage and cost recording stubs (no raw student prompt storage)."""

from __future__ import annotations

import threading
import uuid
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Protocol

from app.domains.ai.provider import LLMProvider, LLMResult, LLMTaskType


@dataclass(frozen=True)
class LLMUsageEvent:
    """Metadata-only AI usage stub event omitting raw user prompts/PII."""

    event_id: uuid.UUID
    tenant_id: uuid.UUID | None
    actor_id: uuid.UUID | None
    provider: str
    model: str
    task_type: LLMTaskType
    prompt_tokens: int
    completion_tokens: int
    estimated_cost_usd: float
    simulated: bool
    recorded_at: datetime


class UsageRecorder(Protocol):
    """Recording interface for AI token/cost telemetry."""

    def record(self, event: LLMUsageEvent) -> None:
        """Persist or buffer one AI usage event."""

    def summary_for_tenant(self, tenant_id: uuid.UUID) -> dict[str, object]:
        """Aggregate usage metrics strictly for one tenant."""


class InMemoryUsageRecorder:
    """Bounded in-memory AI usage recorder stub (replaced/augmented by DB persistence in Phase 2)."""

    def __init__(self, *, max_events: int = 1_000) -> None:
        if max_events <= 0:
            raise ValueError("max_events must be positive.")
        self._events: deque[LLMUsageEvent] = deque(maxlen=max_events)
        self._lock = threading.Lock()

    def record(self, event: LLMUsageEvent) -> None:
        with self._lock:
            self._events.append(event)

    def recent_events(self) -> list[LLMUsageEvent]:
        with self._lock:
            return list(self._events)

    def summary_for_tenant(self, tenant_id: uuid.UUID) -> dict[str, object]:
        with self._lock:
            scoped = [ev for ev in self._events if ev.tenant_id == tenant_id]

        by_task: dict[str, int] = {}
        prompt_tokens = 0
        completion_tokens = 0
        cost = 0.0
        for ev in scoped:
            prompt_tokens += ev.prompt_tokens
            completion_tokens += ev.completion_tokens
            cost += ev.estimated_cost_usd
            by_task[ev.task_type] = by_task.get(ev.task_type, 0) + 1

        return {
            "tenant_id": str(tenant_id),
            "total_calls": len(scoped),
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "estimated_cost_usd": round(cost, 6),
            "by_task_type": by_task,
            "simulated_only": all(ev.simulated for ev in scoped),
        }


def complete_with_usage(
    provider: LLMProvider,
    recorder: UsageRecorder,
    *,
    tenant_id: uuid.UUID | None,
    actor_id: uuid.UUID | None,
    task_type: LLMTaskType,
    system_prompt: str,
    user_prompt: str,
    max_tokens: int = 512,
) -> LLMResult:
    """Execute LLM completion through provider and emit metadata-only usage record."""
    result = provider.complete(
        task_type=task_type,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        max_tokens=max_tokens,
        tenant_id=tenant_id,
    )
    recorder.record(
        LLMUsageEvent(
            event_id=uuid.uuid4(),
            tenant_id=tenant_id,
            actor_id=actor_id,
            provider=result.provider,
            model=result.model,
            task_type=result.task_type,
            prompt_tokens=result.prompt_tokens,
            completion_tokens=result.completion_tokens,
            estimated_cost_usd=result.estimated_cost_usd,
            simulated=result.simulated,
            recorded_at=datetime.now(timezone.utc),
        )
    )
    return result
