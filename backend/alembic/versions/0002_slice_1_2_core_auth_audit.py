"""Slice 1.2 core auth schema, 3-role RLS, and append-only consent/audit tables.

Revision ID: 0002_slice_1_2
Revises: 0001_slice_1_1
Create Date: 2026-12-12
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from app.db.rls import disable_scoped_tenant_rls, enable_scoped_tenant_rls


revision: str = "0002_slice_1_2"
down_revision: Union[str, None] = "0001_slice_1_1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column(
            "is_email_verified",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("retention_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint("password_hash LIKE '$argon2id$%'", name="ck_users_password_argon2id"),
    )
    op.create_index("ix_users_tenant_id", "users", ["tenant_id"])
    op.create_index(
        "uq_users_tenant_email_lower",
        "users",
        ["tenant_id", sa.text("lower(email)")],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )

    op.create_table(
        "memberships",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint(
            "role IN ('student', 'university_staff', 'university_admin', 'super_admin')",
            name="ck_memberships_role_valid",
        ),
        sa.UniqueConstraint("tenant_id", "user_id", name="uq_memberships_tenant_user"),
    )
    op.create_index("ix_memberships_tenant_user", "memberships", ["tenant_id", "user_id"])

    op.create_table(
        "consent_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("purpose", sa.String(length=64), nullable=False),
        sa.Column("granted", sa.Boolean(), nullable=False),
        sa.Column("policy_version", sa.String(length=32), nullable=False),
        sa.Column(
            "recorded_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index(
        "ix_consent_records_tenant_user",
        "consent_records",
        ["tenant_id", "user_id", "recorded_at"],
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("actor_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("actor_role", sa.String(length=32), nullable=False),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False, server_default=""),
        sa.Column("target_type", sa.String(length=64), nullable=True),
        sa.Column("target_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index("ix_audit_logs_tenant_created", "audit_logs", ["tenant_id", "created_at"])

    # Least-privilege grants: prepai_app
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE users, memberships TO prepai_app;")
    op.execute("GRANT SELECT, INSERT ON TABLE consent_records, audit_logs TO prepai_app;")

    # Least-privilege grants: read-only prepai_platform (+ append-only audit_logs INSERT)
    op.execute(
        "GRANT SELECT (id, slug, name, status, created_at) ON TABLE tenants TO prepai_platform;"
    )
    op.execute(
        "GRANT SELECT ON TABLE users, memberships, consent_records TO prepai_platform;"
    )
    op.execute("GRANT SELECT, INSERT ON TABLE audit_logs TO prepai_platform;")

    # 3-role fail-closed RLS policies
    enable_scoped_tenant_rls("users", allow_platform_read=True)
    enable_scoped_tenant_rls(
        "memberships",
        allow_platform_read=True,
        app_write_predicate="role <> 'super_admin'",
    )
    enable_scoped_tenant_rls(
        "consent_records",
        allow_platform_read=True,
        app_append_only=True,
    )
    enable_scoped_tenant_rls(
        "audit_logs",
        allow_platform_read=True,
        allow_platform_insert_audit=True,
        app_append_only=True,
    )


def downgrade() -> None:
    for table in ("audit_logs", "consent_records", "memberships", "users"):
        disable_scoped_tenant_rls(table)

    op.execute(
        "REVOKE ALL ON TABLE audit_logs, consent_records, memberships, users, tenants FROM prepai_platform;"
    )
    op.execute(
        "REVOKE ALL ON TABLE audit_logs, consent_records, memberships, users FROM prepai_app;"
    )

    op.drop_index("ix_audit_logs_tenant_created", table_name="audit_logs")
    op.drop_table("audit_logs")

    op.drop_index("ix_consent_records_tenant_user", table_name="consent_records")
    op.drop_table("consent_records")

    op.drop_index("ix_memberships_tenant_user", table_name="memberships")
    op.drop_table("memberships")

    op.drop_index("uq_users_tenant_email_lower", table_name="users")
    op.drop_index("ix_users_tenant_id", table_name="users")
    op.drop_table("users")
