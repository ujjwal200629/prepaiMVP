"use client";

import { useEffect, useState } from "react";
import { IconExternal, IconTerminal } from "@/preview/components/Icons";
import { Chip, GlassCard, PreviewButton, SectionHeader, Stepper } from "@/preview/components/ui";
import { FOUR_STAGES_STEPPER, PRACTISE_ANYWHERE_LINKS, PREPAI_SQL_TASK } from "@/preview/data/learnPractice";

export default function PreviewPracticePage() {
  const [sqlCode, setSqlCode] = useState(PREPAI_SQL_TASK.starterSql);
  const [ranSql, setRanSql] = useState(false);
  const [timerRunning, setTimerRunning] = useState(false);
  const [secondsLeft, setSecondsLeft] = useState(18 * 60);

  useEffect(() => {
    if (!timerRunning) return;
    const id = setInterval(() => {
      setSecondsLeft((s) => (s > 0 ? s - 1 : 0));
    }, 1000);
    return () => clearInterval(id);
  }, [timerRunning]);

  const mins = String(Math.floor(secondsLeft / 60)).padStart(2, "0");
  const secs = String(secondsLeft % 60).padStart(2, "0");

  return (
    <div>
      <SectionHeader
        title="Practice"
        purpose="Drill externally at your own pace, then prove skills with original SQL queries inside PrepAI assessments."
      />

      {/* Practise Anywhere */}
      <GlassCard
        title="Practise anywhere"
        subtitle="External problem platforms for self-paced practice"
        action={<Chip tone="neutral">External practice ≠ verified mastery</Chip>}
        className="mb-6"
      >
        <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
          {PRACTISE_ANYWHERE_LINKS.map((item) => (
            <div
              key={item.id}
              className="flex flex-col justify-between rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] p-4"
            >
              <div>
                <p className="text-[11px] font-bold uppercase tracking-wider text-[var(--pv-accent)]">
                  {item.platform}
                </p>
                <h3 className="mt-1 text-xs font-semibold text-[var(--pv-text)]">{item.title}</h3>
                <p className="mt-1 text-[11px] leading-relaxed text-[var(--pv-text-muted)]">{item.note}</p>
              </div>
              <a
                href={item.url}
                target="_blank"
                rel="noopener noreferrer"
                className="mt-3 inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--pv-accent)] hover:underline"
              >
                <span>Open {item.platform}</span>
                <IconExternal className="h-3.5 w-3.5" />
              </a>
            </div>
          ))}
        </div>
      </GlassCard>

      {/* PrepAI Assessments: SQL Editor + Timed Card */}
      <div className="mb-6 grid gap-6 lg:grid-cols-3">
        <GlassCard
          title="PrepAI assessments"
          subtitle={PREPAI_SQL_TASK.title}
          action={<Chip tone="accent">Unseen query check</Chip>}
          className="lg:col-span-2"
        >
          <p className="text-xs leading-relaxed text-[var(--pv-text-muted)]">{PREPAI_SQL_TASK.prompt}</p>

          <label htmlFor="pv-sql-panel" className="mt-3 block text-xs font-semibold text-[var(--pv-text)]">
            SQL Editor Panel
          </label>
          <textarea
            id="pv-sql-panel"
            rows={8}
            value={sqlCode}
            onChange={(e) => setSqlCode(e.target.value)}
            className="pv-mono mt-1.5 w-full rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-slate-950 p-3.5 text-xs text-slate-100"
          />

          <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
            <PreviewButton onClick={() => setRanSql(true)}>
              <IconTerminal className="h-4 w-4" />
              <span>Run query</span>
            </PreviewButton>
            <span className="text-[11px] text-[var(--pv-text-subtle)]">
              Returns pre-written output in this browser prototype.
            </span>
          </div>

          {ranSql && (
            <div className="mt-4 overflow-x-auto rounded-[var(--pv-radius-inner)] border border-[var(--pv-success-border)] bg-[var(--pv-success-soft)] p-3.5">
              <div className="mb-2 flex items-center justify-between gap-2">
                <span className="text-xs font-semibold text-[var(--pv-success)]">Query Result Table</span>
                <Chip tone="success">Matched expected output</Chip>
              </div>
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-[var(--pv-success-border)]">
                    {PREPAI_SQL_TASK.resultColumns.map((col) => (
                      <th key={col} className="px-3 py-1.5 font-semibold text-[var(--pv-text)]">
                        {col}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--pv-success-border)]/40">
                  {PREPAI_SQL_TASK.resultRows.map((row, idx) => (
                    <tr key={idx}>
                      {row.map((cell, ci) => (
                        <td key={ci} className="pv-mono px-3 py-1.5 text-[var(--pv-text)]">
                          {cell}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </GlassCard>

        {/* Timed Test Card */}
        <GlassCard title="Timed Assessment" subtitle="Focused verification window">
          <div className="rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] p-4 text-center">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-[var(--pv-text-subtle)]">
              Time remaining
            </p>
            <p className="pv-tabular mt-1 text-3xl font-bold text-[var(--pv-text)]">
              {mins}:{secs}
            </p>
            <div className="mt-3 flex justify-center gap-2">
              <PreviewButton size="sm" onClick={() => setTimerRunning((v) => !v)}>
                {timerRunning ? "Pause timer" : "Start timer"}
              </PreviewButton>
              <PreviewButton
                size="sm"
                variant="secondary"
                onClick={() => {
                  setTimerRunning(false);
                  setSecondsLeft(18 * 60);
                }}
              >
                Reset
              </PreviewButton>
            </div>
          </div>

          <div className="mt-4 rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] p-3.5 text-xs leading-relaxed text-[var(--pv-text-muted)]">
            <p className="font-semibold text-[var(--pv-text)]">Why timed unseen scenarios?</p>
            <p className="mt-1">
              Each student gets varied table schemas and follow-up reasoning prompts rather than static memorized
              benchmarks.
            </p>
          </div>
        </GlassCard>
      </div>

      {/* Four Evidence Stages Horizontal Stepper */}
      <GlassCard title="How skills move from claimed to verified" subtitle="PrepAI's four evidence stages">
        <Stepper steps={FOUR_STAGES_STEPPER} />
      </GlassCard>
    </div>
  );
}
