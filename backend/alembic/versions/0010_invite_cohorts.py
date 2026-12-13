"""Option A cohort invites: add optional same-tenant department_id and batch_id columns to invites.

Revision ID: 0010_invite_cohorts
Revises: 0009_phase2_check_reports
Create Date: 2026-12-13
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "0010_invite_cohorts"
down_revision: Union[str, None] = "0009_phase2_check_reports"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "invites",
        sa.Column("department_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "invites",
        sa.Column("batch_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_invites_tenant_dept",
        "invites",
        "tenant_departments",
        ["tenant_id", "department_id"],
        ["tenant_id", "id"],
        ondelete="RESTRICT",
    )
    op.create_foreign_key(
        "fk_invites_tenant_batch",
        "invites",
        "tenant_batches",
        ["tenant_id", "batch_id"],
        ["tenant_id", "id"],
        ondelete="RESTRICT",
    )
    op.create_check_constraint(
        "ck_invites_cohort_student_only",
        "invites",
        "role = 'student' OR (department_id IS NULL AND batch_id IS NULL)",
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.get_tenant_allowed_domains(p_tenant_id uuid)
        RETURNS text[]
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $$
            SELECT COALESCE(t.allowed_domains, '{}'::text[])
            FROM public.tenants t
            WHERE t.id = p_tenant_id
              AND t.status = 'active'
              AND t.is_platform IS FALSE
            LIMIT 1;
        $$;
        """
    )
    op.execute("REVOKE ALL ON FUNCTION public.get_tenant_allowed_domains(uuid) FROM PUBLIC;")
    op.execute(
        "GRANT EXECUTE ON FUNCTION public.get_tenant_allowed_domains(uuid) TO prepai_app;"
    )


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS public.get_tenant_allowed_domains(uuid);")
    op.drop_constraint("ck_invites_cohort_student_only", "invites", type_="check")
    op.drop_constraint("fk_invites_tenant_batch", "invites", type_="foreignkey")
    op.drop_constraint("fk_invites_tenant_dept", "invites", type_="foreignkey")
    op.drop_column("invites", "batch_id")
    op.drop_column("invites", "department_id")
