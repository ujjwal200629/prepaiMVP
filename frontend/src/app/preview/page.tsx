"use client";

import Link from "next/link";
import { IconCalendar, IconCheck } from "@/preview/components/Icons";
import { Chip, GlassCard, ProgressRing, SectionHeader } from "@/preview/components/ui";
import {
  NEXT_BEST_STEP,
  SKILL_SNAPSHOT,
  TODAYS_FOCUS_TASKS,
  UPCOMING_DEADLINE,
  WEEKLY_STREAK,
} from "@/preview/data/home";
import { STUDENT_PROFILE } from "@/preview/data/navigation";
import { usePreviewState } from "@/preview/state/PreviewStateContext";

export default function PreviewHomePage() {
  const { focusDone, toggleFocusTask } = usePreviewState();

  const completedTasks = TODAYS_FOCUS_TASKS.filter((task) => Boolean(focusDone[task.id])).length;

  return (
    <div>
      <SectionHeader
        title={`Good morning, ${STUDENT_PROFILE.firstName}`}
        purpose={`${STUDENT_PROFILE.track} track · ${STUDENT_PROFILE.degree} · ${STUDENT_PROFILE.universityPlain}`}
      />

      {/* Row 1: Today's Focus + Right Column (Next Best Step & Upcoming Deadline) */}
      <div className="grid gap-6 lg:grid-cols-3">
        <GlassCard
          title="Today's focus"
          subtitle="Time-boxed sequence matched to your profile"
          action={
            <ProgressRing
              completed={completedTasks}
              total={TODAYS_FOCUS_TASKS.length}
              label="tasks completed"
              size={64}
            />
          }
          className="lg:col-span-2"
        >
          <ul className="space-y-3">
            {TODAYS_FOCUS_TASKS.map((task) => {
              const checked = Boolean(focusDone[task.id]);
              return (
                <li
                  key={task.id}
                  className={`flex items-start justify-between gap-3 rounded-[var(--pv-radius-inner)] border p-3.5 transition duration-200 ${
                    checked
                      ? "border-[var(--pv-success-border)] bg-[var(--pv-success-soft)]"
                      : "border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)]"
                  }`}
                >
                  <div className="flex min-w-0 flex-1 items-start gap-3">
                    <button
                      type="button"
                      onClick={() => toggleFocusTask(task.id)}
                      aria-label={`Toggle completion for ${task.title}`}
                      aria-pressed={checked}
                      className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full border transition ${
                        checked
                          ? "border-[var(--pv-success)] bg-[var(--pv-success)] text-white"
                          : "border-[var(--pv-text-subtle)] bg-transparent hover:border-[var(--pv-accent)]"
                      }`}
                    >
                      {checked && <IconCheck className="h-3 w-3" />}
                    </button>
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-xs font-semibold text-[var(--pv-accent)]">{task.category}</span>
                        <span className="pv-tabular text-[11px] text-[var(--pv-text-subtle)]">· {task.durationLabel}</span>
                      </div>
                      <p
                        className={`mt-0.5 text-sm font-semibold ${
                          checked ? "line-through text-[var(--pv-text-muted)]" : "text-[var(--pv-text)]"
                        }`}
                      >
                        {task.title}
                      </p>
                      <p className="mt-0.5 text-xs text-[var(--pv-text-muted)]">{task.note}</p>
                    </div>
                  </div>
                  <Link
                    href={task.href}
                    className="shrink-0 rounded-[10px] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-glass-bg-strong)] px-2.5 py-1 text-xs font-semibold text-[var(--pv-accent)] transition hover:border-[var(--pv-accent-border)]"
                  >
                    Open →
                  </Link>
                </li>
              );
            })}
          </ul>
        </GlassCard>

        {/* Right Stack: Next Best Step + Upcoming Deadline */}
        <div className="space-y-6">
          <GlassCard title="Next best step" subtitle="Suggested focus right now" interactive>
            <p className="text-sm font-semibold leading-snug text-[var(--pv-text)]">{NEXT_BEST_STEP.title}</p>
            <p className="mt-2 text-xs leading-relaxed text-[var(--pv-text-muted)]">{NEXT_BEST_STEP.reason}</p>
            <Link
              href={NEXT_BEST_STEP.href}
              className="mt-4 inline-flex items-center justify-center rounded-[var(--pv-radius-inner)] bg-[var(--pv-accent)] px-4 py-2 text-xs font-semibold text-white transition hover:bg-[var(--pv-accent-hover)]"
            >
              {NEXT_BEST_STEP.ctaLabel} →
            </Link>
          </GlassCard>

          <GlassCard
            title="Upcoming deadline"
            action={<IconCalendar className="h-4 w-4 text-[var(--pv-warning)]" />}
            interactive
          >
            <div className="flex items-center justify-between gap-2">
              <p className="text-sm font-semibold text-[var(--pv-text)]">{UPCOMING_DEADLINE.title}</p>
              <Chip tone="warning">{UPCOMING_DEADLINE.deadlineText}</Chip>
            </div>
            <p className="mt-2 text-xs leading-relaxed text-[var(--pv-text-muted)]">{UPCOMING_DEADLINE.eligibilityHint}</p>
            <Link
              href={UPCOMING_DEADLINE.href}
              className="mt-3 inline-block text-xs font-semibold text-[var(--pv-accent)] hover:underline"
            >
              Review eligibility &amp; prepare →
            </Link>
          </GlassCard>
        </div>
      </div>

      {/* Row 2: Weekly Streak + Skill Snapshot */}
      <div className="mt-6 grid gap-6 md:grid-cols-2">
        <GlassCard title="Weekly streak" subtitle={WEEKLY_STREAK.daysCompletedLabel}>
          <div className="grid grid-cols-7 gap-2">
            {WEEKLY_STREAK.days.map((item) => (
              <div
                key={item.day}
                className={`flex flex-col items-center justify-center rounded-[var(--pv-radius-inner)] border py-3 ${
                  item.active
                    ? "border-[var(--pv-accent-border)] bg-[var(--pv-accent-soft)] text-[var(--pv-accent)]"
                    : "border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] text-[var(--pv-text-subtle)]"
                }`}
              >
                <span className="text-[11px] font-semibold">{item.day}</span>
                <span
                  aria-label={item.active ? "Completed day" : "Rest day"}
                  className={`mt-1.5 h-2.5 w-2.5 rounded-full ${
                    item.active ? "bg-[var(--pv-accent)]" : "bg-[var(--pv-glass-outer-ring)]"
                  }`}
                />
              </div>
            ))}
          </div>
        </GlassCard>

        <GlassCard title="Skill snapshot" subtitle="Core Data Analyst pillars">
          <ul className="space-y-3">
            {SKILL_SNAPSHOT.map((skill) => (
              <li key={skill.name} className="flex items-center justify-between gap-4">
                <div>
                  <p className="text-sm font-semibold text-[var(--pv-text)]">{skill.name}</p>
                  <p className="text-xs text-[var(--pv-text-muted)]">{skill.levelLabel}</p>
                </div>
                <div className="flex items-center gap-1.5" aria-label={`${skill.name}: ${skill.levelLabel}`}>
                  {[1, 2, 3, 4].map((dot) => (
                    <span
                      key={dot}
                      className={`h-2 w-6 rounded-full ${
                        dot <= skill.unitsFilled
                          ? "bg-[var(--pv-accent)]"
                          : "bg-[var(--pv-surface-subtle)] border border-[var(--pv-glass-outer-ring)]"
                      }`}
                    />
                  ))}
                </div>
              </li>
            ))}
          </ul>
        </GlassCard>
      </div>
    </div>
  );
}
