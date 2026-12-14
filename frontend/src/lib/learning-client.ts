/**
 * Phase 2 Student & University learning API client.
 * Uses memory-only access JWT + cookie CSRF flow via auth-client.ts (never localStorage).
 */

import { ApiError, apiFetch, parseApiError } from "@/lib/auth-client";

export interface StudentProfile {
  profile_id: string;
  target_track: "data_analyst";
  daily_minutes_budget: number;
  department_id: string | null;
  batch_id: string | null;
  goal_confirmed_at: string | null;
}

export interface DailyPlanItem {
  item_id: string;
  item_order: number;
  skill_id: string;
  skill_slug: string;
  skill_name: string;
  pillar: string;
  resource_id: string | null;
  resource_title: string | null;
  resource_url: string | null;
  resource_source_type: string | null;
  item_type: string;
  estimated_mins: number;
  priority_score: number;
  reason_text: string;
  completed_at: string | null;
}

export interface DailyPlanResponse {
  plan_id: string;
  plan_date: string;
  budget_mins: number;
  total_planned_mins: number;
  status: string;
  draft_content_banner: boolean;
  items: DailyPlanItem[];
}

export interface MarkDoneResponse {
  item_id: string;
  plan_id: string;
  skill_id: string;
  completed_at: string;
  stage2_promoted: boolean;
}

export function isConsentRequiredError(err: unknown): boolean {
  return err instanceof ApiError && err.status === 403 && err.code === "CONSENT_REQUIRED";
}

export interface StudentConsentGateResponse {
  simulated?: boolean;
  show_ai_provider_status?: boolean;
}

export async function checkStudentConsentGate(): Promise<StudentConsentGateResponse> {
  const res = await apiFetch("/api/v1/student/dashboard", { method: "GET" });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as StudentConsentGateResponse;
}

export async function fetchStudentProfile(): Promise<StudentProfile> {
  const res = await apiFetch("/api/v1/student/profile", { method: "GET" });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as StudentProfile;
}

export async function updateStudentProfile(input: {
  target_track: "data_analyst";
  daily_minutes_budget: number;
}): Promise<StudentProfile> {
  const res = await apiFetch("/api/v1/student/profile", {
    method: "PUT",
    body: JSON.stringify(input),
  });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as StudentProfile;
}

export async function fetchTodayPlan(): Promise<DailyPlanResponse> {
  const res = await apiFetch("/api/v1/student/plan/today", { method: "GET" });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as DailyPlanResponse;
}

export async function recomputeTodayPlan(): Promise<DailyPlanResponse> {
  const res = await apiFetch("/api/v1/student/plan/recompute", { method: "POST" });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as DailyPlanResponse;
}

export async function markPlanItemDone(itemId: string): Promise<MarkDoneResponse> {
  const res = await apiFetch(`/api/v1/student/plan/items/${encodeURIComponent(itemId)}/complete`, {
    method: "POST",
  });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as MarkDoneResponse;
}

export interface DiagnosticOption {
  key: string;
  text: string;
}

export interface DiagnosticQuestion {
  question_id: string;
  slug: string;
  pillar: string;
  q_type: string;
  difficulty: number;
  status: string;
  prompt: string;
  options: DiagnosticOption[];
}

export interface DiagnosticStartOrResumeResponse {
  attempt_id: string;
  status: "in_progress";
  track: string;
  resumed: boolean;
  draft_content_banner: boolean;
  started_at: string;
  last_saved_at: string;
  current_question_index: number;
  draft_answers: Record<string, string>;
  questions: DiagnosticQuestion[];
}

export interface DiagnosticSaveResponse {
  attempt_id: string;
  status: string;
  current_question_index: number;
  draft_answers: Record<string, string>;
  last_saved_at: string;
}

export interface DiagnosticPillarResult {
  pillar: string;
  items_tested: number;
  items_correct: number;
  score_pct: number;
  provisional_band: string;
  insufficient_items?: boolean;
  is_provisional: boolean;
}

export interface DiagnosticItemFeedback {
  question_id: string;
  slug: string;
  pillar: string;
  prompt: string;
  options: DiagnosticOption[];
  selected_option_key: string;
  correct_option_key: string;
  is_correct: boolean;
  explanation: string;
}

export interface DiagnosticSubmittedResponse {
  attempt_id: string;
  status: "submitted";
  track: string;
  is_provisional: boolean;
  already_submitted: boolean;
  draft_content_banner: boolean;
  items_correct?: number;
  items_total?: number;
  pillar_results: DiagnosticPillarResult[];
  item_feedback: DiagnosticItemFeedback[];
  submitted_at: string | null;
}

export interface DiagnosticHistoryEntry {
  attempt_id: string;
  track: string;
  status: "in_progress" | "submitted";
  pillar_results: DiagnosticPillarResult[];
  content_mode: string;
  started_at: string;
  submitted_at: string | null;
}

export type QuestionReportReason =
  | "unclear_prompt"
  | "wrong_answer_key"
  | "typo_or_formatting"
  | "broken_example"
  | "other";

export interface QuestionProblemReportResponse {
  report_id: string;
  question_id: string;
  attempt_id: string | null;
  reason_code: QuestionReportReason;
  short_note: string;
  status: string;
  already_reported: boolean;
  created_at: string;
}

export async function fetchDiagnosticHistory(): Promise<DiagnosticHistoryEntry[]> {
  const res = await apiFetch("/api/v1/student/diagnostic/history", { method: "GET" });
  if (!res.ok) throw await parseApiError(res);
  const body = (await res.json()) as { attempts?: DiagnosticHistoryEntry[] };
  return body.attempts ?? [];
}

export async function startOrResumeDiagnostic(): Promise<DiagnosticStartOrResumeResponse> {
  const res = await apiFetch("/api/v1/student/diagnostic/start", { method: "POST" });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as DiagnosticStartOrResumeResponse;
}

export async function fetchDiagnosticAttempt(
  attemptId: string,
): Promise<DiagnosticStartOrResumeResponse | DiagnosticSubmittedResponse> {
  const res = await apiFetch(`/api/v1/student/diagnostic/${encodeURIComponent(attemptId)}`, { method: "GET" });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as DiagnosticStartOrResumeResponse | DiagnosticSubmittedResponse;
}

export async function saveDiagnosticProgress(
  attemptId: string,
  payload: { answers: Record<string, string>; current_question_index?: number },
): Promise<DiagnosticSaveResponse> {
  const res = await apiFetch(`/api/v1/student/diagnostic/${encodeURIComponent(attemptId)}/save`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as DiagnosticSaveResponse;
}

export async function submitDiagnosticAttempt(
  attemptId: string,
  answers: Record<string, string>,
): Promise<DiagnosticSubmittedResponse> {
  const res = await apiFetch(`/api/v1/student/diagnostic/${encodeURIComponent(attemptId)}/submit`, {
    method: "POST",
    body: JSON.stringify({ answers }),
  });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as DiagnosticSubmittedResponse;
}

export async function reportQuestionProblem(
  questionId: string,
  payload: {
    attempt_id?: string | null;
    reason_code: QuestionReportReason;
    short_note: string;
  },
): Promise<QuestionProblemReportResponse> {
  const res = await apiFetch(`/api/v1/student/questions/${encodeURIComponent(questionId)}/report-problem`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as QuestionProblemReportResponse;
}

export interface SkillResource {
  resource_id: string;
  slug: string;
  title: string;
  url: string;
  source_type: string;
  duration_mins: number;
  difficulty: number;
  metadata_note: string | null;
  status: string;
}

export interface SkillCheckStatus {
  attempts_used: number;
  max_attempts: number;
  attempts_remaining: number;
  items_passed_in_round?: number;
  items_required?: number;
  in_cooldown: boolean;
  next_allowed_at: string | null;
  retry_after_seconds: number;
}

export interface RoadmapDiagnosticEstimate {
  signal: string;
  score_pct: number | null;
  scope: string | null;
  is_provisional: boolean;
}

export interface RoadmapSkill {
  skill_id: string;
  slug: string;
  name: string;
  pillar: string;
  difficulty: number;
  is_core: boolean;
  estimated_mins: number;
  status: string;
  stage: number;
  stage_code: string | null;
  stage_label: string;
  stage2_method: string | null;
  confidence: number | null;
  diagnostic_estimate: RoadmapDiagnosticEstimate | null;
  pillar_provisional: {
    pillar: string;
    items_tested: number;
    items_correct: number;
    score_pct: number;
    provisional_band: string;
    is_provisional: boolean;
    recorded_at: string;
  } | null;
  prerequisite_slugs: string[];
  prerequisite_names: string[];
  unmet_must_have_prereqs: number;
  downstream_unlocks: number;
  topo_rank: number;
  is_next_up: boolean;
  check_status: SkillCheckStatus;
  resources: SkillResource[];
}

export interface RoadmapResponse {
  track: string;
  draft_content_banner: boolean;
  pillar_diagnostics: Array<{
    pillar: string;
    items_tested: number;
    items_correct: number;
    score_pct: number;
    provisional_band: string;
    is_provisional: boolean;
    recorded_at: string;
  }>;
  skills: RoadmapSkill[];
  gaps: RoadmapSkill[];
}

export interface CheckItemQuestion {
  check_item_id: string;
  slug: string;
  difficulty: number;
  status: string;
  prompt: string;
  options: DiagnosticOption[];
}

export interface FetchCheckItemResponse {
  skill_id: string;
  draft_content_banner: boolean;
  attempts_used: number;
  max_attempts: number;
  attempts_remaining: number;
  items_passed_in_round?: number;
  items_required?: number;
  resources?: Array<{
    resource_id: string;
    slug: string;
    title: string;
    url: string;
    duration_mins: number;
    difficulty: number;
    status: string;
  }>;
  check_item: CheckItemQuestion;
}

export interface CompleteCheckResponse {
  passed: boolean;
  skill_promoted?: boolean;
  items_passed_in_round?: number;
  items_required?: number;
  stage: string | null;
  stage2_method: string | null;
  confidence?: number;
  explanation?: string;
  attempts_remaining?: number;
  retry_cooldown_seconds?: number;
  next_allowed_at?: string | null;
  attempts_exhausted?: boolean;
  review_resources_first?: boolean;
}

export interface CheckItemProblemReportResponse {
  report_id: string;
  check_item_id: string;
  reason_code: QuestionReportReason;
  short_note: string;
  status: string;
  already_reported: boolean;
  created_at: string;
}

export async function fetchStudentRoadmap(): Promise<RoadmapResponse> {
  const res = await apiFetch("/api/v1/student/roadmap", { method: "GET" });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as RoadmapResponse;
}

export async function fetchSkillCheckItem(skillId: string): Promise<FetchCheckItemResponse> {
  const res = await apiFetch(`/api/v1/student/skills/${encodeURIComponent(skillId)}/check-item`, {
    method: "GET",
  });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as FetchCheckItemResponse;
}

export async function completeSkillCheck(
  skillId: string,
  payload: { check_item_id: string; selected_option_key: string },
): Promise<CompleteCheckResponse> {
  const res = await apiFetch(`/api/v1/student/skills/${encodeURIComponent(skillId)}/complete-learning`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as CompleteCheckResponse;
}

export async function reportCheckItemProblem(
  checkItemId: string,
  payload: { reason_code: QuestionReportReason; short_note: string },
): Promise<CheckItemProblemReportResponse> {
  const res = await apiFetch(`/api/v1/student/check-items/${encodeURIComponent(checkItemId)}/report-problem`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as CheckItemProblemReportResponse;
}

export interface UniversityDepartment {
  id: string;
  code: string;
  name: string;
  is_active: boolean;
}

export interface UniversityBatch {
  id: string;
  code: string;
  label: string;
  is_active: boolean;
}

export interface UniversityCohortBucket {
  key: string;
  department_id?: string | null;
  batch_id?: string | null;
  code?: string;
  name?: string;
  label?: string;
  total_students: number | null;
  completed_students: number | null;
  completion_rate_pct: number | null;
  suppressed: boolean;
  suppression_reason: string | null;
  completion_suppressed: boolean;
  completion_suppression_reason: string | null;
}

export interface UniversityPillarDist {
  pillar: string;
  is_provisional: boolean;
  band_counts: Record<string, number | null>;
}

export interface UniversityAnalyticsResponse {
  privacy_policy: {
    min_cohort_size: number;
    complementary_suppression: boolean;
    per_student_views_enabled: boolean;
  };
  overall: UniversityCohortBucket;
  by_department: UniversityCohortBucket[];
  by_batch: UniversityCohortBucket[];
  pillar_distribution: UniversityPillarDist[];
}

export async function fetchUniversityAnalytics(): Promise<UniversityAnalyticsResponse> {
  const res = await apiFetch("/api/v1/university/analytics", { method: "GET" });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as UniversityAnalyticsResponse;
}

export async function fetchUniversityDepartments(): Promise<UniversityDepartment[]> {
  const res = await apiFetch("/api/v1/university/departments", { method: "GET" });
  if (!res.ok) throw await parseApiError(res);
  const body = (await res.json()) as { departments?: UniversityDepartment[] };
  return body.departments ?? [];
}

export async function createUniversityDepartment(payload: { code: string; name: string }): Promise<UniversityDepartment> {
  const res = await apiFetch("/api/v1/university/departments", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as UniversityDepartment;
}

export async function fetchUniversityBatches(): Promise<UniversityBatch[]> {
  const res = await apiFetch("/api/v1/university/batches", { method: "GET" });
  if (!res.ok) throw await parseApiError(res);
  const body = (await res.json()) as { batches?: UniversityBatch[] };
  return body.batches ?? [];
}

export async function createUniversityBatch(payload: { code: string; label: string }): Promise<UniversityBatch> {
  const res = await apiFetch("/api/v1/university/batches", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as UniversityBatch;
}

export async function assignUniversityStudentsByEmail(payload: {
  emails: string[];
  department_id?: string | null;
  batch_id?: string | null;
}): Promise<{ assignments_applied: number }> {
  const res = await apiFetch("/api/v1/university/assignments/by-email", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as { assignments_applied: number };
}

export interface AdminInviteCounts {
  pending: number;
  accepted: number;
  revoked: number;
  expired: number;
}

export interface AdminPendingInvite {
  id: string;
  email: string;
  role: "student" | "university_staff" | "university_admin";
  department_id: string | null;
  batch_id: string | null;
  expires_at: string;
  created_at: string;
}

export interface AdminInvitesListResponse {
  counts: AdminInviteCounts;
  invites: AdminPendingInvite[];
}

export async function fetchAdminInvites(): Promise<AdminInvitesListResponse> {
  const res = await apiFetch("/api/v1/admin/invites", { method: "GET" });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as AdminInvitesListResponse;
}

export async function createAdminInvite(payload: {
  email: string;
  role: "student" | "university_staff" | "university_admin";
  department_id?: string | null;
  batch_id?: string | null;
}): Promise<AdminPendingInvite> {
  const res = await apiFetch("/api/v1/admin/invites", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as AdminPendingInvite;
}

export async function revokeAdminInvite(inviteId: string): Promise<{ revoked: boolean; invite_id: string }> {
  const res = await apiFetch(`/api/v1/admin/invites/${encodeURIComponent(inviteId)}/revoke`, {
    method: "POST",
  });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as { revoked: boolean; invite_id: string };
}
