"""Dedicated read-only platform connection pool and audited context manager."""

from __future__ import annotations

import uuid
from contextlib import contextmanager
from functools import lru_cache
from typing import Iterator

from sqlalchemy import Connection, Engine, create_engine, text

from app.core.config import get_settings
from app.db.session import set_tenant_context


@lru_cache(maxsize=4)
def get_platform_engine(platform_database_url: str) -> Engine:
    """Create a dedicated pooled engine bound strictly to the prepai_platform role."""
    return create_engine(platform_database_url, pool_pre_ping=True, future=True)


@contextmanager
def enter_platform_admin_context(
    *,
    actor_user_id: uuid.UUID,
    platform_tenant_id: uuid.UUID,
    target_tenant_id: uuid.UUID,
    action: str,
    reason: str,
    platform_engine: Engine | None = None,
) -> Iterator[Connection]:
    """Open an audited, target-tenant-scoped read-only session as prepai_platform.

    Verification & audit flow:
      1. Validate non-empty action & reason.
      2. Inside prepai_platform transaction, verify actor holds an active super_admin
         membership (single source of truth) under platform_tenant_id.
      3. Switch transaction-local tenant context to target_tenant_id and insert an
         audit_logs entry carrying target_tenant_id before yielding the connection.
    """
    clean_action = action.strip()
    clean_reason = reason.strip()
    if not clean_action or not clean_reason:
        raise ValueError("Platform access requires non-empty action and reason.")

    engine = platform_engine or get_platform_engine(get_settings().platform_database_url)

    with engine.begin() as conn:
        # 1. Verify active super_admin membership via single source of truth
        set_tenant_context(conn, platform_tenant_id)
        is_super = conn.execute(
            text(
                """
                SELECT 1
                FROM memberships m
                JOIN users u ON u.id = m.user_id AND u.tenant_id = m.tenant_id
                WHERE m.user_id = :uid
                  AND m.role = 'super_admin'
                  AND m.is_active IS TRUE
                  AND m.deleted_at IS NULL
                  AND u.deleted_at IS NULL
                """
            ),
            {"uid": str(actor_user_id)},
        ).first()
        if not is_super:
            raise PermissionError("Active super_admin membership required for platform context.")

        # 2. Scope transaction to target tenant and write mandatory audit record there
        set_tenant_context(conn, target_tenant_id)
        conn.execute(
            text(
                """
                INSERT INTO audit_logs (
                    id, tenant_id, actor_id, actor_role, action, reason, target_type, target_id
                )
                VALUES (
                    :id, :tid, :actor_id, 'super_admin', :action, :reason, 'tenant', :tid
                )
                """
            ),
            {
                "id": str(uuid.uuid4()),
                "tid": str(target_tenant_id),
                "actor_id": str(actor_user_id),
                "action": clean_action,
                "reason": clean_reason,
            },
        )
        yield conn
