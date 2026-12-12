"""Versioned consent policy texts and SHA-256 digests."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass


@dataclass(frozen=True)
class ConsentPolicyDefinition:
    """Immutable consent policy metadata and text hash."""

    purpose: str
    required: bool
    version: str
    text: str
    text_sha256: str


_RAW_POLICIES: tuple[tuple[str, bool, str, str], ...] = (
    (
        "core_analytics",
        True,
        "v1.0",
        (
            "I consent to PrepAI processing my learning activity, assessment attempts, "
            "and project milestones to build my verified competency evidence profile and daily plan."
        ),
    ),
    (
        "tenant_visibility",
        False,
        "v1.0",
        (
            "Optional: I consent to authorised placement staff and administrators at my enrolled "
            "institution viewing my readiness indicators and evidence progress. "
            "[HIGH-PRIORITY LEGAL REVIEW BEFORE PILOT: confirm DPDP consent vs institutional legal basis.]"
        ),
    ),
)

CONSENT_POLICIES: dict[str, ConsentPolicyDefinition] = {
    purpose: ConsentPolicyDefinition(
        purpose=purpose,
        required=required,
        version=version,
        text=body,
        text_sha256=hashlib.sha256(body.encode("utf-8")).hexdigest(),
    )
    for purpose, required, version, body in _RAW_POLICIES
}

REQUIRED_CONSENT_PURPOSES: tuple[str, ...] = tuple(
    p.purpose for p in CONSENT_POLICIES.values() if p.required
)
