"use client";

import { useState } from "react";
import { IconExternal, IconTerminal } from "@/preview/components/Icons";
import { PageHeader, PreviewBadge, PreviewButton, PreviewCard } from "@/preview/components/ui";
import {
  EXTERNAL_PRACTICE_LINKS,
  FOUR_EVIDENCE_STAGES_INFO,
  ORIGINAL_SQL_ASSESSMENT,
} from "@/preview/data/learning";

export default function PreviewPracticePage() {
  const [sqlText, setSqlText] = useState(ORIGINAL_SQL_ASSESSMENT.starterSql);
  const [hasRun, setHasRun] = useState(false);
  const [showVivaAnswer, setShowVivaAnswer] = useState(false);

  return (
    <div>
      <PageHeader
        eyebrow="Concept Screen 4 · Agent 3 (Practice & Assessment)"
        title="External Practice vs. PrepAI Original Assessment"
        purpose="Contrast unverified external problem sets with PrepAI's planned sandboxed SQL execution + viva explanation defense."
      />

      {/* Part (a): External Practice */}
      <PreviewCard
        title="(a) External Practice Platforms"
        subtitle="Real links opening in new tabs for self-paced drills"
        action={<PreviewBadge tone="warning">Activity Only — Not Verified Mastery</PreviewBadge>}
        className="mb-6"
      >
        <div className="mb-4 rounded-[var(--pv-radius-md)] border border-[var(--pv-warning-border)] bg-[var(--pv-warning-soft)] p-3 text-xs text-[var(--pv-warning)]">
          <strong>Evidence Boundary:</strong> External completion on third-party sites (LeetCode, HackerRank, Kaggle) is{" "}
          <strong>not</strong> verified mastery in PrepAI and never counts as Stage 3 verification.
        </div>

        <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
          {EXTERNAL_PRACTICE_LINKS.map((item) => (
            <div
              key={item.id}
              className="flex flex-col justify-between rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/40 p-3.5"
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <PreviewBadge tone="neutral">{item.platform}</PreviewBadge>
                  <span className="text-[11px] font-medium text-[var(--pv-text-subtle)]">{item.topicTag}</span>
                </div>
                <h3 className="mt-2 text-xs font-bold text-[var(--pv-text)]">{item.title}</h3>
                <p className="mt-1 text-[11px] leading-relaxed text-[var(--pv-text-muted)]">{item.note}</p>
              </div>
              <a
                href={item.url}
                target="_blank"
                rel="noopener noreferrer"
                className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-[var(--pv-accent)] hover:underline"
              >
                <span>Open {item.platform}</span>
                <IconExternal className="h-3 w-3" />
              </a>
            </div>
          ))}
        </div>
      </PreviewCard>

      {/* Part (b): PrepAI Original Assessment Concept */}
      <div className="grid gap-6 lg:grid-cols-3">
        <PreviewCard
          title="(b) PrepAI Original Assessment Concept"
          subtitle={ORIGINAL_SQL_ASSESSMENT.title}
          action={<PreviewBadge tone="accent">Planned Stage 3 Concept</PreviewBadge>}
          className="lg:col-span-2"
        >
          {/* Timed Assessment Mock-up Bar */}
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2 rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)] px-3 py-2 text-xs">
            <span className="font-semibold text-[var(--pv-text)]">Timed Assessment Mock-up (Unseen Variant)</span>
            <span className="preview-mono rounded bg-[var(--pv-surface)] px-2 py-0.5 text-[11px] font-bold text-[var(--pv-accent)]">
              Timer Example: 18:00 remaining
            </span>
          </div>

          <p className="text-xs leading-relaxed text-[var(--pv-text)]">{ORIGINAL_SQL_ASSESSMENT.scenarioPrompt}</p>

          <label htmlFor="preview-sql-editor" className="mt-3 block text-xs font-semibold text-[var(--pv-text)]">
            SQL Sandbox Editor (Simulated UI only)
          </label>
          <textarea
            id="preview-sql-editor"
            rows={8}
            value={sqlText}
            onChange={(e) => setSqlText(e.target.value)}
            className="preview-mono mt-1.5 w-full rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-slate-950 p-3 text-xs text-slate-100"
          />

          <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
            <PreviewButton onClick={() => setHasRun(true)}>
              <IconTerminal className="h-3.5 w-3.5" />
              <span>Run SQL (Example Output)</span>
            </PreviewButton>
            <span className="text-[11px] text-[var(--pv-text-subtle)]">
              Does not execute code on server — returns pre-written example output table.
            </span>
          </div>

          {hasRun && (
            <div className="mt-4 rounded-[var(--pv-radius-md)] border border-[var(--pv-success-border)] bg-[var(--pv-success-soft)]/40 p-3">
              <div className="mb-2 flex items-center justify-between">
                <span className="text-xs font-bold text-[var(--pv-success)]">Pre-written Result Table (Example)</span>
                <PreviewBadge tone="success">Deterministic Match Preview</PreviewBadge>
              </div>
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-[var(--pv-border)]">
                    {ORIGINAL_SQL_ASSESSMENT.simulatedOutput.columns.map((c) => (
                      <th key={c} className="px-2.5 py-1.5 font-semibold text-[var(--pv-text)]">
                        {c}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--pv-border)]">
                  {ORIGINAL_SQL_ASSESSMENT.simulatedOutput.rows.map((r, i) => (
                    <tr key={i}>
                      {r.map((cell, ci) => (
                        <td key={ci} className="preview-mono px-2.5 py-1.5 text-[var(--pv-text)]">
                          {cell}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* Viva Card */}
          <div className="mt-5 rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/50 p-3.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-xs font-bold text-[var(--pv-text)]">Viva Explanation Check (Anti-Copy Defence)</h3>
              <PreviewButton size="sm" variant="secondary" onClick={() => setShowVivaAnswer((v) => !v)}>
                {showVivaAnswer ? "Hide example reasoning" : "Show example reasoning"}
              </PreviewButton>
            </div>
            <p className="mt-1.5 text-xs text-[var(--pv-text-muted)]">{ORIGINAL_SQL_ASSESSMENT.vivaPrompt}</p>
            {showVivaAnswer && (
              <p className="mt-2 rounded bg-[var(--pv-surface)] p-2.5 text-xs text-[var(--pv-text)]">
                {ORIGINAL_SQL_ASSESSMENT.vivaExpectedReasoning}
              </p>
            )}
          </div>
        </PreviewCard>

        {/* Four Evidence Stages Explanation */}
        <PreviewCard
          title="Four Evidence Stages"
          subtitle="Why passing an external quiz does not equal verified skill"
        >
          <ol className="space-y-2.5">
            {FOUR_EVIDENCE_STAGES_INFO.map((item) => (
              <li
                key={item.stage}
                className="rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/40 p-3"
              >
                <p className="text-xs font-bold text-[var(--pv-text)]">{item.stage}</p>
                <p className="mt-0.5 text-xs text-[var(--pv-text-muted)]">{item.meaning}</p>
                <p className="mt-1 text-[11px] font-medium text-[var(--pv-accent)]">{item.rule}</p>
              </li>
            ))}
          </ol>
        </PreviewCard>
      </div>
    </div>
  );
}
