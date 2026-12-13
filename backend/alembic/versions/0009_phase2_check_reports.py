"""Extend question_problem_reports cleanly to support Stage 2 skill_check_items as well as diagnostic questions.

Revision ID: 0009_phase2_check_reports
Revises: 0008_phase2_q_reports_resume
Create Date: 2026-12-13
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "0009_phase2_check_reports"
down_revision: Union[str, None] = "0008_phase2_q_reports_resume"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column("question_problem_reports", "question_id", existing_type=postgresql.UUID(as_uuid=True), nullable=True)
    op.add_column(
        "question_problem_reports",
        sa.Column(
            "check_item_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("skill_check_items.id", ondelete="RESTRICT"),
            nullable=True,
        ),
    )
    op.create_check_constraint(
        "ck_qpr_exactly_one_target",
        "question_problem_reports",
        "((question_id IS NOT NULL)::int + (check_item_id IS NOT NULL)::int) = 1",
    )
    op.create_index("ix_qpr_check_item", "question_problem_reports", ["check_item_id", "created_at"])
    op.create_index(
        "uq_qpr_student_check_item",
        "question_problem_reports",
        ["tenant_id", "student_id", "check_item_id"],
        unique=True,
        postgresql_where=sa.text("check_item_id IS NOT NULL"),
    )


def downgrade() -> None:
    op.execute("DELETE FROM question_problem_reports WHERE question_id IS NULL;")
    op.drop_index("uq_qpr_student_check_item", table_name="question_problem_reports")
    op.drop_index("ix_qpr_check_item", table_name="question_problem_reports")
    op.drop_constraint("ck_qpr_exactly_one_target", "question_problem_reports", type_="check")
    op.drop_column("question_problem_reports", "check_item_id")
    op.alter_column("question_problem_reports", "question_id", existing_type=postgresql.UUID(as_uuid=True), nullable=False)
