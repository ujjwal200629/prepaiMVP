"""RateLimiter interface, in-memory sliding-window + backoff implementation, and proxy-safe IP helper."""

from __future__ import annotations

import math
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from typing import Protocol

from fastapi import Request

from app.core.config import Settings


@dataclass(frozen=True)
class RateLimitDecision:
    """Result of evaluating a rate-limit bucket."""

    allowed: bool
    remaining: int
    retry_after_seconds: int


class RateLimiter(Protocol):
    """Abstract rate-limiter interface (swap in Redis/Postgres store for multi-worker prod)."""

    def check_and_consume(
        self, key: str, *, limit: int, window_seconds: int
    ) -> RateLimitDecision:
        """Consume a unit from bucket `key` or return rejection with Retry-After seconds."""


class InMemoryRateLimiter:
    """Thread-safe single-process sliding-window rate limiter with LRU eviction and backoff.

    Limitations:
      - State is local to one Python process and resets on restart; upgrade to a
        shared PostgreSQL/Redis store before deploying multiple worker processes.
      - Tracked bucket keys are capped at `max_keys` with LRU eviction so unique-IP/account
        flooding cannot cause unbounded memory growth.
    """

    def __init__(self, *, max_backoff_seconds: int = 900, max_keys: int = 10_000) -> None:
        if max_keys <= 0:
            raise ValueError("max_keys must be positive.")
        self._max_backoff_seconds = max_backoff_seconds
        self._max_keys = max_keys
        self._lock = threading.Lock()
        self._hits: OrderedDict[str, list[float]] = OrderedDict()
        self._excess_streaks: OrderedDict[str, tuple[int, float]] = OrderedDict()

    def _evict_if_full(self, cutoff: float) -> None:
        """Drop expired or least-recently-used buckets to stay strictly within max_keys."""
        expired = [k for k, ts in self._hits.items() if not any(t > cutoff for t in ts)]
        for k in expired:
            self._hits.pop(k, None)
            self._excess_streaks.pop(k, None)
        while len(self._hits) >= self._max_keys:
            evicted_key, _ = self._hits.popitem(last=False)
            self._excess_streaks.pop(evicted_key, None)

    def check_and_consume(
        self, key: str, *, limit: int, window_seconds: int
    ) -> RateLimitDecision:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            existing = self._hits.get(key)
            if existing is None:
                self._evict_if_full(cutoff)
                entries: list[float] = []
            else:
                self._hits.move_to_end(key)
                entries = [t for t in existing if t > cutoff]

            if len(entries) >= limit:
                prev_streak, last_blocked = self._excess_streaks.get(key, (0, 0.0))
                if now - last_blocked > window_seconds:
                    prev_streak = 0
                streak = prev_streak + 1
                self._excess_streaks[key] = (streak, now)
                self._excess_streaks.move_to_end(key)
                self._hits[key] = entries
                while len(self._excess_streaks) > self._max_keys:
                    self._excess_streaks.popitem(last=False)

                # Exponential backoff (2s, 4s, 8s, ...) capped cleanly
                backoff = min(
                    max(window_seconds, self._max_backoff_seconds),
                    max(2, int(2**min(streak, 10))),
                )
                window_remaining = max(1, math.ceil((entries[0] + window_seconds) - now))
                return RateLimitDecision(
                    allowed=False,
                    remaining=0,
                    retry_after_seconds=max(backoff, min(backoff, window_remaining)),
                )

            entries.append(now)
            self._hits[key] = entries
            self._excess_streaks.pop(key, None)
            return RateLimitDecision(
                allowed=True,
                remaining=max(0, limit - len(entries)),
                retry_after_seconds=0,
            )


def get_client_ip(request: Request, settings: Settings) -> str:
    """Extract client IP safely; ignores X-Forwarded-For unless trust_proxy_headers=True."""
    if settings.trust_proxy_headers:
        xff = request.headers.get("X-Forwarded-For", "").strip()
        if xff:
            return xff.split(",")[0].strip()
    return request.client.host if request.client else "unknown"
