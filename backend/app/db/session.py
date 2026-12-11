"""Database engine creation, RLS tenant context helper, and health probe."""

from __future__ import annotations

import logging
import uuid
from functools import lru_cache

from sqlalchemy import Connection, Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings


logger = logging.getLogger("prepai.db")


@lru_cache(maxsize=4)
def get_runtime_engine(database_url: str) -> Engine:
    """Create a pooled SQLAlchemy engine for the low-privilege runtime role."""
    return create_engine(database_url, pool_pre_ping=True, future=True)


def set_tenant_context(conn: Connection | Session, tenant_id: uuid.UUID | str) -> None:
    """Bind app.current_tenant_id transaction-locally for fail-closed PostgreSQL RLS."""
    canonical = str(uuid.UUID(str(tenant_id)))
    conn.execute(
        text("SELECT set_config('app.current_tenant_id', :tid, true)"),
        {"tid": canonical},
    )


def check_db_health() -> tuple[bool, str]:
    """Verify PostgreSQL connectivity and confirm active runtime database role."""
    settings = get_settings()
    engine = get_runtime_engine(settings.database_url)
    try:
        with engine.connect() as conn:
            role = conn.execute(text("SELECT current_user")).scalar_one()
        return True, str(role)
    except SQLAlchemyError as exc:
        logger.warning("Database health check failed: %s", type(exc).__name__)
        return False, "unavailable"
