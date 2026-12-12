"""Deterministic zero-cost MockProvider labelled SIMULATED for tests and Phase 1 shells."""

from __future__ import annotations

import hashlib
import time
import uuid

from app.domains.ai.provider import LLMResult, LLMTaskType, VALID_TASK_TYPES


_TASK_TEMPLATES: dict[LLMTaskType, str] = {
    "explain": "[SIMULATED] Deterministic explanation preview generated locally without model inference.",
    "generate": "[SIMULATED] Deterministic draft artifact stub generated without model inference.",
    "grade": "[SIMULATED] Advisory rubric stub only (deterministic graders verify Stage 3 evidence).",
    "summarise": "[SIMULATED] Concise deterministic summary stub generated locally.",
    "interview": "[SIMULATED] Turn-based interview probe stub (voice and real LLM inference deferred).",
}


class MockProvider:
    """Fast zero-cost LLMProvider returning deterministic SIMULATED responses per task_type."""

    provider_name = "mock"
    model_name = "mock-deterministic-v1"

    def complete(
        self,
        *,
        task_type: LLMTaskType,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 512,
        tenant_id: uuid.UUID | None = None,
    ) -> LLMResult:
        if task_type not in VALID_TASK_TYPES:
            raise ValueError(f"Unsupported LLM task_type: {task_type!r}")

        t0 = time.perf_counter()
        prompt_digest = hashlib.sha256(
            f"{task_type}:{system_prompt}:{user_prompt}".encode("utf-8")
        ).hexdigest()[:12]
        prefix = _TASK_TEMPLATES[task_type]
        content = f"{prefix} [ref:{prompt_digest}]"

        # Coarse word-based token estimate capped by max_tokens
        prompt_tokens = max(1, len(system_prompt.split()) + len(user_prompt.split()))
        completion_tokens = min(max_tokens, max(1, len(content.split())))
        elapsed_ms = max(0.0, round((time.perf_counter() - t0) * 1000.0, 3))

        return LLMResult(
            provider=self.provider_name,
            model=self.model_name,
            task_type=task_type,
            content=content,
            simulated=True,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            estimated_cost_usd=0.0,
            latency_ms=elapsed_ms,
            structured_payload={
                "simulated": True,
                "task_type": task_type,
                "input_digest": prompt_digest,
            },
        )
