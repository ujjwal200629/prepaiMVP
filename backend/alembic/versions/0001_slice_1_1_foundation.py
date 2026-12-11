"""Slice 1.1 foundation: tenants, fail-closed RLS check table, and least-privilege grants.

Revision ID: 0001_slice_1_1
Revises:
Create Date: 2026-12-12
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from app.db.rls import disable_tenant_rls, enable_tenant_rls


revision: str = "0001_slice_1_1"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "tenants",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False, unique=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="active"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )

    op.create_table(
        "rls_foundation_checks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("label", sa.String(length=120), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index(
        "ix_rls_foundation_checks_tenant_id",
        "rls_foundation_checks",
        ["tenant_id"],
    )

    # Low-privilege DML grants only (prepai_app is never table owner):
    # - tenants: column-restricted read-only (id, slug, name, status); no writes
    # - rls_foundation_checks: scoped DML enforced by fail-closed RLS
    op.execute(
        "GRANT SELECT (id, slug, name, status) ON TABLE tenants TO prepai_app;"
    )
    op.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE rls_foundation_checks TO prepai_app;"
    )

    enable_tenant_rls("rls_foundation_checks")


def downgrade() -> None:
    disable_tenant_rls("rls_foundation_checks")
    op.execute("REVOKE ALL ON TABLE rls_foundation_checks, tenants FROM prepai_app;")
    op.drop_index("ix_rls_foundation_checks_tenant_id", table_name="rls_foundation_checks")
    op.drop_table("rls_foundation_checks")
    op.drop_table("tenants")
