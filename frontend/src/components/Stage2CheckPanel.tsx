"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { DraftContentBanner } from "@/components/DraftContentBanner";
import { QuestionReportBox } from "@/components/QuestionReportBox";
import { ApiError } from "@/lib/auth-client";
import {
  type CompleteCheckResponse,
  type FetchCheckItemResponse,
  type RoadmapSkill,
  completeSkillCheck,
  fetchSkillCheckItem,
  isConsentRequiredError,
} from "@/lib/learning-client";

interface Stage2CheckPanelProps {
  skill: RoadmapSkill;
  onConsentRequired: () => void;
  onSkillPromoted: () => Promise<void>;
  onClose: () => void;
}

function formatCooldownWait(totalSecs: number): string {
  const bounded = Math.max(0, Math.floor(totalSecs));
  const hrs = Math.floor(bounded / 3600);
  const mins = Math.floor((bounded % 3600) / 60);
  const secs = bounded % 60;
  if (hrs > 0) {
    return `${String(hrs).padStart(2, "0")}:${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
  }
  return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
}

export function Stage2CheckPanel({
  skill,
  onConsentRequired,
  onSkillPromoted,
  onClose,
}: Stage2CheckPanelProps) {
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [checkData, setCheckData] = useState<FetchCheckItemResponse | null>(null);
  const [selectedKey, setSelectedKey] = useState<string>("");
  const [submitResult, setSubmitResult] = useState<CompleteCheckResponse | null>(null);
  const [cooldownSecs, setCooldownSecs] = useState<number>(0);
  const [nextAllowedAt, setNextAllowedAt] = useState<string | null>(null);
  const [cooldownAlert, setCooldownAlert] = useState<string>("");
  const [error, setError] = useState<string>("");
  const submitLockRef = useRef(false);
  const onConsentRequiredRef = useRef(onConsentRequired);
  onConsentRequiredRef.current = onConsentRequired;
  const onSkillPromotedRef = useRef(onSkillPromoted);
  onSkillPromotedRef.current = onSkillPromoted;

  const loadItem = useCallback(async () => {
    setLoading(true);
    setError("");
    setCooldownAlert("");
    setSubmitResult(null);
    setSelectedKey("");
    try {
      const data = await fetchSkillCheckItem(skill.skill_id);
      setCheckData(data);
      setCooldownSecs(0);
      setNextAllowedAt(null);
    } catch (err) {
      if (isConsentRequiredError(err)) {
        onConsentRequiredRef.current();
        return;
      }
      if (err instanceof ApiError && err.status === 409 && err.code === "LEARNING_CHECK_COOLDOWN_ACTIVE") {
        const secs = Number(err.details?.retry_after_seconds ?? 86400);
        const nxt = typeof err.details?.next_allowed_at === "string" ? err.details.next_allowed_at : null;
        setCooldownSecs(Number.isFinite(secs) && secs > 0 ? secs : 86400);
        setNextAllowedAt(nxt);
        setCooldownAlert(err.message);
        setCheckData(null);
      } else {
        setError(err instanceof ApiError ? err.message : "Could not load Stage 2 short check question.");
      }
    } finally {
      setLoading(false);
    }
  }, [skill.skill_id]);

  useEffect(() => {
    void loadItem();
  }, [loadItem]);

  useEffect(() => {
    if (cooldownSecs <= 0) return;
    const timer = setInterval(() => {
      setCooldownSecs((prev) => (prev > 1 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(timer);
  }, [cooldownSecs]);

  async function handleSubmit() {
    if (!checkData || !selectedKey || submitLockRef.current) return;
    submitLockRef.current = true;
    setSubmitting(true);
    setError("");
    try {
      const res = await completeSkillCheck(skill.skill_id, {
        check_item_id: checkData.check_item.check_item_id,
        selected_option_key: selectedKey,
      });
      setSubmitResult(res);
      if (res.passed && res.skill_promoted) {
        await onSkillPromotedRef.current();
      } else if (!res.passed && res.attempts_exhausted && res.retry_cooldown_seconds) {
        setCooldownSecs(res.retry_cooldown_seconds);
        setNextAllowedAt(res.next_allowed_at ?? null);
      }
    } catch (err) {
      if (isConsentRequiredError(err)) {
        onConsentRequiredRef.current();
        return;
      }
      if (err instanceof ApiError && err.status === 409 && err.code === "LEARNING_CHECK_COOLDOWN_ACTIVE") {
        const secs = Number(err.details?.retry_after_seconds ?? 86400);
        const nxt = typeof err.details?.next_allowed_at === "string" ? err.details.next_allowed_at : null;
        setCooldownSecs(Number.isFinite(secs) && secs > 0 ? secs : 86400);
        setNextAllowedAt(nxt);
        setCooldownAlert(err.message);
      } else {
        setError(err instanceof ApiError ? err.message : "Could not submit short check answer.");
      }
    } finally {
      setSubmitting(false);
      submitLockRef.current = false;
    }
  }

  const remainingAttempts =
    submitResult && typeof submitResult.attempts_remaining === "number"
      ? submitResult.attempts_remaining
      : checkData?.attempts_remaining ?? skill.check_status.attempts_remaining;
  const maxAttempts = checkData?.max_attempts ?? skill.check_status.max_attempts;
  const itemsPassedInRound =
    submitResult && typeof submitResult.items_passed_in_round === "number"
      ? submitResult.items_passed_in_round
      : checkData?.items_passed_in_round ?? skill.check_status.items_passed_in_round ?? 0;
  const itemsRequired =
    submitResult?.items_required ?? checkData?.items_required ?? skill.check_status.items_required ?? 2;

  // Combine direct + API-supplied curated resources cleanly without duplicates
  const resourceMap = new Map<string, { url: string; title: string; duration_mins: number }>();
  for (const r of skill.resources) {
    resourceMap.set(r.url, { url: r.url, title: r.title, duration_mins: r.duration_mins });
  }
  for (const r of checkData?.resources ?? []) {
    if (!resourceMap.has(r.url)) {
      resourceMap.set(r.url, { url: r.url, title: r.title, duration_mins: r.duration_mins });
    }
  }
  const skillResources = Array.from(resourceMap.values());

  return (
    <section
      aria-label={`Stage 2 Short Check — ${skill.name}`}
      className="space-y-4 rounded-xl border-2 border-blue-200 bg-white p-4 shadow-sm sm:p-5"
    >
      <div className="flex flex-wrap items-start justify-between gap-2 border-b border-slate-200 pb-3">
        <div className="min-w-0">
          <h3 className="text-base font-bold text-slate-900">Stage 2 Short Check: {skill.name}</h3>
          <p className="mt-1 text-xs text-slate-600">
            Requires answering both check items (2 of 2) correctly. Marking a plan item done does not change a
            skill&apos;s stage; only passing this short check does.
          </p>
        </div>
        <button
          type="button"
          onClick={onClose}
          className="rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
        >
          Close check
        </button>
      </div>

      <DraftContentBanner visible={Boolean(checkData?.draft_content_banner)} />

      {error && (
        <p role="alert" className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
          {error}
        </p>
      )}

      {cooldownAlert && (
        <div role="alert" className="space-y-2 rounded-lg border border-amber-300 bg-amber-50 p-3.5 text-xs text-amber-950">
          <p className="font-semibold">24-hour cooldown active — {cooldownAlert}</p>
          <p>
            Review this skill&apos;s curated resources first before your next attempt. Time remaining:{" "}
            <span className="font-mono font-bold">{formatCooldownWait(cooldownSecs)}</span>
            {nextAllowedAt && (
              <>
                {" "}
                · Next allowed time: <span className="font-mono">{nextAllowedAt}</span>
              </>
            )}
          </p>
          {skillResources.length > 0 && (
            <ul className="space-y-1 pt-1">
              {skillResources.map((r) => (
                <li key={r.url}>
                  <a
                    href={r.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="font-semibold text-blue-700 hover:underline"
                  >
                    {r.title} ↗
                  </a>{" "}
                  <span className="text-[11px] text-slate-600">({r.duration_mins} min)</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      {loading ? (
        <p className="text-xs text-slate-600">Loading Stage 2 short check question...</p>
      ) : checkData ? (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-700">
            <span className="font-semibold">
              {itemsPassedInRound} of {itemsRequired} items passed · {remainingAttempts} of {maxAttempts} attempts
              remaining
            </span>
            <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700">
              Difficulty L{checkData.check_item.difficulty}
            </span>
          </div>

          <fieldset className="space-y-3" disabled={Boolean(submitResult)}>
            <legend className="text-sm font-semibold leading-relaxed text-slate-900">
              {checkData.check_item.prompt}
            </legend>
            <div className="space-y-2">
              {checkData.check_item.options.map((opt) => {
                const inputId = `chk-${checkData.check_item.check_item_id}-${opt.key}`;
                const checked = selectedKey === opt.key;
                return (
                  <label
                    key={opt.key}
                    htmlFor={inputId}
                    className={`flex w-full cursor-pointer items-start gap-3 rounded-lg border p-3 text-xs sm:text-sm ${
                      checked
                        ? "border-blue-600 bg-blue-50 text-slate-950"
                        : "border-slate-300 bg-white text-slate-800 hover:bg-slate-50"
                    }`}
                  >
                    <input
                      id={inputId}
                      type="radio"
                      name={`chk-opt-${checkData.check_item.check_item_id}`}
                      value={opt.key}
                      checked={checked}
                      onChange={() => setSelectedKey(opt.key)}
                      className="mt-0.5 h-4 w-4 shrink-0 text-blue-700 focus:ring-blue-600"
                    />
                    <span className="min-w-0 break-words leading-snug">{opt.text}</span>
                  </label>
                );
              })}
            </div>
          </fieldset>

          {!submitResult && (
            <button
              type="button"
              disabled={!selectedKey || submitting}
              onClick={() => void handleSubmit()}
              className="w-full rounded-lg bg-blue-700 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-800 disabled:opacity-50 sm:w-auto"
            >
              {submitting ? "Checking answer..." : "Submit check answer"}
            </button>
          )}

          {submitResult && submitResult.passed && !submitResult.skill_promoted && (
            <div role="status" className="space-y-2 rounded-lg border border-blue-200 bg-blue-50 p-3.5 text-xs text-blue-950">
              <p className="font-bold">
                {itemsPassedInRound} of {itemsRequired} items passed — answer the second check item to complete Stage 2.
              </p>
              {submitResult.explanation && (
                <p>
                  <span className="font-semibold">Explanation:</span> {submitResult.explanation}
                </p>
              )}
              <button
                type="button"
                onClick={() => void loadItem()}
                className="rounded-lg bg-blue-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-800"
              >
                Continue to check item 2 of 2
              </button>
            </div>
          )}

          {submitResult && submitResult.passed && submitResult.skill_promoted && (
            <div role="status" className="space-y-2 rounded-lg border border-emerald-300 bg-emerald-50 p-3.5 text-xs text-emerald-950">
              <p className="font-bold">
                Learning completed — passed a short check ({itemsPassedInRound} of {itemsRequired} items, low confidence
                0.35 — preliminary check only)
              </p>
              {submitResult.explanation && (
                <p>
                  <span className="font-semibold">Explanation:</span> {submitResult.explanation}
                </p>
              )}
            </div>
          )}

          {submitResult && !submitResult.passed && !submitResult.attempts_exhausted && (
            <div role="status" className="space-y-3 rounded-lg border border-amber-300 bg-amber-50 p-3.5 text-xs text-amber-950">
              <p className="font-semibold">
                Not quite right yet — review the skill resources and try another check question.{" "}
                <span>{submitResult.attempts_remaining} of {maxAttempts} attempts remaining.</span>
              </p>
              <button
                type="button"
                onClick={() => void loadItem()}
                className="rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800"
              >
                Try next check question
              </button>
            </div>
          )}

          {submitResult && !submitResult.passed && submitResult.attempts_exhausted && (
            <div role="alert" className="space-y-2 rounded-lg border border-red-200 bg-red-50 p-3.5 text-xs text-red-950">
              <p className="font-bold">
                24-hour cooldown active — 0 of {maxAttempts} attempts remaining.
              </p>
              <p>
                Review this skill&apos;s curated resources first before trying again. Retry available in{" "}
                <span className="font-mono font-bold">{formatCooldownWait(cooldownSecs)}</span>
                {nextAllowedAt && (
                  <>
                    {" "}
                    (next allowed time: <span className="font-mono">{nextAllowedAt}</span>)
                  </>
                )}
              </p>
              {skillResources.length > 0 && (
                <ul className="space-y-1 pt-1">
                  {skillResources.map((r) => (
                    <li key={r.url}>
                      <a
                        href={r.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="font-semibold text-blue-700 hover:underline"
                      >
                        {r.title} ↗
                      </a>{" "}
                      <span className="text-[11px] text-slate-600">({r.duration_mins} min)</span>
                    </li>
                  ))}
                </ul>
              )}
              {submitResult.explanation && (
                <p className="mt-2 rounded border border-red-200 bg-white p-2.5 text-slate-900">
                  <span className="font-semibold">Explanation:</span> {submitResult.explanation}
                </p>
              )}
            </div>
          )}

          <QuestionReportBox
            key={checkData.check_item.check_item_id}
            questionId={checkData.check_item.check_item_id}
            targetType="check_item"
          />
        </div>
      ) : null}
    </section>
  );
}
