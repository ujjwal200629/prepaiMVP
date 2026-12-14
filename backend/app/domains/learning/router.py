"""FastAPI routes for Phase 2 deterministic student learning and aggregate-only university analytics."""

from __future__ import annotations

import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError

from app.core.config import Settings
from app.db.session import get_runtime_engine
from app.domains.auth.dependencies import (
    AuthenticatedPrincipal,
    get_app_settings,
    require_roles,
)
from app.domains.consents.router import require_required_consents
from app.domains.learning.analytics import (
    assign_student_taxonomy,
    assign_students_by_exact_emails,
    create_batch,
    create_department,
    get_university_aggregate_analytics,
    list_batches,
    list_departments,
)
from app.domains.learning.diagnostic import (
    AttemptAlreadySubmittedError,
    AttemptNotFoundError,
    ContentUnavailableError,
    LearningCheckCooldownError,
    RetakeCooldownError,
    complete_learning_check,
    get_diagnostic_attempt_view,
    get_diagnostic_history,
    get_skill_check_item,
    report_check_item_problem,
    report_question_problem,
    save_diagnostic_draft,
    start_or_resume_diagnostic,
    submit_diagnostic_attempt,
)
from app.domains.learning.planner import (
    compute_student_roadmap_and_gaps,
    generate_or_get_daily_plan,
    get_or_create_student_profile,
    mark_plan_item_done,
    update_student_goal_profile,
)


student_router = APIRouter(prefix="/api/v1/student", tags=["student-learning"])
university_router = APIRouter(prefix="/api/v1/university", tags=["university-learning"])


class UpdateProfileRequest(BaseModel):
    """Student goal & daily time budget (controlled dept/batch omitted)."""

    target_track: Literal["data_analyst"] = "data_analyst"
    daily_minutes_budget: int = Field(ge=15, le=60)


class SaveDiagnosticRequest(BaseModel):
    """Partial answers and active question cursor saved in-progress without grading."""

    answers: dict[str, str] = Field(default_factory=dict)
    current_question_index: int | None = Field(default=None, ge=0)


class ReportQuestionProblemRequest(BaseModel):
    """Short bounded problem report on a diagnostic question (untrusted free text capped <=280 chars)."""

    attempt_id: uuid.UUID | None = None
    reason_code: Literal[
        "unclear_prompt",
        "wrong_answer_key",
        "typo_or_formatting",
        "broken_example",
        "other",
    ]
    short_note: str = Field(default="", max_length=280)


class ReportCheckItemProblemRequest(BaseModel):
    """Short bounded problem report on a Stage 2 comprehension check item."""

    reason_code: Literal[
        "unclear_prompt",
        "wrong_answer_key",
        "typo_or_formatting",
        "broken_example",
        "other",
    ]
    short_note: str = Field(default="", max_length=280)


class SubmitDiagnosticRequest(BaseModel):
    """Final answer map merged with saved draft and graded deterministically."""

    answers: dict[str, str] = Field(default_factory=dict)


class CompleteLearningCheckRequest(BaseModel):
    """Separate Stage 2 check-item verification before promoting skill to learning_completed."""

    check_item_id: uuid.UUID
    selected_option_key: str = Field(min_length=1, max_length=16)


class CreateDepartmentRequest(BaseModel):
    code: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=1, max_length=160)


class CreateBatchRequest(BaseModel):
    code: str = Field(min_length=1, max_length=32)
    label: str = Field(min_length=1, max_length=160)


class AssignTaxonomyRequest(BaseModel):
    student_user_id: uuid.UUID
    department_id: uuid.UUID | None = None
    batch_id: uuid.UUID | None = None


class AssignByEmailRequest(BaseModel):
    """Narrow Option B exact-email cohort assignment (capped strictly at 200 emails)."""

    emails: list[str] = Field(min_length=1, max_length=200)
    department_id: uuid.UUID | None = None
    batch_id: uuid.UUID | None = None


class EmailCohortAssignmentResponse(BaseModel):
    """Uniform count-only response revealing zero per-email detail or cross-tenant existence."""

    assignments_applied: int


class DepartmentResponse(BaseModel):
    """Controlled tenant department item."""

    id: str
    code: str
    name: str
    is_active: bool


class DepartmentsListResponse(BaseModel):
    departments: list[DepartmentResponse]


class BatchResponse(BaseModel):
    """Controlled tenant batch item."""

    id: str
    code: str
    label: str
    is_active: bool


class BatchesListResponse(BaseModel):
    batches: list[BatchResponse]


class TaxonomyAssignmentResponse(BaseModel):
    """Confirmation of department/batch cohort assignment without echoing per-student identifiers."""

    assigned: bool
    department_id: str | None = None
    batch_id: str | None = None


class AnalyticsPrivacyPolicy(BaseModel):
    min_cohort_size: int
    complementary_suppression: bool
    per_student_views_enabled: bool


class OverallAggregateBucket(BaseModel):
    key: str
    total_students: int | None = None
    completed_students: int | None = None
    completion_rate_pct: float | None = None
    suppressed: bool
    suppression_reason: str | None = None
    completion_suppressed: bool
    completion_suppression_reason: str | None = None


class DepartmentAggregateBucket(OverallAggregateBucket):
    department_id: str | None = None
    code: str
    name: str


class BatchAggregateBucket(OverallAggregateBucket):
    batch_id: str | None = None
    code: str
    label: str


class PillarBandDistribution(BaseModel):
    pillar: str
    is_provisional: bool
    band_counts: dict[str, int | None]


class UniversityAnalyticsResponse(BaseModel):
    """Strict group-summaries-only university analytics schema (enforced by contract test)."""

    is_synthetic_demo: bool = False
    privacy_policy: AnalyticsPrivacyPolicy
    overall: OverallAggregateBucket
    by_department: list[DepartmentAggregateBucket]
    by_batch: list[BatchAggregateBucket]
    pillar_distribution: list[PillarBandDistribution]


def _err(
    status_code: int,
    code: str,
    message: str,
    request: Request,
    headers: dict[str, str] | None = None,
    extra: dict[str, object] | None = None,
) -> HTTPException:
    error_body: dict[str, object] = {
        "code": code,
        "message": message,
        "request_id": getattr(request.state, "request_id", ""),
    }
    if extra:
        error_body.update(extra)
    return HTTPException(
        status_code=status_code,
        detail={"error": error_body},
        headers=headers,
    )


@student_router.get("/profile")
def student_get_profile(
    principal: AuthenticatedPrincipal = Depends(require_required_consents),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, object]:
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        return get_or_create_student_profile(conn, tenant_id=principal.tenant_id, user_id=principal.user_id)


@student_router.put("/profile")
def student_put_profile(
    payload: UpdateProfileRequest,
    principal: AuthenticatedPrincipal = Depends(require_required_consents),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, object]:
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        return update_student_goal_profile(
            conn,
            tenant_id=principal.tenant_id,
            user_id=principal.user_id,
            target_track=payload.target_track,
            daily_minutes_budget=payload.daily_minutes_budget,
        )


@student_router.post("/diagnostic/start")
def student_start_diagnostic(
    request: Request,
    principal: AuthenticatedPrincipal = Depends(require_required_consents),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, object]:
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        try:
            return start_or_resume_diagnostic(
                conn, settings=settings, tenant_id=principal.tenant_id, student_id=principal.user_id
            )
        except RetakeCooldownError as exc:
            raise _err(
                status.HTTP_409_CONFLICT,
                exc.code,
                str(exc),
                request,
                extra={
                    "next_allowed_at": exc.next_eligible_at.isoformat(),
                    "next_allowed_date": exc.next_eligible_at.date().isoformat(),
                    "retry_after_seconds": exc.retry_after_seconds,
                },
            ) from exc
        except ContentUnavailableError as exc:
            raise _err(status.HTTP_503_SERVICE_UNAVAILABLE, exc.code, str(exc), request) from exc


@student_router.get("/diagnostic/history")
def student_diagnostic_history(
    principal: AuthenticatedPrincipal = Depends(require_required_consents),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, object]:
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        return {"attempts": get_diagnostic_history(conn, tenant_id=principal.tenant_id, student_id=principal.user_id)}


@student_router.get("/diagnostic/{attempt_id}")
def student_get_diagnostic(
    attempt_id: uuid.UUID,
    request: Request,
    principal: AuthenticatedPrincipal = Depends(require_required_consents),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, object]:
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        try:
            return get_diagnostic_attempt_view(
                conn, tenant_id=principal.tenant_id, student_id=principal.user_id, attempt_id=attempt_id
            )
        except AttemptNotFoundError as exc:
            raise _err(status.HTTP_404_NOT_FOUND, exc.code, str(exc), request) from exc


@student_router.patch("/diagnostic/{attempt_id}/save")
def student_save_diagnostic(
    attempt_id: uuid.UUID,
    payload: SaveDiagnosticRequest,
    request: Request,
    principal: AuthenticatedPrincipal = Depends(require_required_consents),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, object]:
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        try:
            return save_diagnostic_draft(
                conn,
                tenant_id=principal.tenant_id,
                student_id=principal.user_id,
                attempt_id=attempt_id,
                answers=payload.answers,
                current_question_index=payload.current_question_index,
            )
        except AttemptNotFoundError as exc:
            raise _err(status.HTTP_404_NOT_FOUND, exc.code, str(exc), request) from exc
        except AttemptAlreadySubmittedError as exc:
            raise _err(status.HTTP_409_CONFLICT, exc.code, str(exc), request) from exc


@student_router.post("/diagnostic/{attempt_id}/submit")
def student_submit_diagnostic(
    attempt_id: uuid.UUID,
    payload: SubmitDiagnosticRequest,
    request: Request,
    principal: AuthenticatedPrincipal = Depends(require_required_consents),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, object]:
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        try:
            return submit_diagnostic_attempt(
                conn,
                settings=settings,
                tenant_id=principal.tenant_id,
                student_id=principal.user_id,
                attempt_id=attempt_id,
                answers=payload.answers,
            )
        except AttemptNotFoundError as exc:
            raise _err(status.HTTP_404_NOT_FOUND, exc.code, str(exc), request) from exc
        except AttemptAlreadySubmittedError as exc:
            raise _err(status.HTTP_409_CONFLICT, exc.code, str(exc), request) from exc


@student_router.get("/roadmap")
def student_roadmap(
    principal: AuthenticatedPrincipal = Depends(require_required_consents),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, object]:
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        return compute_student_roadmap_and_gaps(
            conn, settings=settings, tenant_id=principal.tenant_id, student_id=principal.user_id
        )


@student_router.get("/plan/today")
def student_plan_today(
    principal: AuthenticatedPrincipal = Depends(require_required_consents),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, object]:
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        return generate_or_get_daily_plan(
            conn, settings=settings, tenant_id=principal.tenant_id, student_id=principal.user_id
        )


@student_router.post("/plan/recompute")
def student_plan_recompute(
    request: Request,
    principal: AuthenticatedPrincipal = Depends(require_required_consents),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, object]:
    decision = request.app.state.rate_limiter.check_and_consume(
        f"plan_recompute:{principal.tenant_id}:{principal.user_id}",
        limit=5,
        window_seconds=60,
    )
    if not decision.allowed:
        raise _err(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "RATE_LIMIT_EXCEEDED",
            "Too many plan recompute requests. Please wait before trying again.",
            request,
            headers={"Retry-After": str(decision.retry_after_seconds)},
            extra={"retry_after_seconds": decision.retry_after_seconds},
        )
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        return generate_or_get_daily_plan(
            conn,
            settings=settings,
            tenant_id=principal.tenant_id,
            student_id=principal.user_id,
            force_recompute=True,
        )


@student_router.post("/plan/items/{item_id}/complete")
def student_mark_plan_item_done(
    item_id: uuid.UUID,
    request: Request,
    principal: AuthenticatedPrincipal = Depends(require_required_consents),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, object]:
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        try:
            return mark_plan_item_done(
                conn,
                tenant_id=principal.tenant_id,
                student_id=principal.user_id,
                item_id=item_id,
            )
        except LookupError as exc:
            raise _err(status.HTTP_404_NOT_FOUND, "PLAN_ITEM_NOT_FOUND", str(exc), request) from exc


@student_router.get("/skills/{skill_id}/check-item")
def student_get_skill_check_item(
    skill_id: uuid.UUID,
    request: Request,
    principal: AuthenticatedPrincipal = Depends(require_required_consents),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, object]:
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        try:
            return get_skill_check_item(
                conn,
                settings=settings,
                tenant_id=principal.tenant_id,
                student_id=principal.user_id,
                skill_id=skill_id,
            )
        except LearningCheckCooldownError as exc:
            raise _err(
                status.HTTP_409_CONFLICT,
                exc.code,
                str(exc),
                request,
                extra={
                    "next_allowed_at": exc.next_eligible_at.isoformat(),
                    "next_allowed_date": exc.next_eligible_at.date().isoformat(),
                    "retry_after_seconds": exc.retry_after_seconds,
                    "attempts_used": exc.attempts_used,
                    "max_attempts": exc.max_attempts,
                },
            ) from exc
        except ContentUnavailableError as exc:
            raise _err(status.HTTP_503_SERVICE_UNAVAILABLE, exc.code, str(exc), request) from exc


@student_router.post("/skills/{skill_id}/complete-learning")
def student_complete_learning(
    skill_id: uuid.UUID,
    payload: CompleteLearningCheckRequest,
    request: Request,
    principal: AuthenticatedPrincipal = Depends(require_required_consents),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, object]:
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        try:
            return complete_learning_check(
                conn,
                settings=settings,
                tenant_id=principal.tenant_id,
                student_id=principal.user_id,
                skill_id=skill_id,
                check_item_id=payload.check_item_id,
                selected_option_key=payload.selected_option_key,
            )
        except LearningCheckCooldownError as exc:
            raise _err(
                status.HTTP_409_CONFLICT,
                exc.code,
                str(exc),
                request,
                extra={
                    "next_allowed_at": exc.next_eligible_at.isoformat(),
                    "next_allowed_date": exc.next_eligible_at.date().isoformat(),
                    "retry_after_seconds": exc.retry_after_seconds,
                    "attempts_used": exc.attempts_used,
                    "max_attempts": exc.max_attempts,
                },
            ) from exc
        except ValueError as exc:
            raise _err(status.HTTP_400_BAD_REQUEST, "INVALID_LEARNING_CHECK", str(exc), request) from exc


@student_router.post("/questions/{question_id}/report-problem")
def student_report_question_problem(
    question_id: uuid.UUID,
    payload: ReportQuestionProblemRequest,
    request: Request,
    principal: AuthenticatedPrincipal = Depends(require_required_consents),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, object]:
    decision = request.app.state.rate_limiter.check_and_consume(
        f"question_report:{principal.tenant_id}:{principal.user_id}",
        limit=10,
        window_seconds=60,
    )
    if not decision.allowed:
        raise _err(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "RATE_LIMIT_EXCEEDED",
            "Too many problem reports submitted. Please wait before reporting another question.",
            request,
            headers={"Retry-After": str(decision.retry_after_seconds)},
            extra={"retry_after_seconds": decision.retry_after_seconds},
        )
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        try:
            return report_question_problem(
                conn,
                tenant_id=principal.tenant_id,
                student_id=principal.user_id,
                question_id=question_id,
                reason_code=payload.reason_code,
                short_note=payload.short_note,
                attempt_id=payload.attempt_id,
            )
        except LookupError as exc:
            raise _err(status.HTTP_404_NOT_FOUND, "NOT_FOUND", str(exc), request) from exc
        except ValueError as exc:
            raise _err(status.HTTP_422_UNPROCESSABLE_ENTITY, "INVALID_REPORT", str(exc), request) from exc


@student_router.post("/check-items/{check_item_id}/report-problem")
def student_report_check_item_problem(
    check_item_id: uuid.UUID,
    payload: ReportCheckItemProblemRequest,
    request: Request,
    principal: AuthenticatedPrincipal = Depends(require_required_consents),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, object]:
    decision = request.app.state.rate_limiter.check_and_consume(
        f"question_report:{principal.tenant_id}:{principal.user_id}",
        limit=10,
        window_seconds=60,
    )
    if not decision.allowed:
        raise _err(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "RATE_LIMIT_EXCEEDED",
            "Too many problem reports submitted. Please wait before reporting another question.",
            request,
            headers={"Retry-After": str(decision.retry_after_seconds)},
            extra={"retry_after_seconds": decision.retry_after_seconds},
        )
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        try:
            return report_check_item_problem(
                conn,
                tenant_id=principal.tenant_id,
                student_id=principal.user_id,
                check_item_id=check_item_id,
                reason_code=payload.reason_code,
                short_note=payload.short_note,
            )
        except LookupError as exc:
            raise _err(status.HTTP_404_NOT_FOUND, "NOT_FOUND", str(exc), request) from exc
        except ValueError as exc:
            raise _err(status.HTTP_422_UNPROCESSABLE_ENTITY, "INVALID_REPORT", str(exc), request) from exc


@university_router.post("/departments", status_code=status.HTTP_201_CREATED, response_model=DepartmentResponse)
def uni_create_department(
    payload: CreateDepartmentRequest,
    request: Request,
    principal: AuthenticatedPrincipal = Depends(require_roles("university_admin")),
    settings: Settings = Depends(get_app_settings),
) -> DepartmentResponse:
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        try:
            return DepartmentResponse(
                **create_department(
                    conn,
                    tenant_id=principal.tenant_id,
                    actor_id=principal.user_id,
                    actor_role=principal.role,
                    code=payload.code,
                    name=payload.name,
                )
            )
        except IntegrityError as exc:
            raise _err(status.HTTP_409_CONFLICT, "DEPARTMENT_EXISTS", "Department code already exists in tenant.", request) from exc


@university_router.get("/departments", response_model=DepartmentsListResponse)
def uni_list_departments(
    principal: AuthenticatedPrincipal = Depends(require_roles("university_admin", "university_staff")),
    settings: Settings = Depends(get_app_settings),
) -> DepartmentsListResponse:
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        return DepartmentsListResponse(
            departments=[DepartmentResponse(**d) for d in list_departments(conn, tenant_id=principal.tenant_id)]
        )


@university_router.post("/batches", status_code=status.HTTP_201_CREATED, response_model=BatchResponse)
def uni_create_batch(
    payload: CreateBatchRequest,
    request: Request,
    principal: AuthenticatedPrincipal = Depends(require_roles("university_admin")),
    settings: Settings = Depends(get_app_settings),
) -> BatchResponse:
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        try:
            return BatchResponse(
                **create_batch(
                    conn,
                    tenant_id=principal.tenant_id,
                    actor_id=principal.user_id,
                    actor_role=principal.role,
                    code=payload.code,
                    label=payload.label,
                )
            )
        except IntegrityError as exc:
            raise _err(status.HTTP_409_CONFLICT, "BATCH_EXISTS", "Batch code already exists in tenant.", request) from exc


@university_router.get("/batches", response_model=BatchesListResponse)
def uni_list_batches(
    principal: AuthenticatedPrincipal = Depends(require_roles("university_admin", "university_staff")),
    settings: Settings = Depends(get_app_settings),
) -> BatchesListResponse:
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        return BatchesListResponse(
            batches=[BatchResponse(**b) for b in list_batches(conn, tenant_id=principal.tenant_id)]
        )


@university_router.patch("/assignments", response_model=TaxonomyAssignmentResponse)
def uni_assign_taxonomy(
    payload: AssignTaxonomyRequest,
    request: Request,
    principal: AuthenticatedPrincipal = Depends(require_roles("university_admin")),
    settings: Settings = Depends(get_app_settings),
) -> TaxonomyAssignmentResponse:
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        try:
            return TaxonomyAssignmentResponse(
                **assign_student_taxonomy(
                    conn,
                    tenant_id=principal.tenant_id,
                    actor_id=principal.user_id,
                    actor_role=principal.role,
                    student_user_id=payload.student_user_id,
                    department_id=payload.department_id,
                    batch_id=payload.batch_id,
                )
            )
        except LookupError as exc:
            raise _err(status.HTTP_404_NOT_FOUND, "STUDENT_NOT_FOUND", str(exc), request) from exc


@university_router.post("/assignments/by-email", response_model=EmailCohortAssignmentResponse)
def uni_assign_by_email(
    payload: AssignByEmailRequest,
    request: Request,
    principal: AuthenticatedPrincipal = Depends(require_roles("university_admin")),
    settings: Settings = Depends(get_app_settings),
) -> EmailCohortAssignmentResponse:
    """Assign existing verified same-tenant students to department/batch by exact institutional email."""
    decision = request.app.state.rate_limiter.check_and_consume(
        f"uni_email_assign:{principal.tenant_id}:{principal.user_id}",
        limit=settings.university_email_assignment_rate_limit,
        window_seconds=settings.university_email_assignment_window_seconds,
    )
    if not decision.allowed:
        raise _err(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "RATE_LIMIT_EXCEEDED",
            "Too many cohort email assignment requests. Please wait before trying again.",
            request,
            headers={"Retry-After": str(decision.retry_after_seconds)},
            extra={"retry_after_seconds": decision.retry_after_seconds},
        )

    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        try:
            return EmailCohortAssignmentResponse(
                **assign_students_by_exact_emails(
                    conn,
                    tenant_id=principal.tenant_id,
                    actor_id=principal.user_id,
                    actor_role=principal.role,
                    emails=payload.emails,
                    department_id=payload.department_id,
                    batch_id=payload.batch_id,
                )
            )
        except LookupError as exc:
            raise _err(status.HTTP_404_NOT_FOUND, "COHORT_NOT_FOUND", str(exc), request) from exc


@university_router.get("/analytics", response_model=UniversityAnalyticsResponse)
def uni_aggregate_analytics(
    principal: AuthenticatedPrincipal = Depends(require_roles("university_admin", "university_staff")),
    settings: Settings = Depends(get_app_settings),
) -> UniversityAnalyticsResponse:
    engine = get_runtime_engine(settings.database_url)
    with engine.begin() as conn:
        return UniversityAnalyticsResponse(
            **get_university_aggregate_analytics(conn, tenant_id=principal.tenant_id)
        )
