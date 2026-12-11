"""Slice 1.3b schema: consent policy_text_sha256 and hashed email-bound invites.

Revision ID: 0005_slice_1_3b_invites_consents
Revises: 0004_slice_1_3a_auth
Create Date: 2026-12-12
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from app.db.rls import disable_scoped_tenant_rls, enable_scoped_tenant_rls


revision: str = "0005_slice_1_3b_invites_consents"
down_revision: Union[str, None] = "0004_slice_1_3a_auth"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "consent_records",
        sa.Column(
            "policy_text_sha256",
            sa.String(length=64),
            nullable=False,
            server_default=sa.text("''"),
        ),
    )

    op.create_table(
        "invites",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False, unique=True),
        sa.Column(
            "invited_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint(
            "role IN ('student', 'university_staff', 'university_admin')",
            name="ck_invites_role_non_super_admin",
        ),
    )
    op.create_index(
        "ix_invites_tenant_email",
        "invites",
        ["tenant_id", sa.text("lower(email)")],
    )

    op.execute("GRANT SELECT, INSERT, UPDATE ON TABLE invites TO prepai_app;")
    op.execute("GRANT SELECT ON TABLE invites TO prepai_platform;")
    op.execute(
        "GRANT SELECT (id, slug, name, status, is_platform, created_at) ON TABLE tenants TO prepai_platform;"
    )

    enable_scoped_tenant_rls(
        "invites",
        allow_platform_read=True,
        app_write_predicate="role <> 'super_admin' AND public.is_university_tenant(tenant_id)",
    )


def downgrade() -> None:
    disable_scoped_tenant_rls("invites")
    op.execute("REVOKE SELECT (is_platform) ON TABLE tenants FROM prepai_platform;")
    op.execute("REVOKE ALL ON TABLE invites FROM prepai_platform;")
    op.execute("REVOKE ALL ON TABLE invites FROM prepai_app;")
    op.drop_index("ix_invites_tenant_email", table_name="invites")
    op.drop_table("invites")
    op.drop_column("consent_records", "policy_text_sha256")
