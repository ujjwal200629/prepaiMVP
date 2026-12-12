"""Add diagnostic resume cursor index and append-only tenant-scoped question_problem_reports table.

Revision ID: 0008_phase2_q_reports_resume
Revises: 0007_phase2_checks_approvals
Create Date: 2026-12-12
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from app.db.rls import disable_scoped_tenant_rls, enable_scoped_tenant_rls


revision: str = "0008_phase2_q_reports_resume"
down_revision: Union[str, None] = "0007_phase2_checks_approvals"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "diagnostic_attempts",
        sa.Column("current_question_index", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_check_constraint(
        "ck_diag_attempts_current_idx_nonneg",
        "diagnostic_attempts",
        "current_question_index >= 0",
    )

    op.create_table(
        "question_problem_reports",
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
            "question_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("questions.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "attempt_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("diagnostic_attempts.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("reason_code", sa.String(length=48), nullable=False),
        sa.Column("short_note", sa.String(length=280), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="open"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint(
            "reason_code IN ('unclear_prompt', 'wrong_answer_key', 'typo_or_formatting', 'broken_example', 'other')",
            name="ck_qpr_reason_valid",
        ),
        sa.CheckConstraint("char_length(short_note) <= 280", name="ck_qpr_short_note_max_280"),
        sa.CheckConstraint("status IN ('open', 'reviewed', 'resolved')", name="ck_qpr_status_valid"),
    )
    op.create_index("ix_qpr_tenant_question", "question_problem_reports", ["tenant_id", "question_id", "created_at"])
    op.create_index("ix_qpr_question", "question_problem_reports", ["question_id", "created_at"])
    op.create_index(
        "uq_qpr_student_attempt_question",
        "question_problem_reports",
        ["tenant_id", "student_id", "attempt_id", "question_id"],
        unique=True,
        postgresql_where=sa.text("attempt_id IS NOT NULL"),
    )

    op.execute("REVOKE ALL ON TABLE question_problem_reports FROM PUBLIC;")
    op.execute("GRANT SELECT, INSERT ON TABLE question_problem_reports TO prepai_app;")
    op.execute("GRANT SELECT ON TABLE question_problem_reports TO prepai_platform;")
    enable_scoped_tenant_rls(
        "question_problem_reports",
        allow_platform_read=True,
        app_write_predicate="public.is_university_tenant(tenant_id)",
        app_append_only=True,
    )


def downgrade() -> None:
    disable_scoped_tenant_rls("question_problem_reports")
    op.execute("REVOKE ALL ON TABLE question_problem_reports FROM prepai_platform;")
    op.execute("REVOKE ALL ON TABLE question_problem_reports FROM prepai_app;")
    op.drop_index("uq_qpr_student_attempt_question", table_name="question_problem_reports")
    op.drop_index("ix_qpr_question", table_name="question_problem_reports")
    op.drop_index("ix_qpr_tenant_question", table_name="question_problem_reports")
    op.drop_table("question_problem_reports")

    op.drop_constraint("ck_diag_attempts_current_idx_nonneg", "diagnostic_attempts", type_="check")
    op.drop_column("diagnostic_attempts", "current_question_index")
