"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { GoalBudgetForm } from "@/components/GoalBudgetForm";
import { PortalShell } from "@/components/PortalShell";
import { StudentNav } from "@/components/StudentNav";
import { useAuth } from "@/context/AuthContext";
import { ApiError, apiFetch } from "@/lib/auth-client";
import {
  checkStudentConsentGate,
  type DailyPlanResponse,
  fetchStudentProfile,
  fetchTodayPlan,
  isConsentRequiredError,
  markPlanItemDone,
  recomputeTodayPlan,
  type StudentProfile,
  updateStudentProfile,
} from "@/lib/learning-client";

interface AiProviderStatus {
  provider: string;
  simulated: boolean;
  ollama_enabled: boolean;
  hosted_enabled: boolean;
  task_types: string[];
}

export default function StudentDashboardPage() {
  const { status } = useAuth();
  const router = useRouter();
  const routerRef = useRef(router);
  routerRef.current = router;

  const [profile, setProfile] = useState<StudentProfile | null>(null);
  const [plan, setPlan] = useState<DailyPlanResponse | null>(null);
  const [aiStatus, setAiStatus] = useState<AiProviderStatus | null>(null);
  const [showAiDebug, setShowAiDebug] = useState(false);
  const [loading, setLoading] = useState(true);
  const [recomputing, setRecomputing] = useState(false);
  const [markingItemId, setMarkingItemId] = useState<string | null>(null);
  const [showBudgetEditor, setShowBudgetEditor] = useState(false);
  const [error, setError] = useState("");

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    try {
      // Preserves Phase 1 consent gate entrypoint before loading Phase 2 learning data
      const gate = await checkStudentConsentGate();
      const isDevDebug = Boolean(gate.show_ai_provider_status);

      const [loadedProfile, loadedPlan, aiRes] = await Promise.all([
        fetchStudentProfile(),
        fetchTodayPlan(),
        isDevDebug ? apiFetch("/api/v1/ai/provider-status", { method: "GET" }) : Promise.resolve(null),
      ]);
      const aiJson = aiRes && aiRes.ok ? ((await aiRes.json()) as AiProviderStatus) : null;

      setProfile(loadedProfile);
      setPlan(loadedPlan);
      setShowAiDebug(isDevDebug && Boolean(aiJson));
      setAiStatus(aiJson);
      setError("");
    } catch (err) {
      if (isConsentRequiredError(err)) {
        routerRef.current.replace("/student/consent");
        return;
      }
      setError(err instanceof ApiError ? err.message : "Could not load student dashboard.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (status === "authenticated") {
      void loadDashboard();
    }
  }, [status, loadDashboard]);

  async function handleRecompute() {
    setRecomputing(true);
    setError("");
    try {
      const updatedPlan = await recomputeTodayPlan();
      setPlan(updatedPlan);
    } catch (err) {
      if (isConsentRequiredError(err)) {
        router.replace("/student/consent");
        return;
      }
      setError(err instanceof ApiError ? err.message : "Could not recompute daily plan.");
    } finally {
      setRecomputing(false);
    }
  }

  async function handleMarkDone(itemId: string) {
    setMarkingItemId(itemId);
    setError("");
    try {
      const res = await markPlanItemDone(itemId);
      setPlan((prev) =>
        prev
          ? {
              ...prev,
              items: prev.items.map((it) =>
                it.item_id === itemId ? { ...it, completed_at: res.completed_at } : it,
              ),
            }
          : prev,
      );
    } catch (err) {
      if (isConsentRequiredError(err)) {
        router.replace("/student/consent");
        return;
      }
      setError(err instanceof ApiError ? err.message : "Could not mark plan item done.");
    } finally {
      setMarkingItemId(null);
    }
  }

  async function handleSaveGoalBudget(input: { target_track: "data_analyst"; daily_minutes_budget: number }) {
    const updatedProfile = await updateStudentProfile(input);
    setProfile(updatedProfile);
    const updatedPlan = await fetchTodayPlan();
    setPlan(updatedPlan);
    return updatedProfile;
  }

  return (
    <PortalShell title="Student Portal" allowedRoles={["student"]} simulated={false}>
      <StudentNav />

      {error && (
        <p role="alert" className="mb-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
          {error}
        </p>
      )}

      {loading || !profile || !plan ? (
        <p className="text-sm text-slate-600">Loading your study plan...</p>
      ) : (
        <div className="space-y-5">
          {plan.draft_content_banner && (
            <div
              role="status"
              data-testid="draft-content-banner"
              className="rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-xs text-amber-950"
            >
              <span className="mr-2 inline-block rounded bg-amber-200 px-2 py-0.5 font-bold uppercase tracking-wide text-amber-950">
                DRAFT CONTENT
              </span>
              This content is still being reviewed. Do not rely on it yet.
            </div>
          )}

          {/* Goal & Daily Budget Summary */}
          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-semibold text-slate-900">Career Track &amp; Daily Time Budget</h2>
                <p className="mt-1 text-xs text-slate-600">
                  Active track: <span className="font-semibold text-slate-900">Data Analyst</span> · Daily budget:{" "}
                  <span className="font-semibold text-slate-900">{profile.daily_minutes_budget} min/day</span>
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => setShowBudgetEditor((v) => !v)}
                  className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  {showBudgetEditor ? "Close budget editor" : "Edit budget"}
                </button>
                <Link
                  href="/student/goal"
                  className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
                >
                  Goal Setup Page
                </Link>
              </div>
            </div>

            {showBudgetEditor && (
              <div className="mt-4 border-t border-slate-100 pt-4">
                <GoalBudgetForm initialProfile={profile} onSave={handleSaveGoalBudget} />
              </div>
            )}
          </section>

          {/* Deterministic Today's Plan (Max 4 Items) */}
          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
              <div>
                <h2 className="text-base font-semibold text-slate-900">Today&apos;s Daily Plan</h2>
                <p className="mt-1 text-xs text-slate-600">
                  {plan.total_planned_mins} / {plan.budget_mins} min planned · {plan.items.length} of max 4 items ·{" "}
                  <span className="font-mono">{plan.plan_date}</span>
                </p>
                <p className="mt-1 text-xs text-slate-700">
                  Marking a plan item done does not change a skill&apos;s stage; only passing a check does.{" "}
                  <Link href="/student/roadmap" className="font-semibold text-blue-700 hover:underline">
                    Open Roadmap &amp; Checks →
                  </Link>
                </p>
              </div>
              <button
                type="button"
                disabled={recomputing}
                onClick={() => void handleRecompute()}
                className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
              >
                {recomputing ? "Recomputing..." : "Recompute plan"}
              </button>
            </div>

            {plan.items.length === 0 ? (
              <p className="mt-4 text-xs text-slate-600">
                No approved catalog items are available under the active content policy yet.
              </p>
            ) : (
              <ol className="mt-4 space-y-3" aria-label="Today's prioritized learning items">
                {plan.items.slice(0, 4).map((item) => {
                  const isDone = Boolean(item.completed_at);
                  return (
                    <li
                      key={item.item_id}
                      className="rounded-lg border border-slate-200 bg-slate-50/50 p-4"
                    >
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div className="space-y-1">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-blue-700 text-[11px] font-bold text-white">
                              {item.item_order}
                            </span>
                            <h3 className="text-sm font-semibold text-slate-900">{item.skill_name}</h3>
                            <span className="rounded bg-slate-200 px-2 py-0.5 text-[11px] font-medium text-slate-800">
                              {item.pillar}
                            </span>
                            <span className="rounded bg-blue-50 px-2 py-0.5 text-[11px] font-semibold text-blue-800">
                              {item.estimated_mins} min
                            </span>
                          </div>
                          <p className="text-xs text-slate-700">
                            <span className="font-semibold text-slate-900">Why prioritized:</span> {item.reason_text}
                          </p>
                          {item.resource_url && item.resource_title && (
                            <p className="text-xs">
                              Resource:{" "}
                              <a
                                href={item.resource_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="font-medium text-blue-700 hover:underline"
                              >
                                {item.resource_title} ↗
                              </a>
                            </p>
                          )}
                        </div>

                        <div className="flex flex-col items-end gap-1">
                          {isDone ? (
                            <>
                              <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-semibold text-emerald-800">
                                Done
                              </span>
                              <span className="max-w-xs text-right text-[11px] text-slate-600">
                                Checked off — passing the 2-item short check is still required for Stage 2.
                              </span>
                            </>
                          ) : (
                            <button
                              type="button"
                              disabled={markingItemId === item.item_id}
                              onClick={() => void handleMarkDone(item.item_id)}
                              className="rounded-lg bg-emerald-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-800 disabled:opacity-50"
                            >
                              {markingItemId === item.item_id ? "Saving..." : "Mark done"}
                            </button>
                          )}
                        </div>
                      </div>
                    </li>
                  );
                })}
              </ol>
            )}
          </section>

          {/* Dev-only SIMULATED AI Provider Status (never shown to students outside app_env=development) */}
          {showAiDebug && aiStatus && (
            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-semibold text-slate-900">AI Provider Status</h2>
                <span className="rounded bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-800">
                  {aiStatus.simulated ? "SIMULATED" : "ACTIVE"}
                </span>
              </div>
              <p className="mt-2 text-xs text-slate-600">
                Active provider: <span className="font-mono font-semibold">{aiStatus.provider}</span> · Ollama:{" "}
                <span className="font-mono">{String(aiStatus.ollama_enabled)}</span> · Hosted:{" "}
                <span className="font-mono">{String(aiStatus.hosted_enabled)}</span>
              </p>
            </section>
          )}
        </div>
      )}
    </PortalShell>
  );
}
