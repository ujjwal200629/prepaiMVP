"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { DraftContentBanner } from "@/components/DraftContentBanner";
import { PortalShell } from "@/components/PortalShell";
import { QuestionReportBox } from "@/components/QuestionReportBox";
import { StudentNav } from "@/components/StudentNav";
import { useAuth } from "@/context/AuthContext";
import { ApiError } from "@/lib/auth-client";
import {
  checkStudentConsentGate,
  type DiagnosticSubmittedResponse,
  fetchDiagnosticAttempt,
  isConsentRequiredError,
} from "@/lib/learning-client";

const PILLAR_LABELS: Record<string, string> = {
  sql: "SQL",
  spreadsheets: "Spreadsheets",
  python_basics: "Python basics",
  python_pandas: "Python & pandas",
  bi_storytelling: "BI & Storytelling",
};

export default function DiagnosticResultsPage() {
  const { status } = useAuth();
  const router = useRouter();
  const routerRef = useRef(router);
  routerRef.current = router;
  const params = useParams<{ attempt_id: string }>();
  const attemptId = typeof params?.attempt_id === "string" ? params.attempt_id : "";

  const [loading, setLoading] = useState(true);
  const [inProgressNotice, setInProgressNotice] = useState(false);
  const [result, setResult] = useState<DiagnosticSubmittedResponse | null>(null);
  const [error, setError] = useState("");

  const loadResults = useCallback(async () => {
    if (!attemptId) return;
    setLoading(true);
    setError("");
    try {
      await checkStudentConsentGate();
      const data = await fetchDiagnosticAttempt(attemptId);
      if (data.status === "in_progress") {
        setInProgressNotice(true);
        setResult(null);
      } else {
        setInProgressNotice(false);
        setResult(data);
      }
    } catch (err) {
      if (isConsentRequiredError(err)) {
        routerRef.current.replace("/student/consent");
        return;
      }
      setError(err instanceof ApiError ? err.message : "Could not load diagnostic results.");
    } finally {
      setLoading(false);
    }
  }, [attemptId]);

  useEffect(() => {
    if (status === "authenticated" && attemptId) {
      void loadResults();
    }
  }, [status, attemptId, loadResults]);

  return (
    <PortalShell title="Student Portal" allowedRoles={["student"]} simulated={false}>
      <StudentNav />

      {error && (
        <p role="alert" className="mb-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
          {error}
        </p>
      )}

      {loading ? (
        <p className="text-sm text-slate-600">Loading diagnostic breakdown...</p>
      ) : inProgressNotice ? (
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <h2 className="text-base font-semibold text-slate-900">Baseline Not Submitted Yet</h2>
          <p className="mt-1 text-xs text-slate-600">
            This diagnostic attempt is still in progress. Explanations and provisional pillar results appear after you
            submit.
          </p>
          <Link
            href="/student/diagnostic"
            className="mt-3 inline-flex rounded-lg bg-blue-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-800"
          >
            Resume in-progress diagnostic
          </Link>
        </section>
      ) : result ? (
        <div className="space-y-5">
          <DraftContentBanner visible={result.draft_content_banner} />

          <section className="rounded-xl border border-blue-200 bg-blue-50 p-5 shadow-xs">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-full bg-amber-200 px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wide text-amber-950">
                PROVISIONAL
              </span>
              <h2 className="text-base font-semibold text-slate-900">Baseline Diagnostic Summary</h2>
            </div>
            <p className="mt-2 text-xs leading-relaxed text-slate-800">
              These results are <span className="font-semibold">a starting estimate, not a verified skill</span>.
              Unproctored baseline questions help PrepAI sequence your study plan; later Stage 2 checks and verified
              assessments build formal evidence.
            </p>
            <div className="mt-3">
              <Link href="/student/dashboard" className="text-xs font-semibold text-blue-700 hover:underline">
                Back to Today&apos;s Plan →
              </Link>
            </div>
          </section>

          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
            <h3 className="text-base font-semibold text-slate-900">Pillar Estimates</h3>
            <p className="mt-1 text-xs text-slate-600">
              Pillars with fewer than 3 tested items show an explicit notice rather than an overconfident estimate.
            </p>

            <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
              {result.pillar_results.map((pillar) => {
                const tooFew =
                  Boolean(pillar.insufficient_items) ||
                  pillar.provisional_band === "insufficient_items" ||
                  pillar.items_tested < 3;
                return (
                  <div
                    key={pillar.pillar}
                    className="rounded-lg border border-slate-200 bg-slate-50 p-4"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h4 className="text-sm font-semibold text-slate-900">
                        {PILLAR_LABELS[pillar.pillar] ?? pillar.pillar}
                      </h4>
                      <span className="rounded bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-900">
                        PROVISIONAL
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-slate-600">{pillar.items_tested} items tested</p>
                    {tooFew ? (
                      <p className="mt-2 text-xs font-medium text-slate-800">
                        not enough questions to estimate
                      </p>
                    ) : (
                      <div className="mt-2 space-y-0.5">
                        <p className="text-sm font-semibold text-slate-900">{pillar.provisional_band}</p>
                        <p className="text-xs text-slate-700">
                          {pillar.items_correct} of {pillar.items_tested} correct ({Math.round(pillar.score_pct)}%)
                        </p>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </section>

          <section className="space-y-3 rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
            <div>
              <h3 className="text-base font-semibold text-slate-900">Itemised Explanations</h3>
              <p className="mt-1 text-xs text-slate-600">
                Review each answer key and explanation, or report any unclear question or answer discrepancy below.
              </p>
            </div>

            <ol className="space-y-4">
              {result.item_feedback.map((item, idx) => {
                const selectedOpt = item.options.find((o) => o.key === item.selected_option_key);
                const correctOpt = item.options.find((o) => o.key === item.correct_option_key);
                return (
                  <li key={item.question_id} className="rounded-lg border border-slate-200 bg-slate-50 p-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-xs font-semibold text-slate-700">
                        Question {idx + 1} · {PILLAR_LABELS[item.pillar] ?? item.pillar}
                      </span>
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                          item.is_correct ? "bg-emerald-100 text-emerald-800" : "bg-red-100 text-red-800"
                        }`}
                      >
                        {item.is_correct ? "Correct" : "Needs review"}
                      </span>
                    </div>

                    <p className="mt-2 text-sm font-medium text-slate-900">{item.prompt}</p>

                    <div className="mt-2 space-y-1 text-xs text-slate-700">
                      <p>
                        <span className="font-semibold text-slate-900">Your answer:</span>{" "}
                        {selectedOpt ? selectedOpt.text : "Not answered"}
                      </p>
                      <p>
                        <span className="font-semibold text-slate-900">Correct answer:</span>{" "}
                        {correctOpt ? correctOpt.text : item.correct_option_key}
                      </p>
                    </div>

                    <div className="mt-2 rounded border border-slate-200 bg-white p-3 text-xs text-slate-800">
                      <span className="font-semibold text-slate-900">Explanation:</span> {item.explanation}
                    </div>

                    <QuestionReportBox questionId={item.question_id} attemptId={result.attempt_id} />
                  </li>
                );
              })}
            </ol>
          </section>
        </div>
      ) : null}
    </PortalShell>
  );
}
