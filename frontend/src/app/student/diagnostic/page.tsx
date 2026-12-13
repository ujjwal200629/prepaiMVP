"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { DraftContentBanner } from "@/components/DraftContentBanner";
import { PortalShell } from "@/components/PortalShell";
import { QuestionReportBox } from "@/components/QuestionReportBox";
import { StudentNav } from "@/components/StudentNav";
import { useAuth } from "@/context/AuthContext";
import { ApiError } from "@/lib/auth-client";
import {
  checkStudentConsentGate,
  type DiagnosticHistoryEntry,
  type DiagnosticStartOrResumeResponse,
  fetchDiagnosticHistory,
  isConsentRequiredError,
  saveDiagnosticProgress,
  startOrResumeDiagnostic,
  submitDiagnosticAttempt,
} from "@/lib/learning-client";

const PILLAR_LABELS: Record<string, string> = {
  sql: "SQL",
  spreadsheets: "Spreadsheets",
  python_basics: "Python basics",
  python_pandas: "Python & pandas",
  bi_storytelling: "BI & Storytelling",
};

interface CooldownInfo {
  message: string;
  nextAllowedDate: string | null;
}

const SAVE_RETRY_BACKOFF_MS = [150, 400, 900] as const;
type SaveStatus = "idle" | "saving" | "saved" | "retrying" | "failed";

export default function StudentDiagnosticPage() {
  const { status } = useAuth();
  const router = useRouter();
  const routerRef = useRef(router);
  routerRef.current = router;

  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [saveStatus, setSaveStatus] = useState<SaveStatus>("idle");
  const [saveMessage, setSaveMessage] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const [history, setHistory] = useState<DiagnosticHistoryEntry[]>([]);
  const [attempt, setAttempt] = useState<DiagnosticStartOrResumeResponse | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [currentIdx, setCurrentIdx] = useState(0);
  const [cooldown, setCooldown] = useState<CooldownInfo | null>(null);

  const submitLockRef = useRef(false);
  const latestAnswersRef = useRef<Record<string, string>>({});
  const latestIdxRef = useRef<number>(0);
  const saveEpochRef = useRef<number>(0);
  const retryTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const inFlightSaveRef = useRef<Promise<void> | null>(null);

  function clearRetryTimer() {
    if (retryTimerRef.current !== null) {
      clearTimeout(retryTimerRef.current);
      retryTimerRef.current = null;
    }
  }

  useEffect(() => {
    return () => {
      if (retryTimerRef.current !== null) {
        clearTimeout(retryTimerRef.current);
        retryTimerRef.current = null;
      }
    };
  }, []);

  const loadInitialState = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      await checkStudentConsentGate();
      const loadedHistory = await fetchDiagnosticHistory();
      setHistory(loadedHistory);

      const hasInProgress = loadedHistory.some((h) => h.status === "in_progress");
      if (hasInProgress) {
        const resumed = await startOrResumeDiagnostic();
        const maxIdx = Math.max(0, resumed.questions.length - 1);
        const clampedIdx = Math.min(Math.max(0, resumed.current_question_index ?? 0), maxIdx);
        const initialAnswers = { ...(resumed.draft_answers || {}) };
        latestAnswersRef.current = initialAnswers;
        latestIdxRef.current = clampedIdx;
        setAttempt(resumed);
        setAnswers(initialAnswers);
        setCurrentIdx(clampedIdx);
        setSaveStatus("saved");
        setSaveMessage("Resumed saved progress from server.");
      }
    } catch (err) {
      if (isConsentRequiredError(err)) {
        routerRef.current.replace("/student/consent");
        return;
      }
      setError(err instanceof ApiError ? err.message : "Could not load diagnostic session.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (status === "authenticated") {
      void loadInitialState();
    }
  }, [status, loadInitialState]);

  async function handleStartDiagnostic() {
    if (starting) return;
    setStarting(true);
    setError("");
    setCooldown(null);
    try {
      const started = await startOrResumeDiagnostic();
      const maxIdx = Math.max(0, started.questions.length - 1);
      const clampedIdx = Math.min(Math.max(0, started.current_question_index ?? 0), maxIdx);
      const initialAnswers = { ...(started.draft_answers || {}) };
      latestAnswersRef.current = initialAnswers;
      latestIdxRef.current = clampedIdx;
      setAttempt(started);
      setAnswers(initialAnswers);
      setCurrentIdx(clampedIdx);
      setSaveStatus("saved");
      setSaveMessage(started.resumed ? "Resumed saved progress from server." : "Attempt started and saved.");
    } catch (err) {
      if (isConsentRequiredError(err)) {
        router.replace("/student/consent");
        return;
      }
      if (err instanceof ApiError && err.status === 409 && err.code === "RETAKE_COOLDOWN_ACTIVE") {
        const nextDateRaw = err.details?.next_allowed_date ?? err.details?.next_allowed_at ?? null;
        setCooldown({
          message: err.message,
          nextAllowedDate: typeof nextDateRaw === "string" ? nextDateRaw.slice(0, 10) : null,
        });
        return;
      }
      setError(err instanceof ApiError ? err.message : "Could not start baseline diagnostic.");
    } finally {
      setStarting(false);
    }
  }

  function persistProgress(attemptId: string, retryCount = 0, expectedEpoch?: number) {
    if (submitLockRef.current) return;
    clearRetryTimer();
    const epoch = expectedEpoch ?? ++saveEpochRef.current;
    setSaveStatus(retryCount > 0 ? "retrying" : "saving");
    if (retryCount === 0) {
      setError("");
    }

    let requestPromise!: Promise<void>;
    requestPromise = (async () => {
      try {
        await saveDiagnosticProgress(attemptId, {
          answers: { ...latestAnswersRef.current },
          current_question_index: latestIdxRef.current,
        });
        if (submitLockRef.current || epoch !== saveEpochRef.current) return;
        setSaveStatus("saved");
        setSaveMessage("Saved to server.");
      } catch (err) {
        if (isConsentRequiredError(err)) {
          routerRef.current.replace("/student/consent");
          return;
        }
        if (submitLockRef.current || epoch !== saveEpochRef.current) return;
        if (retryCount < SAVE_RETRY_BACKOFF_MS.length) {
          const delayMs = SAVE_RETRY_BACKOFF_MS[retryCount];
          setSaveStatus("retrying");
          setSaveMessage("Not saved, retrying automatically...");
          retryTimerRef.current = setTimeout(() => {
            retryTimerRef.current = null;
            if (!submitLockRef.current && epoch === saveEpochRef.current) {
              persistProgress(attemptId, retryCount + 1, epoch);
            }
          }, delayMs);
          return;
        }
        setSaveStatus("failed");
        setSaveMessage("Not saved — click Retry save (answers will still be sent on submit).");
      } finally {
        if (inFlightSaveRef.current === requestPromise) {
          inFlightSaveRef.current = null;
        }
      }
    })();

    inFlightSaveRef.current = requestPromise;
  }

  function handleSelectOption(questionId: string, optionKey: string) {
    if (!attempt) return;
    const updated = { ...latestAnswersRef.current, [questionId]: optionKey };
    latestAnswersRef.current = updated;
    setAnswers(updated);
    persistProgress(attempt.attempt_id, 0);
  }

  function handleNavigateQuestion(nextIdx: number) {
    if (!attempt) return;
    const maxIdx = Math.max(0, attempt.questions.length - 1);
    const bounded = Math.min(Math.max(0, nextIdx), maxIdx);
    latestIdxRef.current = bounded;
    setCurrentIdx(bounded);
    persistProgress(attempt.attempt_id, 0);
  }

  async function handleSubmitDiagnostic() {
    if (!attempt || submitLockRef.current) return;
    submitLockRef.current = true;
    setSubmitting(true);
    setError("");
    clearRetryTimer();
    saveEpochRef.current += 1;

    try {
      // Wait for any active PATCH /save to settle before posting final submit,
      // and send the full latestAnswersRef map so no answer is lost even if a prior save failed.
      if (inFlightSaveRef.current) {
        try {
          await inFlightSaveRef.current;
        } catch {
          // Proceed with complete local answers snapshot even if prior PATCH failed
        }
      }
      const result = await submitDiagnosticAttempt(attempt.attempt_id, { ...latestAnswersRef.current });
      routerRef.current.push(`/student/diagnostic/results/${encodeURIComponent(result.attempt_id)}`);
    } catch (err) {
      if (isConsentRequiredError(err)) {
        routerRef.current.replace("/student/consent");
        return;
      }
      setError(err instanceof ApiError ? err.message : "Could not submit diagnostic.");
      submitLockRef.current = false;
      setSubmitting(false);
    }
  }

  const activeQuestion = attempt?.questions[currentIdx] ?? null;
  const totalQuestions = attempt?.questions.length ?? 0;
  const answeredCount = attempt
    ? attempt.questions.filter((q) => Boolean(answers[q.question_id])).length
    : 0;
  const showDraftBanner = attempt ? attempt.draft_content_banner : true;

  return (
    <PortalShell title="Student Portal" allowedRoles={["student"]} simulated={false}>
      <StudentNav />

      {error && (
        <p role="alert" className="mb-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
          {error}
        </p>
      )}

      {loading ? (
        <p className="text-sm text-slate-600">Loading baseline diagnostic...</p>
      ) : (
        <div className="space-y-5">
          <DraftContentBanner visible={showDraftBanner} />

          {cooldown && (
            <section className="rounded-xl border border-amber-300 bg-amber-50 p-5 shadow-xs">
              <h2 className="text-base font-semibold text-amber-950">Retake Cooldown Active</h2>
              <p className="mt-1 text-xs text-amber-900">{cooldown.message}</p>
              {cooldown.nextAllowedDate && (
                <p className="mt-2 text-xs font-semibold text-amber-950">
                  Next allowed date: <span className="font-mono">{cooldown.nextAllowedDate}</span>
                </p>
              )}
              <div className="mt-4 flex flex-wrap gap-3">
                <Link
                  href="/student/dashboard"
                  className="inline-flex rounded-lg bg-blue-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-800"
                >
                  Back to Today&apos;s Plan
                </Link>
              </div>
            </section>
          )}

          {!attempt && (
            <section className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
              <div>
                <h2 className="text-lg font-semibold text-slate-900">Data Analyst Baseline Diagnostic</h2>
                <p className="mt-1 text-xs text-slate-600">
                  This unproctored baseline gives a provisional starting estimate across core Data Analyst pillars so
                  PrepAI can prioritize your daily study plan.
                </p>
              </div>

              <div className="rounded-lg border border-blue-200 bg-blue-50 p-3.5 text-xs text-blue-950">
                <p className="font-semibold">Privacy &amp; what your university sees</p>
                <p className="mt-1">
                  Your university sees only group summaries (groups with fewer than 5 students are hidden to protect
                  privacy) and never individual answers or item-by-item diagnostic scores.
                </p>
              </div>

              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-xs text-slate-700">
                <p>
                  This baseline diagnostic has no countdown timer. Your answers and active question position save
                  automatically to our server so you can refresh or resume anytime.
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-3">
                <button
                  type="button"
                  disabled={starting}
                  onClick={() => void handleStartDiagnostic()}
                  className="w-full rounded-lg bg-blue-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-800 disabled:opacity-50 sm:w-auto"
                >
                  {starting ? "Starting..." : "Start baseline diagnostic"}
                </button>
                <Link href="/student/dashboard" className="text-xs font-medium text-blue-700 hover:underline">
                  Back to Today&apos;s Plan
                </Link>
              </div>

              {history.some((h) => h.status === "submitted") && (
                <div className="border-t border-slate-200 pt-4">
                  <h3 className="text-sm font-semibold text-slate-900">Previous Submitted Baselines</h3>
                  <ul className="mt-2 space-y-2">
                    {history
                      .filter((h) => h.status === "submitted")
                      .map((entry) => (
                        <li
                          key={entry.attempt_id}
                          className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs"
                        >
                          <span className="text-slate-700">
                            Submitted {entry.submitted_at ? entry.submitted_at.slice(0, 10) : "recently"} ·{" "}
                            <span className="font-semibold uppercase text-amber-800">PROVISIONAL</span>
                          </span>
                          <Link
                            href={`/student/diagnostic/results/${encodeURIComponent(entry.attempt_id)}`}
                            className="font-semibold text-blue-700 hover:underline"
                          >
                            View provisional results
                          </Link>
                        </li>
                      ))}
                  </ul>
                </div>
              )}
            </section>
          )}

          {attempt && activeQuestion && (
            <section className="space-y-4 rounded-xl border border-slate-200 bg-white p-4 shadow-xs sm:p-5">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-3">
                <div>
                  <p className="text-xs font-semibold text-slate-900">
                    Question {currentIdx + 1} of {totalQuestions}
                  </p>
                  <p className="text-[11px] text-slate-600">
                    {answeredCount} of {totalQuestions} answered · Untimed ·{" "}
                    <span
                      role={saveStatus === "retrying" || saveStatus === "failed" ? "status" : undefined}
                      className={
                        saveStatus === "retrying"
                          ? "font-semibold text-amber-800"
                          : saveStatus === "failed"
                            ? "font-semibold text-red-700"
                            : undefined
                      }
                    >
                      {saveStatus === "saving"
                        ? "Saving..."
                        : saveStatus === "retrying"
                          ? "Not saved, retrying automatically..."
                          : saveStatus === "failed"
                            ? saveMessage
                            : saveMessage || "Saved to server."}
                    </span>
                    {saveStatus === "failed" && attempt && (
                      <button
                        type="button"
                        onClick={() => persistProgress(attempt.attempt_id, 0)}
                        className="ml-2 font-semibold text-blue-700 underline hover:text-blue-800"
                      >
                        Retry save
                      </button>
                    )}
                  </p>
                </div>
                <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-800">
                  {PILLAR_LABELS[activeQuestion.pillar] ?? activeQuestion.pillar}
                </span>
              </div>

              <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200" aria-hidden="true">
                <div
                  className="h-full bg-blue-700 transition-all"
                  style={{ width: `${totalQuestions > 0 ? Math.round(((currentIdx + 1) * 100) / totalQuestions) : 0}%` }}
                />
              </div>

              <fieldset className="space-y-3">
                <legend className="text-sm font-semibold leading-relaxed text-slate-900 sm:text-base">
                  {activeQuestion.prompt}
                </legend>
                <div className="space-y-2 pt-1">
                  {activeQuestion.options.map((opt) => {
                    const inputId = `q-${activeQuestion.question_id}-opt-${opt.key}`;
                    const checked = answers[activeQuestion.question_id] === opt.key;
                    return (
                      <label
                        key={opt.key}
                        htmlFor={inputId}
                        className={`flex w-full cursor-pointer items-start gap-3 rounded-lg border p-3 text-sm transition-colors ${
                          checked
                            ? "border-blue-600 bg-blue-50 text-slate-950"
                            : "border-slate-300 bg-white text-slate-800 hover:bg-slate-50"
                        }`}
                      >
                        <input
                          id={inputId}
                          type="radio"
                          name={`question-${activeQuestion.question_id}`}
                          value={opt.key}
                          checked={checked}
                          onChange={() => handleSelectOption(activeQuestion.question_id, opt.key)}
                          className="mt-0.5 h-4 w-4 shrink-0 text-blue-700 focus:ring-blue-600"
                        />
                        <span className="min-w-0 break-words leading-snug">{opt.text}</span>
                      </label>
                    );
                  })}
                </div>
              </fieldset>

              <div className="flex flex-col gap-2 border-t border-slate-200 pt-4 sm:flex-row sm:items-center sm:justify-between">
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    disabled={currentIdx === 0}
                    onClick={() => handleNavigateQuestion(currentIdx - 1)}
                    className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-800 hover:bg-slate-50 disabled:opacity-40"
                  >
                    Previous question
                  </button>
                  {currentIdx < totalQuestions - 1 && (
                    <button
                      type="button"
                      onClick={() => handleNavigateQuestion(currentIdx + 1)}
                      className="rounded-lg bg-slate-800 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-900"
                    >
                      Next question
                    </button>
                  )}
                </div>

                <button
                  type="button"
                  disabled={submitting}
                  onClick={() => void handleSubmitDiagnostic()}
                  className="w-full rounded-lg bg-emerald-700 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-800 disabled:opacity-50 sm:w-auto"
                >
                  {submitting ? "Submitting..." : "Submit baseline diagnostic"}
                </button>
              </div>

              <div className="flex flex-wrap gap-1.5 pt-2" aria-label="Question navigator">
                {attempt.questions.map((q, idx) => {
                  const isCurrent = idx === currentIdx;
                  const isAnswered = Boolean(answers[q.question_id]);
                  return (
                    <button
                      key={q.question_id}
                      type="button"
                      aria-current={isCurrent ? "step" : undefined}
                      onClick={() => handleNavigateQuestion(idx)}
                      className={`h-7 min-w-7 rounded px-2 text-xs font-semibold ${
                        isCurrent
                          ? "bg-blue-700 text-white"
                          : isAnswered
                            ? "border border-emerald-300 bg-emerald-50 text-emerald-900"
                            : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
                      }`}
                    >
                      {idx + 1}
                    </button>
                  );
                })}
              </div>

              <QuestionReportBox
                key={activeQuestion.question_id}
                questionId={activeQuestion.question_id}
                attemptId={attempt.attempt_id}
              />
            </section>
          )}
        </div>
      )}
    </PortalShell>
  );
}
