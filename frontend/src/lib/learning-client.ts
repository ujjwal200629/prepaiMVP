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
