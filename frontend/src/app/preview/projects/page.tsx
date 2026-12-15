"use client";

import { useState } from "react";
import { IconCheck, IconExternal, IconFolderGit } from "@/preview/components/Icons";
import {
  PageHeader,
  PreviewBadge,
  PreviewButton,
  PreviewCard,
  ProgressBar,
} from "@/preview/components/ui";
import {
  HOW_TO_CONTRIBUTE_STEPS,
  MONTHLY_PROJECT_PLAN,
  OPEN_SOURCE_PATHS,
  PROJECT_DEFENCE_QUESTIONS,
  PROJECT_MENTOR_FEEDBACK_EXAMPLE,
} from "@/preview/data/ecosystem";
import { usePreviewState } from "@/preview/state/PreviewStateContext";

export default function PreviewProjectsPage() {
  const { projectMilestones, toggleProjectMilestone, githubRepoUrl, setGithubRepoUrl, notify } =
    usePreviewState();
  const [revealedDefenceIdx, setRevealedDefenceIdx] = useState<number | null>(null);

  const allMilestones = MONTHLY_PROJECT_PLAN.flatMap((w) => w.milestones);
  const doneCount = allMilestones.filter((m) => Boolean(projectMilestones[m.id])).length;

  return (
    <div>
      <PageHeader
        eyebrow="Concept Screen 6 · Agent 5 (Projects & Open Source)"
        title="4-Week Monthly Project & Open-Source Pathways"
        purpose="Practical Stage 4 proof-of-work built through weekly milestones, rubric feedback, oral defence checks, and real beginner open-source contribution hubs."
      />

      {/* Part (a): Monthly Project */}
      <div className="mb-6 grid gap-6 lg:grid-cols-3">
        <PreviewCard
          title="(a) Monthly Project: Retail Returns Warehouse (Example)"
          subtitle="4-week milestone progression toward Stage 4 Practical Demonstration"
          action={<PreviewBadge tone="accent">Week 1–4 Plan</PreviewBadge>}
          className="lg:col-span-2"
        >
          <div className="mb-4">
            <ProgressBar
              value={doneCount}
              max={allMilestones.length}
              label="Milestones checked off (in memory)"
              tone="success"
            />
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            {MONTHLY_PROJECT_PLAN.map((week) => (
              <div
                key={week.week}
                className="rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/40 p-3.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <PreviewBadge tone="info">{week.week}</PreviewBadge>
                  <span className="text-xs font-bold text-[var(--pv-text)]">{week.title}</span>
                </div>
                <p className="mt-1.5 text-[11px] text-[var(--pv-text-muted)]">{week.focus}</p>
                <ul className="mt-2.5 space-y-2">
                  {week.milestones.map((m) => {
                    const checked = Boolean(projectMilestones[m.id]);
                    return (
                      <li key={m.id}>
                        <button
                          type="button"
                          onClick={() => toggleProjectMilestone(m.id)}
                          aria-pressed={checked}
                          className={`flex w-full items-start gap-2 rounded-[var(--pv-radius-sm)] border p-2 text-left text-xs transition ${
                            checked
                              ? "border-[var(--pv-success-border)] bg-[var(--pv-success-soft)]/50 text-[var(--pv-text)]"
                              : "border-[var(--pv-border)] bg-[var(--pv-surface)] text-[var(--pv-text-muted)] hover:text-[var(--pv-text)]"
                          }`}
                        >
                          <span
                            className={`mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded border ${
                              checked
                                ? "border-[var(--pv-success)] bg-[var(--pv-success)] text-white"
                                : "border-[var(--pv-border-strong)]"
                            }`}
                          >
                            {checked && <IconCheck className="h-3 w-3" />}
                          </span>
                          <span>{m.label}</span>
                        </button>
                      </li>
                    );
                  })}
                </ul>
              </div>
            ))}
          </div>

          {/* GitHub Repo Link Input (Read-Only link-in concept) */}
          <div className="mt-5 rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/50 p-3.5">
            <label htmlFor="preview-gh-repo" className="block text-xs font-bold text-[var(--pv-text)]">
              Linked GitHub Repository (Read-Only Concept — Approval Required for any repo write)
            </label>
            <div className="mt-1.5 flex flex-wrap gap-2">
              <input
                id="preview-gh-repo"
                type="url"
                value={githubRepoUrl}
                onChange={(e) => setGithubRepoUrl(e.target.value)}
                className="preview-mono min-w-0 flex-1 rounded-[var(--pv-radius-sm)] border border-[var(--pv-border)] bg-[var(--pv-surface)] px-3 py-1.5 text-xs text-[var(--pv-text)]"
              />
              <PreviewButton
                size="sm"
                variant="secondary"
                onClick={() => notify("Saved project repo reference in memory (read-only concept).", "success")}
              >
                <IconFolderGit className="h-3.5 w-3.5" />
                <span>Update Link</span>
              </PreviewButton>
            </div>
          </div>
        </PreviewCard>

        {/* Mentor Feedback & Defence Questions */}
        <div className="space-y-5">
          <PreviewCard
            title="Project Feedback Review"
            subtitle={PROJECT_MENTOR_FEEDBACK_EXAMPLE.reviewer}
            action={<PreviewBadge tone="warning">{PROJECT_MENTOR_FEEDBACK_EXAMPLE.label}</PreviewBadge>}
          >
            <p className="text-xs leading-relaxed text-[var(--pv-text)]">
              {PROJECT_MENTOR_FEEDBACK_EXAMPLE.summary}
            </p>
          </PreviewCard>

          <PreviewCard
            title="Week 4 Defence Questions"
            subtitle="Students explain architecture & edge cases orally"
          >
            <div className="space-y-3">
              {PROJECT_DEFENCE_QUESTIONS.map((item, idx) => {
                const open = revealedDefenceIdx === idx;
                return (
                  <div
                    key={item.question}
                    className="rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/40 p-3 text-xs"
                  >
                    <p className="font-semibold text-[var(--pv-text)]">{item.question}</p>
                    <button
                      type="button"
                      onClick={() => setRevealedDefenceIdx(open ? null : idx)}
                      className="mt-2 font-semibold text-[var(--pv-accent)] hover:underline"
                    >
                      {open ? "Hide example answer" : "Show example defence reasoning"}
                    </button>
                    {open && <p className="mt-1.5 text-[var(--pv-text-muted)]">{item.exampleAnswer}</p>}
                  </div>
                );
              })}
            </div>
          </PreviewCard>
        </div>
      </div>

      {/* Part (b): Open-Source Contributions */}
      <PreviewCard
        title="(b) Open-Source Contribution Discovery & Playbook"
        subtitle="Real beginner-issue search links paired with illustrative health indicators (deferred post-MVP)"
        action={<PreviewBadge tone="info">Deferred Post-MVP Concept</PreviewBadge>}
      >
        <div className="grid gap-4 md:grid-cols-2">
          {OPEN_SOURCE_PATHS.map((oss) => (
            <div
              key={oss.id}
              className="flex flex-col justify-between rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/40 p-3.5 text-xs"
            >
              <div>
                <h3 className="text-sm font-bold text-[var(--pv-text)]">{oss.title}</h3>
                <p className="mt-1 text-[var(--pv-text-muted)]">{oss.description}</p>
                <p className="mt-2 rounded bg-[var(--pv-surface)] px-2.5 py-1.5 text-[11px] font-medium text-[var(--pv-info)]">
                  {oss.healthExample}
                </p>
              </div>
              <a
                href={oss.url}
                target="_blank"
                rel="noopener noreferrer"
                className="mt-3 inline-flex items-center gap-1 font-semibold text-[var(--pv-accent)] hover:underline"
              >
                <span>Open real issue finder</span>
                <IconExternal className="h-3 w-3" />
              </a>
            </div>
          ))}
        </div>

        <div className="mt-5 rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface)] p-4">
          <h3 className="text-xs font-bold uppercase tracking-wide text-[var(--pv-text-subtle)]">
            How to Contribute Safely (Step-by-Step Guide)
          </h3>
          <ol className="mt-2 grid gap-2 text-xs text-[var(--pv-text)] sm:grid-cols-2 lg:grid-cols-5">
            {HOW_TO_CONTRIBUTE_STEPS.map((step) => (
              <li
                key={step}
                className="rounded-[var(--pv-radius-sm)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/50 p-2.5"
              >
                {step}
              </li>
            ))}
          </ol>
        </div>
      </PreviewCard>
    </div>
  );
}
