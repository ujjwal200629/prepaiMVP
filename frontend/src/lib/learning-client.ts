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
