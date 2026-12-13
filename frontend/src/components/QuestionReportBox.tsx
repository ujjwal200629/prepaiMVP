"use client";

import { FormEvent, useRef, useState } from "react";
import { ApiError } from "@/lib/auth-client";
import {
  type QuestionReportReason,
  reportCheckItemProblem,
  reportQuestionProblem,
} from "@/lib/learning-client";

const REASON_OPTIONS: ReadonlyArray<{ value: QuestionReportReason; label: string }> = [
  { value: "unclear_prompt", label: "Prompt or wording is unclear" },
  { value: "wrong_answer_key", label: "Marked answer seems incorrect" },
  { value: "typo_or_formatting", label: "Typo or formatting problem" },
  { value: "broken_example", label: "SQL or dataset example looks broken" },
  { value: "other", label: "Other issue" },
];

export function QuestionReportBox({
  questionId,
  attemptId,
  targetType = "question",
}: {
  questionId: string;
  attemptId?: string | null;
  targetType?: "question" | "check_item";
}) {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState<QuestionReportReason>("unclear_prompt");
  const [shortNote, setShortNote] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState("");
  const submitLockRef = useRef(false);

  const selectId = `report-reason-${targetType}-${questionId}`;
  const noteId = `report-note-${targetType}-${questionId}`;

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (submitLockRef.current) return;
    if (shortNote.trim().length > 280) {
      setError("Short note must be 280 characters or fewer.");
      return;
    }

    submitLockRef.current = true;
    setSubmitting(true);
    setError("");
    try {
      if (targetType === "check_item") {
        await reportCheckItemProblem(questionId, {
          reason_code: reason,
          short_note: shortNote.trim(),
        });
      } else {
        await reportQuestionProblem(questionId, {
          attempt_id: attemptId ?? null,
          reason_code: reason,
          short_note: shortNote.trim(),
        });
      }
      setSubmitted(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not submit problem report.");
    } finally {
      setSubmitting(false);
      submitLockRef.current = false;
    }
  }

  return (
    <div className="mt-4 border-t border-slate-200 pt-3">
      <button
        type="button"
        aria-expanded={open}
        onClick={() => {
          setOpen((prev) => !prev);
          setError("");
        }}
        className="text-xs font-medium text-slate-700 underline underline-offset-2 hover:text-blue-700"
      >
        Report a problem with this question
      </button>

      {open && (
        <form onSubmit={(e) => void handleSubmit(e)} className="mt-3 space-y-3 rounded-lg border border-slate-200 bg-slate-50 p-3">
          {submitted ? (
            <p role="status" className="text-xs font-medium text-emerald-800">
              Thanks — problem report logged for reviewer check.
            </p>
          ) : (
            <>
              <div>
                <label htmlFor={selectId} className="block text-xs font-medium text-slate-800">
                  Issue type
                </label>
                <select
                  id={selectId}
                  value={reason}
                  onChange={(e) => setReason(e.target.value as QuestionReportReason)}
                  className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                >
                  {REASON_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label htmlFor={noteId} className="block text-xs font-medium text-slate-800">
                  Short note (optional, max 280 chars)
                </label>
                <textarea
                  id={noteId}
                  rows={2}
                  maxLength={280}
                  value={shortNote}
                  onChange={(e) => setShortNote(e.target.value.slice(0, 280))}
                  placeholder="Describe the typo, unclear wording, or answer discrepancy briefly."
                  className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                />
                <p className="mt-0.5 text-right text-[11px] text-slate-500">{shortNote.length}/280</p>
              </div>

              {error && (
                <p role="alert" className="rounded border border-red-200 bg-red-50 px-2.5 py-1.5 text-xs text-red-700">
                  {error}
                </p>
              )}

              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="submit"
                  disabled={submitting}
                  className="rounded-md bg-slate-800 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-900 disabled:opacity-50"
                >
                  {submitting ? "Sending..." : "Submit problem report"}
                </button>
                <button
                  type="button"
                  onClick={() => setOpen(false)}
                  className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-700 hover:bg-slate-100"
                >
                  Cancel
                </button>
              </div>
            </>
          )}
        </form>
      )}
    </div>
  );
}
