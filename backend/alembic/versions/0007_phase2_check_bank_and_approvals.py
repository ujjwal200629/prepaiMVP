"""Separate Stage 2 check bank, attempt/cooldown tracking, stage2_method tracking, and hash-locked content approvals.

Revision ID: 0007_phase2_check_bank_and_approvals
Revises: 0006_phase2_learning_core
Create Date: 2026-12-12
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from app.db.rls import disable_scoped_tenant_rls, enable_scoped_tenant_rls


revision: str = "0007_phase2_checks_approvals"
down_revision: Union[str, None] = "0006_phase2_learning_core"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _add_approval_columns(table_name: str) -> None:
    op.add_column(
        table_name,
        sa.Column("content_sha256", sa.String(length=64), nullable=False, server_default=""),
    )
    op.add_column(table_name, sa.Column("approved_by", sa.String(length=160), nullable=True))
    op.add_column(table_name, sa.Column("approved_at", sa.Date(), nullable=True))
    op.add_column(table_name, sa.Column("approved_content_sha256", sa.String(length=64), nullable=True))


def upgrade() -> None:
    # ------------------------------------------------------------------
    # 1. Approval hash & reviewer metadata on existing catalog tables
    # ------------------------------------------------------------------
    for tbl in ("skills", "questions", "curated_resources"):
        _add_approval_columns(tbl)

    # ------------------------------------------------------------------
    # 2. Separate Stage 2 skill check item bank & migrator approval log
    # ------------------------------------------------------------------
    op.create_table(
        "skill_check_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "skill_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("skills.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("slug", sa.String(length=100), nullable=False, unique=True),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("options_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("correct_option_key", sa.String(length=16), nullable=False),
        sa.Column("difficulty", sa.SmallInteger(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="DRAFT"),
        sa.Column("source_author_note", sa.Text(), nullable=False),
        sa.Column("content_sha256", sa.String(length=64), nullable=False, server_default=""),
        sa.Column("approved_by", sa.String(length=160), nullable=True),
        sa.Column("approved_at", sa.Date(), nullable=True),
        sa.Column("approved_content_sha256", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("difficulty BETWEEN 1 AND 3", name="ck_skill_check_items_difficulty"),
        sa.CheckConstraint("status IN ('DRAFT', 'APPROVED', 'DEPRECATED')", name="ck_skill_check_items_status"),
    )
    op.create_index("ix_skill_check_items_skill_id", "skill_check_items", ["skill_id"])

    op.create_table(
        "content_approval_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("item_type", sa.String(length=32), nullable=False),
        sa.Column("item_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("item_slug", sa.String(length=100), nullable=False),
        sa.Column("action", sa.String(length=32), nullable=False),
        sa.Column("reviewer_name", sa.String(length=160), nullable=True),
        sa.Column("reviewed_date", sa.Date(), nullable=True),
        sa.Column("content_sha256", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint(
            "item_type IN ('skill', 'question', 'check_item', 'resource')",
            name="ck_cae_item_type",
        ),
        sa.CheckConstraint(
            "action IN ('APPROVED', 'AUTO_REVERTED_TO_DRAFT')",
            name="ck_cae_action",
        ),
    )
    op.create_index("ix_content_approval_events_item", "content_approval_events", ["item_type", "item_id", "created_at"])

    # ------------------------------------------------------------------
    # 3. DB triggers: deterministic SHA-256 content hash + auto-revert APPROVED -> DRAFT
    # ------------------------------------------------------------------
    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.catalog_sync_hash_and_auto_revert()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        DECLARE
            new_hash TEXT;
            v_item_type TEXT;
        BEGIN
            IF TG_TABLE_NAME = 'skills' THEN
                v_item_type := 'skill';
                new_hash := encode(
                    sha256(
                        convert_to(
                            concat_ws(
                                chr(31),
                                NEW.track, NEW.slug, NEW.name, NEW.pillar,
                                NEW.difficulty::text, NEW.is_core::text, NEW.estimated_mins::text,
                                COALESCE(NEW.author_note, '')
                            ),
                            'UTF8'
                        )
                    ),
                    'hex'
                );
            ELSIF TG_TABLE_NAME = 'questions' THEN
                v_item_type := 'question';
                new_hash := encode(
                    sha256(
                        convert_to(
                            concat_ws(
                                chr(31),
                                NEW.track, NEW.slug, NEW.q_type, NEW.pillar, NEW.prompt,
                                NEW.options_json::text, NEW.correct_option_key,
                                NEW.difficulty::text, NEW.explanation,
                                COALESCE(NEW.sql_verification_json::text, ''),
                                COALESCE(NEW.source_author_note, '')
                            ),
                            'UTF8'
                        )
                    ),
                    'hex'
                );
            ELSIF TG_TABLE_NAME = 'skill_check_items' THEN
                v_item_type := 'check_item';
                new_hash := encode(
                    sha256(
                        convert_to(
                            concat_ws(
                                chr(31),
                                NEW.skill_id::text, NEW.slug, NEW.prompt,
                                NEW.options_json::text, NEW.correct_option_key,
                                NEW.difficulty::text, NEW.explanation,
                                COALESCE(NEW.source_author_note, '')
                            ),
                            'UTF8'
                        )
                    ),
                    'hex'
                );
            ELSIF TG_TABLE_NAME = 'curated_resources' THEN
                v_item_type := 'resource';
                new_hash := encode(
                    sha256(
                        convert_to(
                            concat_ws(
                                chr(31),
                                NEW.skill_id::text, NEW.slug, NEW.title, NEW.url,
                                NEW.source_type, NEW.duration_mins::text,
                                NEW.difficulty::text, COALESCE(NEW.metadata_note, '')
                            ),
                            'UTF8'
                        )
                    ),
                    'hex'
                );
            ELSE
                RAISE EXCEPTION 'Unsupported catalog table %', TG_TABLE_NAME;
            END IF;

            NEW.content_sha256 := new_hash;

            IF TG_OP = 'UPDATE' AND OLD.status = 'APPROVED' AND new_hash IS DISTINCT FROM OLD.content_sha256 THEN
                NEW.status := 'DRAFT';
                NEW.approved_by := NULL;
                NEW.approved_at := NULL;
                NEW.approved_content_sha256 := NULL;
            END IF;

            RETURN NEW;
        END;
        $$;
        """
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.log_catalog_auto_revert_event()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        DECLARE
            v_item_type TEXT;
        BEGIN
            IF OLD.status = 'APPROVED' AND NEW.status = 'DRAFT' THEN
                IF TG_TABLE_NAME = 'skills' THEN v_item_type := 'skill';
                ELSIF TG_TABLE_NAME = 'questions' THEN v_item_type := 'question';
                ELSIF TG_TABLE_NAME = 'skill_check_items' THEN v_item_type := 'check_item';
                ELSIF TG_TABLE_NAME = 'curated_resources' THEN v_item_type := 'resource';
                END IF;

                INSERT INTO public.content_approval_events (
                    id, item_type, item_id, item_slug, action, reviewer_name, reviewed_date, content_sha256
                )
                VALUES (
                    (md5(random()::text || clock_timestamp()::text))::uuid,
                    v_item_type,
                    NEW.id,
                    NEW.slug,
                    'AUTO_REVERTED_TO_DRAFT',
                    OLD.approved_by,
                    OLD.approved_at,
                    NEW.content_sha256
                );
            END IF;
            RETURN NEW;
        END;
        $$;
        """
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.revert_skill_on_prereq_change()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        DECLARE
            target_sid UUID;
        BEGIN
            target_sid := COALESCE(NEW.skill_id, OLD.skill_id);
            UPDATE public.skills
            SET status = 'DRAFT',
                approved_by = NULL,
                approved_at = NULL,
                approved_content_sha256 = NULL
            WHERE id = target_sid AND status = 'APPROVED';
            RETURN NULL;
        END;
        $$;
        """
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.revert_question_on_skill_tag_change()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        DECLARE
            target_qid UUID;
        BEGIN
            target_qid := COALESCE(NEW.question_id, OLD.question_id);
            UPDATE public.questions
            SET status = 'DRAFT',
                approved_by = NULL,
                approved_at = NULL,
                approved_content_sha256 = NULL
            WHERE id = target_qid AND status = 'APPROVED';
            RETURN NULL;
        END;
        $$;
        """
    )

    for tbl in ("skills", "questions", "skill_check_items", "curated_resources"):
        op.execute(
            f"""
            CREATE TRIGGER trg_{tbl}_content_hash_and_revert
            BEFORE INSERT OR UPDATE ON {tbl}
            FOR EACH ROW
            EXECUTE FUNCTION public.catalog_sync_hash_and_auto_revert();
            """
        )
        op.execute(
            f"""
            CREATE TRIGGER trg_{tbl}_log_auto_revert
            AFTER UPDATE ON {tbl}
            FOR EACH ROW
            EXECUTE FUNCTION public.log_catalog_auto_revert_event();
            """
        )

    op.execute(
        """
        CREATE TRIGGER trg_skill_prereqs_revert_skill_approval
        AFTER INSERT OR UPDATE OR DELETE ON skill_prerequisites
        FOR EACH ROW
        EXECUTE FUNCTION public.revert_skill_on_prereq_change();
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_question_skills_revert_question_approval
        AFTER INSERT OR UPDATE OR DELETE ON question_skills
        FOR EACH ROW
        EXECUTE FUNCTION public.revert_question_on_skill_tag_change();
        """
    )

    # Backfill content_sha256 on any pre-existing catalog rows and normalize any unauthenticated APPROVED rows
    for tbl in ("skills", "questions", "curated_resources"):
        op.execute(
            f"""
            UPDATE {tbl}
            SET status = CASE WHEN approved_by IS NULL OR approved_at IS NULL THEN 'DRAFT' ELSE status END,
                content_sha256 = content_sha256;
            """
        )
        op.create_check_constraint(
            f"ck_{tbl}_approval_metadata",
            tbl,
            "status <> 'APPROVED' OR (approved_by IS NOT NULL AND length(trim(approved_by)) > 0 "
            "AND approved_at IS NOT NULL AND approved_content_sha256 IS NOT NULL "
            "AND length(approved_content_sha256) = 64 AND approved_content_sha256 = content_sha256)",
        )

    op.create_check_constraint(
        "ck_skill_check_items_approval_metadata",
        "skill_check_items",
        "status <> 'APPROVED' OR (approved_by IS NOT NULL AND length(trim(approved_by)) > 0 "
        "AND approved_at IS NOT NULL AND approved_content_sha256 IS NOT NULL "
        "AND length(approved_content_sha256) = 64 AND approved_content_sha256 = content_sha256)",
    )

    # Global catalog tables remain strictly read-only for app & platform roles
    for tbl in ("skill_check_items", "content_approval_events"):
        op.execute(f"REVOKE ALL ON TABLE {tbl} FROM PUBLIC;")
        op.execute(f"GRANT SELECT ON TABLE {tbl} TO prepai_app;")
        op.execute(f"GRANT SELECT ON TABLE {tbl} TO prepai_platform;")

    # ------------------------------------------------------------------
    # 4. Stage 2 evidence method tracking + tenant-scoped skill_check_attempts
    # ------------------------------------------------------------------
    op.add_column("student_skill_evidence", sa.Column("stage2_method", sa.String(length=32), nullable=True))
    op.add_column("evidence_records", sa.Column("stage2_method", sa.String(length=32), nullable=True))

    op.execute(
        """
        UPDATE student_skill_evidence
        SET stage2_method = CASE WHEN source_type = 'learning_check' THEN 'check_passed' ELSE 'other' END
        WHERE stage = 'learning_completed' AND stage2_method IS NULL;
        """
    )
    op.execute(
        """
        UPDATE evidence_records
        SET stage2_method = CASE WHEN source_type = 'learning_check' THEN 'check_passed' ELSE 'other' END
        WHERE stage = 'learning_completed' AND stage2_method IS NULL;
        """
    )

    op.create_check_constraint(
        "ck_sse_stage2_method_valid",
        "student_skill_evidence",
        "stage2_method IS NULL OR stage2_method IN ('check_passed', 'other')",
    )
    op.create_check_constraint(
        "ck_sse_stage2_requires_method",
        "student_skill_evidence",
        "stage IS DISTINCT FROM 'learning_completed' OR stage2_method IS NOT NULL",
    )
    op.create_check_constraint(
        "ck_er_stage2_method_valid",
        "evidence_records",
        "stage2_method IS NULL OR stage2_method IN ('check_passed', 'other')",
    )
    op.create_check_constraint(
        "ck_er_stage2_requires_method",
        "evidence_records",
        "stage IS DISTINCT FROM 'learning_completed' OR stage2_method IS NOT NULL",
    )

    op.create_table(
        "skill_check_attempts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "student_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "skill_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("skills.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "check_item_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("skill_check_items.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("selected_option_key", sa.String(length=16), nullable=False),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.Column("attempted_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index(
        "ix_skill_check_attempts_lookup",
        "skill_check_attempts",
        ["tenant_id", "student_id", "skill_id", "attempted_at"],
    )

    op.execute("REVOKE ALL ON TABLE skill_check_attempts FROM PUBLIC;")
    op.execute("GRANT SELECT, INSERT ON TABLE skill_check_attempts TO prepai_app;")
    op.execute("GRANT SELECT ON TABLE skill_check_attempts TO prepai_platform;")
    enable_scoped_tenant_rls(
        "skill_check_attempts",
        allow_platform_read=True,
        app_write_predicate="public.is_university_tenant(tenant_id)",
        app_append_only=True,
    )


def downgrade() -> None:
    disable_scoped_tenant_rls("skill_check_attempts")
    op.execute("REVOKE ALL ON TABLE skill_check_attempts FROM prepai_platform;")
    op.execute("REVOKE ALL ON TABLE skill_check_attempts FROM prepai_app;")
    op.drop_index("ix_skill_check_attempts_lookup", table_name="skill_check_attempts")
    op.drop_table("skill_check_attempts")

    op.drop_constraint("ck_er_stage2_requires_method", "evidence_records", type_="check")
    op.drop_constraint("ck_er_stage2_method_valid", "evidence_records", type_="check")
    op.drop_constraint("ck_sse_stage2_requires_method", "student_skill_evidence", type_="check")
    op.drop_constraint("ck_sse_stage2_method_valid", "student_skill_evidence", type_="check")
    op.drop_column("evidence_records", "stage2_method")
    op.drop_column("student_skill_evidence", "stage2_method")

    for tbl in ("content_approval_events", "skill_check_items"):
        op.execute(f"REVOKE ALL ON TABLE {tbl} FROM prepai_platform;")
        op.execute(f"REVOKE ALL ON TABLE {tbl} FROM prepai_app;")

    op.execute("DROP TRIGGER IF EXISTS trg_question_skills_revert_question_approval ON question_skills;")
    op.execute("DROP TRIGGER IF EXISTS trg_skill_prereqs_revert_skill_approval ON skill_prerequisites;")
    for tbl in ("skills", "questions", "skill_check_items", "curated_resources"):
        op.execute(f"DROP TRIGGER IF EXISTS trg_{tbl}_log_auto_revert ON {tbl};")
        op.execute(f"DROP TRIGGER IF EXISTS trg_{tbl}_content_hash_and_revert ON {tbl};")
        op.drop_constraint(f"ck_{tbl}_approval_metadata", tbl, type_="check")

    op.execute("DROP FUNCTION IF EXISTS public.revert_question_on_skill_tag_change();")
    op.execute("DROP FUNCTION IF EXISTS public.revert_skill_on_prereq_change();")
    op.execute("DROP FUNCTION IF EXISTS public.log_catalog_auto_revert_event();")
    op.execute("DROP FUNCTION IF EXISTS public.catalog_sync_hash_and_auto_revert();")

    op.drop_index("ix_content_approval_events_item", table_name="content_approval_events")
    op.drop_table("content_approval_events")
    op.drop_index("ix_skill_check_items_skill_id", table_name="skill_check_items")
    op.drop_table("skill_check_items")

    for tbl in ("curated_resources", "questions", "skills"):
        for col in ("approved_content_sha256", "approved_at", "approved_by", "content_sha256"):
            op.drop_column(tbl, col)
