"""Slice 1.3a schema: tenant allowed_domains, refresh_sessions, email_otps, and domain lookup RPC.

Revision ID: 0004_slice_1_3a_auth
Revises: 0003_slice_1_2_hardening
Create Date: 2026-12-12
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from app.db.rls import disable_scoped_tenant_rls, enable_scoped_tenant_rls


revision: str = "0004_slice_1_3a_auth"
down_revision: Union[str, None] = "0003_slice_1_2_hardening"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "tenants",
        sa.Column(
            "allowed_domains",
            postgresql.ARRAY(sa.String(length=255)),
            nullable=False,
            server_default=sa.text("'{}'::text[]"),
        ),
    )

    op.create_table(
        "refresh_sessions",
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
        sa.Column("family_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("parent_session_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("replaced_by_session_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("token_hash", sa.String(length=64), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_reason", sa.String(length=64), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index(
        "ix_refresh_sessions_tenant_user", "refresh_sessions", ["tenant_id", "user_id"]
    )
    op.create_index("ix_refresh_sessions_family_id", "refresh_sessions", ["family_id"])

    op.create_table(
        "email_otps",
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
        sa.Column("purpose", sa.String(length=32), nullable=False),
        sa.Column("key_id", sa.String(length=16), nullable=False),
        sa.Column("otp_hash", sa.String(length=64), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("max_attempts", sa.Integer(), nullable=False, server_default=sa.text("5")),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index(
        "ix_email_otps_tenant_user_purpose",
        "email_otps",
        ["tenant_id", "user_id", "purpose"],
    )

    # Allow membership trigger to evaluate under prepai_app (who lacks direct tenants SELECT)
    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.enforce_platform_tenant_membership_rules()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        DECLARE
            v_is_university boolean;
        BEGIN
            SELECT public.is_university_tenant(NEW.tenant_id) INTO v_is_university;

            IF v_is_university IS FALSE AND NEW.role <> 'super_admin' THEN
                RAISE EXCEPTION 'Reserved platform tenant accepts super_admin memberships only.';
            END IF;

            IF v_is_university IS TRUE AND NEW.role = 'super_admin' THEN
                RAISE EXCEPTION 'super_admin memberships are restricted to the reserved platform tenant.';
            END IF;

            RETURN NEW;
        END;
        $$;
        """
    )
    op.execute(
        "DROP TRIGGER IF EXISTS trg_enforce_platform_tenant_membership_rules ON memberships;"
    )
    op.execute(
        """
        CREATE TRIGGER trg_enforce_platform_tenant_membership_rules
        AFTER INSERT OR UPDATE ON memberships
        FOR EACH ROW
        EXECUTE FUNCTION public.enforce_platform_tenant_membership_rules();
        """
    )

    # Narrow SECURITY DEFINER domain check owned by prepai_migrator, fixed search_path, granted ONLY to prepai_app
    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.check_tenant_signup_domain(p_slug text, p_domain text)
        RETURNS TABLE (id uuid, is_platform boolean, domain_allowed boolean)
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $$
            SELECT
                t.id,
                t.is_platform,
                (lower(btrim(p_domain)) = ANY(t.allowed_domains)) AS domain_allowed
            FROM public.tenants t
            WHERE t.slug = lower(btrim(p_slug))
              AND t.status = 'active'
              AND t.is_platform IS FALSE
            LIMIT 1;
        $$;
        """
    )
    op.execute("REVOKE ALL ON FUNCTION public.check_tenant_signup_domain(text, text) FROM PUBLIC;")
    op.execute(
        "GRANT EXECUTE ON FUNCTION public.check_tenant_signup_domain(text, text) TO prepai_app;"
    )

    op.execute(
        "GRANT SELECT, INSERT, UPDATE ON TABLE refresh_sessions, email_otps TO prepai_app;"
    )
    op.execute("GRANT SELECT ON TABLE refresh_sessions, email_otps TO prepai_platform;")

    enable_scoped_tenant_rls("refresh_sessions", allow_platform_read=True)
    enable_scoped_tenant_rls(
        "email_otps",
        allow_platform_read=True,
        app_write_predicate="public.is_university_tenant(tenant_id)",
    )


def downgrade() -> None:
    for tbl in ("email_otps", "refresh_sessions"):
        disable_scoped_tenant_rls(tbl)

    op.execute("REVOKE ALL ON TABLE email_otps, refresh_sessions FROM prepai_platform;")
    op.execute("REVOKE ALL ON TABLE email_otps, refresh_sessions FROM prepai_app;")

    op.execute(
        "DROP TRIGGER IF EXISTS trg_enforce_platform_tenant_membership_rules ON memberships;"
    )
    op.execute(
        """
        CREATE TRIGGER trg_enforce_platform_tenant_membership_rules
        BEFORE INSERT OR UPDATE ON memberships
        FOR EACH ROW
        EXECUTE FUNCTION public.enforce_platform_tenant_membership_rules();
        """
    )
    op.execute("DROP FUNCTION IF EXISTS public.check_tenant_signup_domain(text, text);")
    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.enforce_platform_tenant_membership_rules()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        DECLARE
            v_is_platform boolean;
        BEGIN
            SELECT t.is_platform INTO v_is_platform
            FROM public.tenants t
            WHERE t.id = NEW.tenant_id;

            IF v_is_platform IS TRUE AND NEW.role <> 'super_admin' THEN
                RAISE EXCEPTION 'Reserved platform tenant accepts super_admin memberships only.';
            END IF;

            IF v_is_platform IS FALSE AND NEW.role = 'super_admin' THEN
                RAISE EXCEPTION 'super_admin memberships are restricted to the reserved platform tenant.';
            END IF;

            RETURN NEW;
        END;
        $$;
        """
    )
    op.execute(
        "DROP TRIGGER IF EXISTS trg_enforce_platform_tenant_membership_rules ON memberships;"
    )
    op.execute(
        """
        CREATE TRIGGER trg_enforce_platform_tenant_membership_rules
        AFTER INSERT OR UPDATE ON memberships
        FOR EACH ROW
        EXECUTE FUNCTION public.enforce_platform_tenant_membership_rules();
        """
    )

    op.drop_index("ix_email_otps_tenant_user_purpose", table_name="email_otps")
    op.drop_table("email_otps")

    op.drop_index("ix_refresh_sessions_family_id", table_name="refresh_sessions")
    op.drop_index("ix_refresh_sessions_tenant_user", table_name="refresh_sessions")
    op.drop_table("refresh_sessions")

    op.drop_column("tenants", "allowed_domains")
