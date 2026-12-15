"use client";

import { useState } from "react";
import { IconCheck, IconExternal } from "@/preview/components/Icons";
import {
  Chip,
  GlassCard,
  PreviewButton,
  ProgressRing,
  SectionHeader,
  Stepper,
  Tabs,
} from "@/preview/components/ui";
import {
  HOW_TO_CONTRIBUTE_STEPS,
  MONTHLY_PROJECT_DATA,
  OPEN_SOURCE_DIRECTORY_LINKS,
} from "@/preview/data/projectsPassportAsk";
import { usePreviewState } from "@/preview/state/PreviewStateContext";

export default function PreviewProjectsPage() {
  const { projectMilestones, toggleProjectMilestone, projectRepoUrl, setProjectRepoUrl, showToast } =
    usePreviewState();
  const [subTab, setSubTab] = useState<"monthly" | "opensource">("monthly");
  const [revealedDefence, setRevealedDefence] = useState<number | null>(null);

  const allMilestones = MONTHLY_PROJECT_DATA.weeks.flatMap((w) => w.milestones);
  const completed = allMilestones.filter((m) => Boolean(projectMilestones[m.id])).length;

  return (
    <div>
      <SectionHeader
        title="Projects"
        purpose="Turn weekly milestones and open-source contributions into tangible, reviewable evidence."
        actions={
          <Tabs
            ariaLabel="Projects view"
            active={subTab}
            onChange={setSubTab}
            items={[
              { id: "monthly", label: "Monthly project" },
              { id: "opensource", label: "Open source" },
            ]}
          />
        }
      />

      {subTab === "monthly" ? (
        <div className="grid gap-6 lg:grid-cols-3">
          <GlassCard
            title={MONTHLY_PROJECT_DATA.title}
            subtitle={MONTHLY_PROJECT_DATA.subtitle}
            action={<ProgressRing completed={completed} total={allMilestones.length} label="milestones" size={64} />}
            className="lg:col-span-2"
          >
            {/* 4-Week Timeline Grid */}
            <div className="grid gap-3 sm:grid-cols-2">
              {MONTHLY_PROJECT_DATA.weeks.map((week) => (
                <div
                  key={week.week}
                  className="rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] p-3.5"
                >
                  <div className="flex items-center justify-between gap-2">
                    <Chip tone="accent">{week.week}</Chip>
                    <span className="text-xs font-bold text-[var(--pv-text)]">{week.title}</span>
                  </div>
                  <p className="mt-1.5 text-[11px] text-[var(--pv-text-muted)]">{week.focus}</p>

                  <ul className="mt-3 space-y-2">
                    {week.milestones.map((m) => {
                      const done = Boolean(projectMilestones[m.id]);
                      return (
                        <li key={m.id}>
                          <button
                            type="button"
                            onClick={() => toggleProjectMilestone(m.id)}
                            aria-pressed={done}
                            className={`flex w-full items-start gap-2 rounded-[10px] border p-2 text-left text-xs transition ${
                              done
                                ? "border-[var(--pv-success-border)] bg-[var(--pv-success-soft)] text-[var(--pv-text)]"
                                : "border-[var(--pv-glass-outer-ring)] bg-[var(--pv-glass-bg)] text-[var(--pv-text-muted)] hover:text-[var(--pv-text)]"
                            }`}
                          >
                            <span
                              className={`mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded-full border ${
                                done
                                  ? "border-[var(--pv-success)] bg-[var(--pv-success)] text-white"
                                  : "border-[var(--pv-text-subtle)]"
                              }`}
                            >
                              {done && <IconCheck className="h-2.5 w-2.5" />}
                            </span>
                            <span>{m.text}</span>
                          </button>
                        </li>
                      );
                    })}
                  </ul>
                </div>
              ))}
            </div>

            {/* Repository Link Field */}
            <div className="mt-5 rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] p-4">
              <label htmlFor="pv-project-repo" className="block text-xs font-semibold text-[var(--pv-text)]">
                Repository link
              </label>
              <div className="mt-1.5 flex flex-wrap gap-2">
                <input
                  id="pv-project-repo"
                  type="url"
                  value={projectRepoUrl}
                  onChange={(e) => setProjectRepoUrl(e.target.value)}
                  className="pv-mono min-w-0 flex-1 rounded-[10px] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-solid)] px-3 py-2 text-xs text-[var(--pv-text)]"
                />
                <PreviewButton
                  size="sm"
                  variant="secondary"
                  onClick={() => showToast("Updated repository URL in session memory.")}
                >
                  Save link
                </PreviewButton>
              </div>
            </div>
          </GlassCard>

          {/* Right Column: Feedback Panel & Defence Questions */}
          <div className="space-y-6">
            <GlassCard title="Milestone feedback" subtitle={MONTHLY_PROJECT_DATA.feedbackPanel.heading}>
              <p className="text-xs leading-relaxed text-[var(--pv-text)]">
                {MONTHLY_PROJECT_DATA.feedbackPanel.detail}
              </p>
            </GlassCard>

            <GlassCard title="Defence questions" subtitle="Explain your schema and trade-offs orally">
              <div className="space-y-3">
                {MONTHLY_PROJECT_DATA.defenceQuestions.map((item, idx) => {
                  const open = revealedDefence === idx;
                  return (
                    <div
                      key={item.q}
                      className="rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] p-3 text-xs"
                    >
                      <p className="font-semibold text-[var(--pv-text)]">{item.q}</p>
                      <button
                        type="button"
                        onClick={() => setRevealedDefence(open ? null : idx)}
                        className="mt-2 font-semibold text-[var(--pv-accent)] hover:underline"
                      >
                        {open ? "Hide approach" : "View strong approach"}
                      </button>
                      {open && <p className="mt-1.5 leading-relaxed text-[var(--pv-text-muted)]">{item.a}</p>}
                    </div>
                  );
                })}
              </div>
            </GlassCard>
          </div>
        </div>
      ) : (
        <div className="space-y-6">
          <GlassCard title="How to contribute" subtitle="Clean four-step workflow before opening a pull request">
            <Stepper steps={HOW_TO_CONTRIBUTE_STEPS} />
          </GlassCard>

          <GlassCard title="Real beginner issue directories" subtitle="Every link opens live open-source starter queues">
            <div className="grid gap-4 sm:grid-cols-2">
              {OPEN_SOURCE_DIRECTORY_LINKS.map((item) => (
                <article
                  key={item.id}
                  className="flex flex-col justify-between rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] p-4"
                >
                  <div>
                    <h3 className="text-sm font-semibold text-[var(--pv-text)]">{item.title}</h3>
                    <p className="mt-1 text-xs text-[var(--pv-text-muted)]">{item.description}</p>
                  </div>
                  <a
                    href={item.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="mt-3 inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--pv-accent)] hover:underline"
                  >
                    <span>Open issue finder</span>
                    <IconExternal className="h-3.5 w-3.5" />
                  </a>
                </article>
              ))}
            </div>
          </GlassCard>
        </div>
      )}
    </div>
  );
}
