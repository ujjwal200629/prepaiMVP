"""Add invites.revoked_at for explicit invite revocation and tenants.is_synthetic_demo flag + RPC.

Revision ID: 0011_invite_revoke_demo
Revises: 0010_invite_cohorts
Create Date: 2026-12-14
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0011_invite_revoke_demo"
down_revision: Union[str, None] = "0010_invite_cohorts"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "invites",
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "tenants",
        sa.Column(
            "is_synthetic_demo",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.is_synthetic_demo_tenant(p_tenant_id uuid)
        RETURNS boolean
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $$
            SELECT COALESCE(t.is_synthetic_demo, false)
            FROM public.tenants t
            WHERE t.id = p_tenant_id
              AND t.status = 'active'
            LIMIT 1;
        $$;
        """
    )
    op.execute("REVOKE ALL ON FUNCTION public.is_synthetic_demo_tenant(uuid) FROM PUBLIC;")
    op.execute(
        "GRANT EXECUTE ON FUNCTION public.is_synthetic_demo_tenant(uuid) TO prepai_app;"
    )


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS public.is_synthetic_demo_tenant(uuid);")
    op.drop_column("tenants", "is_synthetic_demo")
    op.drop_column("invites", "revoked_at")
