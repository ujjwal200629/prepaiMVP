"""Phase 2 core learning schema: read-only catalog, DAG cycle guard, controlled taxonomy, diagnostics, evidence, and <=4-item daily plans.

Revision ID: 0006_phase2_learning_core
Revises: 0005_slice_1_3b_invites_consents
Create Date: 2026-12-12
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from app.db.rls import disable_scoped_tenant_rls, enable_scoped_tenant_rls


revision: str = "0006_phase2_learning_core"
down_revision: Union[str, None] = "0005_slice_1_3b_invites_consents"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ------------------------------------------------------------------
    # 1. Global curated catalog tables (no tenant_id; SELECT only for app/platform)
    # ------------------------------------------------------------------
    op.create_table(
        "skills",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("track", sa.String(length=64), nullable=False, server_default="data_analyst"),
        sa.Column("slug", sa.String(length=100), nullable=False, unique=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("pillar", sa.String(length=64), nullable=False),
        sa.Column("difficulty", sa.SmallInteger(), nullable=False),
        sa.Column("is_core", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("estimated_mins", sa.Integer(), nullable=False, server_default="20"),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="DRAFT"),
        sa.Column("author_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint(
            "pillar IN ('spreadsheets', 'sql', 'python_basics', 'bi_storytelling')",
            name="ck_skills_pillar_valid",
        ),
        sa.CheckConstraint("difficulty BETWEEN 1 AND 3", name="ck_skills_difficulty_range"),
        sa.CheckConstraint("estimated_mins BETWEEN 5 AND 240", name="ck_skills_estimated_mins"),
        sa.CheckConstraint("status IN ('DRAFT', 'APPROVED', 'DEPRECATED')", name="ck_skills_status_valid"),
    )

    op.create_table(
        "skill_prerequisites",
        sa.Column(
            "skill_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("skills.id", ondelete="CASCADE"),
            primary_key=True,
            nullable=False,
        ),
        sa.Column(
            "prerequisite_skill_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("skills.id", ondelete="CASCADE"),
            primary_key=True,
            nullable=False,
        ),
        sa.Column("strength", sa.String(length=24), nullable=False, server_default="must_have"),
        sa.CheckConstraint("skill_id <> prerequisite_skill_id", name="ck_skill_prereq_not_self"),
        sa.CheckConstraint("strength IN ('must_have', 'recommended')", name="ck_skill_prereq_strength"),
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.prevent_skill_prerequisite_cycle()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            IF NEW.skill_id = NEW.prerequisite_skill_id THEN
                RAISE EXCEPTION 'Cycle detected: skill cannot depend on itself.';
            END IF;

            IF EXISTS (
                WITH RECURSIVE anc(id) AS (
                    SELECT sp.prerequisite_skill_id
                    FROM public.skill_prerequisites sp
                    WHERE sp.skill_id = NEW.prerequisite_skill_id
                    UNION
                    SELECT sp2.prerequisite_skill_id
                    FROM public.skill_prerequisites sp2
                    JOIN anc a ON sp2.skill_id = a.id
                )
                SELECT 1 FROM anc WHERE anc.id = NEW.skill_id
            ) THEN
                RAISE EXCEPTION 'Cycle detected in skill_prerequisites DAG.';
            END IF;

            RETURN NEW;
        END;
        $$;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_prevent_skill_prerequisite_cycle
        BEFORE INSERT OR UPDATE ON skill_prerequisites
        FOR EACH ROW
        EXECUTE FUNCTION public.prevent_skill_prerequisite_cycle();
        """
    )

    op.create_table(
        "questions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("track", sa.String(length=64), nullable=False, server_default="data_analyst"),
        sa.Column("slug", sa.String(length=100), nullable=False, unique=True),
        sa.Column("q_type", sa.String(length=32), nullable=False, server_default="mcq"),
        sa.Column("pillar", sa.String(length=64), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("options_json", postgresql.JSONB(), nullable=False),
        sa.Column("correct_option_key", sa.String(length=16), nullable=False),
        sa.Column("difficulty", sa.SmallInteger(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("sql_verification_json", postgresql.JSONB(), nullable=True),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="DRAFT"),
        sa.Column("source_author_note", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("q_type IN ('mcq', 'sql_concept')", name="ck_questions_q_type_valid"),
        sa.CheckConstraint(
            "pillar IN ('spreadsheets', 'sql', 'python_basics', 'bi_storytelling')",
            name="ck_questions_pillar_valid",
        ),
        sa.CheckConstraint("difficulty BETWEEN 1 AND 3", name="ck_questions_difficulty_range"),
        sa.CheckConstraint("status IN ('DRAFT', 'APPROVED', 'DEPRECATED')", name="ck_questions_status_valid"),
    )

    op.create_table(
        "question_skills",
        sa.Column(
            "question_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("questions.id", ondelete="CASCADE"),
            primary_key=True,
            nullable=False,
        ),
        sa.Column(
            "skill_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("skills.id", ondelete="CASCADE"),
            primary_key=True,
            nullable=False,
        ),
        sa.Column("weight", sa.Numeric(4, 2), nullable=False, server_default="1.00"),
    )

    op.create_table(
        "curated_resources",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "skill_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("skills.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("slug", sa.String(length=100), nullable=False, unique=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.Column("duration_mins", sa.Integer(), nullable=False),
        sa.Column("difficulty", sa.SmallInteger(), nullable=False),
        sa.Column("metadata_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="DRAFT"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint(
            "source_type IN ('official_docs', 'video', 'article', 'dataset')",
            name="ck_curated_resources_source_type",
        ),
        sa.CheckConstraint("duration_mins BETWEEN 1 AND 180", name="ck_curated_resources_duration"),
        sa.CheckConstraint("difficulty BETWEEN 1 AND 3", name="ck_curated_resources_difficulty"),
        sa.CheckConstraint("status IN ('DRAFT', 'APPROVED', 'DEPRECATED')", name="ck_curated_resources_status"),
    )
    op.create_index("ix_curated_resources_skill_id", "curated_resources", ["skill_id"])

    for tbl in ("skills", "skill_prerequisites", "questions", "question_skills", "curated_resources"):
        op.execute(f"REVOKE ALL ON TABLE {tbl} FROM PUBLIC;")
        op.execute(f"REVOKE ALL ON TABLE {tbl} FROM prepai_app;")
        op.execute(f"REVOKE ALL ON TABLE {tbl} FROM prepai_platform;")
        op.execute(f"GRANT SELECT ON TABLE {tbl} TO prepai_app;")
        op.execute(f"GRANT SELECT ON TABLE {tbl} TO prepai_platform;")

    # ------------------------------------------------------------------
    # 2. Tenant-scoped controlled department/batch lists & student profiles
    # ------------------------------------------------------------------
    op.create_table(
        "tenant_departments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("tenant_id", "id", name="uq_tenant_departments_tenant_id_id"),
    )
    op.create_index(
        "uq_tenant_departments_tenant_code",
        "tenant_departments",
        ["tenant_id", sa.text("lower(code)")],
        unique=True,
    )

    op.create_table(
        "tenant_batches",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("label", sa.String(length=160), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("tenant_id", "id", name="uq_tenant_batches_tenant_id_id"),
    )
    op.create_index(
        "uq_tenant_batches_tenant_code",
        "tenant_batches",
        ["tenant_id", sa.text("lower(code)")],
        unique=True,
    )

    op.create_table(
        "student_profiles",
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
        sa.Column("target_track", sa.String(length=64), nullable=False, server_default="data_analyst"),
        sa.Column("daily_minutes_budget", sa.Integer(), nullable=False, server_default="25"),
        sa.Column("department_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("batch_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("goal_confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("target_track = 'data_analyst'", name="ck_student_profiles_track_mvp"),
        sa.CheckConstraint("daily_minutes_budget BETWEEN 15 AND 60", name="ck_student_profiles_budget"),
        sa.ForeignKeyConstraint(
            ["tenant_id", "department_id"],
            ["tenant_departments.tenant_id", "tenant_departments.id"],
            ondelete="RESTRICT",
            name="fk_student_profiles_tenant_dept",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "batch_id"],
            ["tenant_batches.tenant_id", "tenant_batches.id"],
            ondelete="RESTRICT",
            name="fk_student_profiles_tenant_batch",
        ),
    )
    op.create_index(
        "uq_student_profiles_tenant_user",
        "student_profiles",
        ["tenant_id", "user_id"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )

    # ------------------------------------------------------------------
    # 3. Diagnostics, immutable answers, provisional pillar signals, evidence
    # ------------------------------------------------------------------
    op.create_table(
        "diagnostic_attempts",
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
        sa.Column("track", sa.String(length=64), nullable=False, server_default="data_analyst"),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="in_progress"),
        sa.Column("question_order_json", postgresql.JSONB(), nullable=False),
        sa.Column("draft_answers_json", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("overall_score_pct", sa.Numeric(5, 2), nullable=True),
        sa.Column("pillar_scores_json", postgresql.JSONB(), nullable=True),
        sa.Column("content_mode", sa.String(length=16), nullable=False, server_default="DRAFT"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("last_saved_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('in_progress', 'submitted')", name="ck_diag_attempts_status"),
        sa.CheckConstraint("content_mode IN ('DRAFT', 'APPROVED')", name="ck_diag_attempts_content_mode"),
    )
    op.create_index("ix_diagnostic_attempts_tenant_student", "diagnostic_attempts", ["tenant_id", "student_id", "submitted_at"])
    op.create_index(
        "uq_diagnostic_one_in_progress",
        "diagnostic_attempts",
        ["tenant_id", "student_id", "track"],
        unique=True,
        postgresql_where=sa.text("status = 'in_progress'"),
    )

    op.create_table(
        "attempt_answers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "attempt_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("diagnostic_attempts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "student_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "question_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("questions.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("selected_option_key", sa.String(length=16), nullable=False),
        sa.Column("is_correct", sa.Boolean(), nullable=False),
        sa.Column("answered_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("attempt_id", "question_id", name="uq_attempt_answers_attempt_question"),
    )
    op.create_index("ix_attempt_answers_tenant_attempt", "attempt_answers", ["tenant_id", "attempt_id"])

    op.create_table(
        "student_pillar_diagnostics",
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
            "attempt_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("diagnostic_attempts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("pillar", sa.String(length=64), nullable=False),
        sa.Column("items_tested", sa.Integer(), nullable=False),
        sa.Column("items_correct", sa.Integer(), nullable=False),
        sa.Column("score_pct", sa.Numeric(5, 2), nullable=False),
        sa.Column("provisional_band", sa.String(length=32), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint(
            "pillar IN ('spreadsheets', 'sql', 'python_basics', 'bi_storytelling')",
            name="ck_spd_pillar_valid",
        ),
        sa.CheckConstraint(
            "provisional_band IN ('needs_foundation', 'developing', 'strong_baseline', 'insufficient_items')",
            name="ck_spd_band_valid",
        ),
        sa.UniqueConstraint("attempt_id", "pillar", name="uq_spd_attempt_pillar"),
    )
    op.create_index("ix_spd_tenant_student_pillar", "student_pillar_diagnostics", ["tenant_id", "student_id", "pillar", "recorded_at"])

    op.create_table(
        "student_skill_evidence",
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
        sa.Column("stage", sa.String(length=32), nullable=True),
        sa.Column("confidence", sa.Numeric(4, 3), nullable=True),
        sa.Column("diagnostic_signal", sa.String(length=32), nullable=True),
        sa.Column("diagnostic_score_pct", sa.Numeric(5, 2), nullable=True),
        sa.Column("diagnostic_scope", sa.String(length=32), nullable=True),
        sa.Column("diagnostic_attempt_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("diagnostic_recorded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("source_type", sa.String(length=48), nullable=False),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("tenant_id", "student_id", "skill_id", name="uq_sse_tenant_student_skill"),
        sa.CheckConstraint(
            "stage IS NULL OR stage IN ('self_reported', 'learning_completed', 'assessment_verified', 'practically_demonstrated')",
            name="ck_sse_stage_valid",
        ),
        sa.CheckConstraint("confidence IS NULL OR (confidence >= 0 AND confidence <= 1)", name="ck_sse_confidence_range"),
        sa.CheckConstraint(
            "diagnostic_signal IS NULL OR diagnostic_signal IN ('needs_foundation', 'developing', 'strong')",
            name="ck_sse_diag_signal_valid",
        ),
        sa.CheckConstraint(
            "diagnostic_scope IS NULL OR diagnostic_scope IN ('pillar_cluster', 'skill_min3')",
            name="ck_sse_diag_scope_valid",
        ),
        sa.CheckConstraint(
            "NOT (source_type = 'baseline_diagnostic' AND stage IN ('learning_completed', 'assessment_verified', 'practically_demonstrated'))",
            name="ck_sse_baseline_never_stages_2_to_4",
        ),
        sa.CheckConstraint(
            "stage IS NOT NULL OR diagnostic_signal IS NOT NULL",
            name="ck_sse_no_empty_untested_row",
        ),
    )
    op.create_index("ix_sse_tenant_student", "student_skill_evidence", ["tenant_id", "student_id"])

    op.create_table(
        "evidence_records",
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
        sa.Column("stage", sa.String(length=32), nullable=True),
        sa.Column("diagnostic_signal", sa.String(length=32), nullable=True),
        sa.Column("source_type", sa.String(length=48), nullable=False),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("verifier_type", sa.String(length=32), nullable=False),
        sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint(
            "stage IS NULL OR stage IN ('self_reported', 'learning_completed', 'assessment_verified', 'practically_demonstrated')",
            name="ck_er_stage_valid",
        ),
    )
    op.create_index("ix_evidence_records_tenant_student", "evidence_records", ["tenant_id", "student_id", "captured_at"])

    # ------------------------------------------------------------------
    # 4. Daily plans (<= 4 items, deterministic)
    # ------------------------------------------------------------------
    op.create_table(
        "daily_plans",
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
        sa.Column("plan_date", sa.Date(), nullable=False),
        sa.Column("budget_mins", sa.Integer(), nullable=False),
        sa.Column("total_planned_mins", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="active"),
        sa.Column("content_mode", sa.String(length=16), nullable=False, server_default="DRAFT"),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("budget_mins BETWEEN 15 AND 60", name="ck_daily_plans_budget"),
        sa.CheckConstraint("status IN ('active', 'superseded', 'completed')", name="ck_daily_plans_status"),
        sa.CheckConstraint("content_mode IN ('DRAFT', 'APPROVED')", name="ck_daily_plans_content_mode"),
    )
    op.create_index(
        "uq_daily_plans_active_per_day",
        "daily_plans",
        ["tenant_id", "student_id", "plan_date"],
        unique=True,
        postgresql_where=sa.text("status = 'active'"),
    )

    op.create_table(
        "daily_plan_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "plan_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("daily_plans.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "student_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("item_order", sa.SmallInteger(), nullable=False),
        sa.Column(
            "skill_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("skills.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "resource_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("curated_resources.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("item_type", sa.String(length=32), nullable=False),
        sa.Column("estimated_mins", sa.Integer(), nullable=False),
        sa.Column("priority_score", sa.Numeric(8, 3), nullable=False),
        sa.Column("reason_text", sa.Text(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("item_order BETWEEN 1 AND 4", name="ck_daily_plan_items_max_4"),
        sa.UniqueConstraint("plan_id", "item_order", name="uq_daily_plan_items_order"),
    )
    op.create_index("ix_daily_plan_items_tenant_plan", "daily_plan_items", ["tenant_id", "plan_id"])

    # ------------------------------------------------------------------
    # 5. Tenant Grants & Fail-Closed RLS on ALL Phase 2 tenant tables
    # ------------------------------------------------------------------
    mutable_tenant_tables = (
        "tenant_departments",
        "tenant_batches",
        "student_profiles",
        "diagnostic_attempts",
        "student_skill_evidence",
        "daily_plans",
        "daily_plan_items",
    )
    append_only_tenant_tables = (
        "attempt_answers",
        "student_pillar_diagnostics",
        "evidence_records",
    )

    for tbl in mutable_tenant_tables:
        op.execute(f"REVOKE ALL ON TABLE {tbl} FROM PUBLIC;")
        op.execute(f"GRANT SELECT, INSERT, UPDATE ON TABLE {tbl} TO prepai_app;")
        op.execute(f"GRANT SELECT ON TABLE {tbl} TO prepai_platform;")
        enable_scoped_tenant_rls(
            tbl,
            allow_platform_read=True,
            app_write_predicate="public.is_university_tenant(tenant_id)",
        )

    for tbl in append_only_tenant_tables:
        op.execute(f"REVOKE ALL ON TABLE {tbl} FROM PUBLIC;")
        op.execute(f"GRANT SELECT, INSERT ON TABLE {tbl} TO prepai_app;")
        op.execute(f"GRANT SELECT ON TABLE {tbl} TO prepai_platform;")
        enable_scoped_tenant_rls(
            tbl,
            allow_platform_read=True,
            app_write_predicate="public.is_university_tenant(tenant_id)",
            app_append_only=True,
        )


def downgrade() -> None:
    tenant_tables = (
        "daily_plan_items",
        "daily_plans",
        "evidence_records",
        "student_skill_evidence",
        "student_pillar_diagnostics",
        "attempt_answers",
        "diagnostic_attempts",
        "student_profiles",
        "tenant_batches",
        "tenant_departments",
    )
    for tbl in tenant_tables:
        disable_scoped_tenant_rls(tbl)
        op.execute(f"REVOKE ALL ON TABLE {tbl} FROM prepai_platform;")
        op.execute(f"REVOKE ALL ON TABLE {tbl} FROM prepai_app;")

    op.drop_index("ix_daily_plan_items_tenant_plan", table_name="daily_plan_items")
    op.drop_table("daily_plan_items")
    op.drop_index("uq_daily_plans_active_per_day", table_name="daily_plans")
    op.drop_table("daily_plans")
    op.drop_index("ix_evidence_records_tenant_student", table_name="evidence_records")
    op.drop_table("evidence_records")
    op.drop_index("ix_sse_tenant_student", table_name="student_skill_evidence")
    op.drop_table("student_skill_evidence")
    op.drop_index("ix_spd_tenant_student_pillar", table_name="student_pillar_diagnostics")
    op.drop_table("student_pillar_diagnostics")
    op.drop_index("ix_attempt_answers_tenant_attempt", table_name="attempt_answers")
    op.drop_table("attempt_answers")
    op.drop_index("uq_diagnostic_one_in_progress", table_name="diagnostic_attempts")
    op.drop_index("ix_diagnostic_attempts_tenant_student", table_name="diagnostic_attempts")
    op.drop_table("diagnostic_attempts")
    op.drop_index("uq_student_profiles_tenant_user", table_name="student_profiles")
    op.drop_table("student_profiles")
    op.drop_index("uq_tenant_batches_tenant_code", table_name="tenant_batches")
    op.drop_table("tenant_batches")
    op.drop_index("uq_tenant_departments_tenant_code", table_name="tenant_departments")
    op.drop_table("tenant_departments")

    for tbl in ("curated_resources", "question_skills", "questions", "skill_prerequisites", "skills"):
        op.execute(f"REVOKE ALL ON TABLE {tbl} FROM prepai_platform;")
        op.execute(f"REVOKE ALL ON TABLE {tbl} FROM prepai_app;")

    op.drop_index("ix_curated_resources_skill_id", table_name="curated_resources")
    op.drop_table("curated_resources")
    op.drop_table("question_skills")
    op.drop_table("questions")
    op.execute("DROP TRIGGER IF EXISTS trg_prevent_skill_prerequisite_cycle ON skill_prerequisites;")
    op.execute("DROP FUNCTION IF EXISTS public.prevent_skill_prerequisite_cycle();")
    op.drop_table("skill_prerequisites")
    op.drop_table("skills")
