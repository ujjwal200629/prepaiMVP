"""Append-only consent recording, policy-hash auditing, and onboarding gate checks."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import Connection, text

from app.db.session import set_tenant_context
from app.domains.auth.service import _insert_audit_log
from app.domains.consents.policies import CONSENT_POLICIES, REQUIRED_CONSENT_PURPOSES


class UnknownConsentPurposeError(Exception):
    """Raised when an unknown consent purpose is supplied."""

    code = "INVALID_CONSENT_PURPOSE"

    def __init__(self, purpose: str) -> None:
        super().__init__(f"Unsupported consent purpose: {purpose!r}")


def serialized_policies() -> dict[str, dict[str, object]]:
    """Serialize policy definitions including exact SHA-256 digests for API responses."""
    return {
        purpose: {
            "purpose": p.purpose,
            "required": p.required,
            "version": p.version,
            "text": p.text,
            "text_sha256": p.text_sha256,
        }
        for purpose, p in CONSENT_POLICIES.items()
    }


def record_student_consent(
    conn: Connection,
    *,
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    actor_role: str,
    purpose: str,
    granted: bool,
) -> dict[str, Any]:
    """Append an immutable consent row with policy_version and policy_text_sha256."""
    policy = CONSENT_POLICIES.get(purpose.strip())
    if not policy:
        raise UnknownConsentPurposeError(purpose)

    set_tenant_context(conn, tenant_id)
    rec_id = uuid.uuid4()
    row = conn.execute(
        text(
            """
            INSERT INTO consent_records (
                id, tenant_id, user_id, purpose, granted, policy_version, policy_text_sha256
            )
            VALUES (:id, :tid, :uid, :purpose, :granted, :ver, :sha)
            RETURNING id, purpose, granted, policy_version, policy_text_sha256, recorded_at
            """
        ),
        {
            "id": str(rec_id),
            "tid": str(tenant_id),
            "uid": str(user_id),
            "purpose": policy.purpose,
            "granted": granted,
            "ver": policy.version,
            "sha": policy.text_sha256,
        },
    ).mappings().one()

    _insert_audit_log(
        conn,
        tenant_id=tenant_id,
        actor_id=user_id,
        actor_role=actor_role,
        action="consent_granted" if granted else "consent_withdrawn",
        reason=f"student_consent_{policy.purpose}",
        target_type="consent_record",
        target_id=rec_id,
        metadata={
            "purpose": policy.purpose,
            "granted": granted,
            "policy_version": policy.version,
            "policy_text_sha256": policy.text_sha256,
        },
    )
    return {
        "id": str(row["id"]),
        "purpose": row["purpose"],
        "granted": row["granted"],
        "policy_version": row["policy_version"],
        "policy_text_sha256": row["policy_text_sha256"],
        "recorded_at": row["recorded_at"].isoformat(),
    }


def get_student_consent_state(
    conn: Connection,
    *,
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
) -> dict[str, Any]:
    """Return full append-only consent history and effective status per purpose."""
    set_tenant_context(conn, tenant_id)
    rows = conn.execute(
        text(
            """
            SELECT id, purpose, granted, policy_version, policy_text_sha256, recorded_at
            FROM consent_records
            WHERE user_id = :uid
            ORDER BY recorded_at ASC, id ASC
            """
        ),
        {"uid": str(user_id)},
    ).mappings().all()

    history = [
        {
            "id": str(r["id"]),
            "purpose": r["purpose"],
            "granted": r["granted"],
            "policy_version": r["policy_version"],
            "policy_text_sha256": r["policy_text_sha256"],
            "recorded_at": r["recorded_at"].isoformat(),
        }
        for r in rows
    ]
    current_status: dict[str, bool] = {}
    for item in history:
        current_status[item["purpose"]] = bool(item["granted"])

    missing_required = [
        purpose for purpose in REQUIRED_CONSENT_PURPOSES if not current_status.get(purpose, False)
    ]
    return {
        "policies": serialized_policies(),
        "current_status": current_status,
        "missing_required": missing_required,
        "history": history,
    }


def has_required_consents(
    conn: Connection,
    *,
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
) -> bool:
    """Return True only when every required consent purpose has granted=True as its latest row."""
    state = get_student_consent_state(conn, tenant_id=tenant_id, user_id=user_id)
    return len(state["missing_required"]) == 0
