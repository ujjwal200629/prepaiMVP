"""Slice 1.2 hardening: reserved platform tenant guard, password_hash column restriction, and narrow slug lookup.

Revision ID: 0003_slice_1_2_hardening
Revises: 0002_slice_1_2
Create Date: 2026-12-12
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0003_slice_1_2_hardening"
down_revision: Union[str, None] = "0002_slice_1_2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Distinguish reserved platform tenant from university tenants
    op.add_column(
        "tenants",
        sa.Column("is_platform", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )
    op.create_index(
        "uq_tenants_single_platform",
        "tenants",
        ["is_platform"],
        unique=True,
        postgresql_where=sa.text("is_platform IS TRUE"),
    )
    op.execute("UPDATE tenants SET is_platform = true WHERE slug = 'prepai-platform';")

    # 2. Narrow SECURITY DEFINER helpers (no direct tenants SELECT for prepai_app)
    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.is_university_tenant(p_tenant_id uuid)
        RETURNS boolean
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $$
            SELECT EXISTS (
                SELECT 1
                FROM public.tenants t
                WHERE t.id = p_tenant_id
                  AND t.is_platform IS FALSE
            );
        $$;
        """
    )
    op.execute("REVOKE ALL ON FUNCTION public.is_university_tenant(uuid) FROM PUBLIC;")
    op.execute("GRANT EXECUTE ON FUNCTION public.is_university_tenant(uuid) TO prepai_app;")

    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.lookup_active_tenant_by_slug(p_slug text)
        RETURNS TABLE (id uuid, is_platform boolean)
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $$
            SELECT t.id, t.is_platform
            FROM public.tenants t
            WHERE t.slug = lower(btrim(p_slug))
              AND t.status = 'active'
            LIMIT 1;
        $$;
        """
    )
    op.execute("REVOKE ALL ON FUNCTION public.lookup_active_tenant_by_slug(text) FROM PUBLIC;")
    op.execute("GRANT EXECUTE ON FUNCTION public.lookup_active_tenant_by_slug(text) TO prepai_app;")

    # Revoke direct table-level/column-level SELECT on tenants from prepai_app (prevents enumeration)
    op.execute("REVOKE ALL ON TABLE tenants FROM prepai_app;")

    # 3. Exclude users.password_hash from prepai_platform read access
    op.execute("REVOKE SELECT ON TABLE users FROM prepai_platform;")
    op.execute(
        """
        GRANT SELECT (
            id, tenant_id, email, full_name, is_email_verified,
            deleted_at, retention_until, created_at
        ) ON TABLE users TO prepai_platform;
        """
    )

    # 4. Enforce reserved platform tenant boundaries in RLS WITH CHECK for prepai_app
    op.execute('DROP POLICY IF EXISTS "tenant_isolation_app" ON "users";')
    op.execute(
        """
        CREATE POLICY "tenant_isolation_app" ON "users"
        FOR ALL
        TO prepai_app
        USING (
            tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid
        )
        WITH CHECK (
            tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid
            AND public.is_university_tenant(tenant_id)
        );
        """
    )

    op.execute('DROP POLICY IF EXISTS "tenant_isolation_app" ON "memberships";')
    op.execute(
        """
        CREATE POLICY "tenant_isolation_app" ON "memberships"
        FOR ALL
        TO prepai_app
        USING (
            tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid
        )
        WITH CHECK (
            tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid
            AND role <> 'super_admin'
            AND public.is_university_tenant(tenant_id)
        );
        """
    )

    op.execute('DROP POLICY IF EXISTS "tenant_isolation_app_insert" ON "consent_records";')
    op.execute(
        """
        CREATE POLICY "tenant_isolation_app_insert" ON "consent_records"
        FOR INSERT
        TO prepai_app
        WITH CHECK (
            tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid
            AND public.is_university_tenant(tenant_id)
        );
        """
    )

    # 5. DB trigger invariant: is_platform=true <-> role='super_admin' (protects even migrator scripts)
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
        """
        CREATE TRIGGER trg_enforce_platform_tenant_membership_rules
        BEFORE INSERT OR UPDATE ON memberships
        FOR EACH ROW
        EXECUTE FUNCTION public.enforce_platform_tenant_membership_rules();
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_enforce_platform_tenant_membership_rules ON memberships;")
    op.execute("DROP FUNCTION IF EXISTS public.enforce_platform_tenant_membership_rules();")

    op.execute('DROP POLICY IF EXISTS "tenant_isolation_app_insert" ON "consent_records";')
    op.execute(
        """
        CREATE POLICY "tenant_isolation_app_insert" ON "consent_records"
        FOR INSERT
        TO prepai_app
        WITH CHECK (
            tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid
        );
        """
    )

    op.execute('DROP POLICY IF EXISTS "tenant_isolation_app" ON "memberships";')
    op.execute(
        """
        CREATE POLICY "tenant_isolation_app" ON "memberships"
        FOR ALL
        TO prepai_app
        USING (
            tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid
        )
        WITH CHECK (
            (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid)
            AND (role <> 'super_admin')
        );
        """
    )

    op.execute('DROP POLICY IF EXISTS "tenant_isolation_app" ON "users";')
    op.execute(
        """
        CREATE POLICY "tenant_isolation_app" ON "users"
        FOR ALL
        TO prepai_app
        USING (
            tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid
        )
        WITH CHECK (
            tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid
        );
        """
    )

    op.execute("REVOKE ALL ON TABLE users FROM prepai_platform;")
    op.execute("GRANT SELECT ON TABLE users TO prepai_platform;")

    op.execute("GRANT SELECT (id, slug, name, status) ON TABLE tenants TO prepai_app;")
    op.execute("DROP FUNCTION IF EXISTS public.lookup_active_tenant_by_slug(text);")
    op.execute("DROP FUNCTION IF EXISTS public.is_university_tenant(uuid);")

    op.drop_index("uq_tenants_single_platform", table_name="tenants")
    op.drop_column("tenants", "is_platform")
