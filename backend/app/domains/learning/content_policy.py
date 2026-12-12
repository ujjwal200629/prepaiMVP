"""Content status visibility policy separating DRAFT (dev/demo only) from APPROVED (production)."""

from __future__ import annotations

from dataclasses import dataclass

from app.core.config import Settings


@dataclass(frozen=True)
class ContentVisibilityPolicy:
    """Active catalog serving policy."""

    allowed_statuses: tuple[str, ...]
    draft_content_banner: bool
    content_mode: str


def resolve_content_policy(settings: Settings) -> ContentVisibilityPolicy:
    """Return DRAFT+APPROVED in development/demo_mode; APPROVED-only in production."""
    allow_draft = (settings.app_env == "development") or bool(settings.demo_mode)
    if allow_draft and settings.app_env != "production":
        return ContentVisibilityPolicy(
            allowed_statuses=("APPROVED", "DRAFT"),
            draft_content_banner=True,
            content_mode="DRAFT",
        )
    if settings.demo_mode and settings.app_env == "production":
        # Safety invariant: production never leaks DRAFT content even if misconfigured
        return ContentVisibilityPolicy(
            allowed_statuses=("APPROVED",),
            draft_content_banner=False,
            content_mode="APPROVED",
        )
    return ContentVisibilityPolicy(
        allowed_statuses=("APPROVED",),
        draft_content_banner=False,
        content_mode="APPROVED",
    )
