"use client";

import Link from "next/link";
import { IconBell, IconCheck } from "@/preview/components/Icons";
import {
  PageHeader,
  PreviewBadge,
  PreviewButton,
  PreviewCard,
  ProgressBar,
  ProgressRing,
} from "@/preview/components/ui";
import {
  DEMO_STUDENT_PROFILE,
  INITIAL_DAILY_PLAN,
  ORCHESTRATOR_DECISION_CHAIN,
  PREVIEW_NOTIFICATIONS,
} from "@/preview/data/dashboard";
import { usePreviewState } from "@/preview/state/PreviewStateContext";

export default function PreviewDashboardPage() {
  const { planDoneMap, togglePlanItem, role } = usePreviewState();

  const completedCount = INITIAL_DAILY_PLAN.filter((item) => Boolean(planDoneMap[item.id])).length;
  const completedMinutes = INITIAL_DAILY_PLAN.reduce(
    (acc, item) => (planDoneMap[item.id] ? acc + item.minutesExample : acc),
    0,
  );
  const totalMinutes = INITIAL_DAILY_PLAN.reduce((acc, item) => acc + item.minutesExample, 0);

  return (
    <div>
      <PageHeader
        eyebrow="Concept Screen 1 · Coordinated Daily Plan"
        title={`Asha's Day — ${DEMO_STUDENT_PROFILE.track} Track`}
        purpose="One orchestrated daily sequence combining learning, revision notes, original SQL practice, short interview prep, and project execution — built around a single student evidence model."
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <PreviewBadge tone="accent">Profile: {DEMO_STUDENT_PROFILE.name}</PreviewBadge>
            <PreviewBadge tone="neutral">Viewing as: {role}</PreviewBadge>
          </div>
        }
      />

      {/* Top Overview Grid */}
      <div className="grid gap-4 lg:grid-cols-3">
        <PreviewCard
          title="Example Daily Progress"
          subtitle="Illustrative 120-minute example sequence (click tasks below to toggle)"
          action={<PreviewBadge tone="info">Example</PreviewBadge>}
        >
          <ProgressRing
            completed={completedCount}
            total={INITIAL_DAILY_PLAN.length}
            label="Example blocks checked"
          />
          <div className="mt-4">
            <ProgressBar
              value={completedMinutes}
              max={totalMinutes}
              label="Example study minutes completed today"
              tone="success"
            />
          </div>
          <p className="mt-3 text-[11px] leading-relaxed text-[var(--pv-text-muted)]">
            Illustrative values only — checking off daily study items does not represent verified competency mastery.
          </p>
        </PreviewCard>

        <PreviewCard
          title="Orchestrator: Why Today's Order?"
          subtitle="Deterministic rules engine explains plan sequencing clearly"
          action={<PreviewBadge tone="accent">Example Orchestration</PreviewBadge>}
          className="lg:col-span-2"
        >
          <ol className="space-y-2.5">
            {ORCHESTRATOR_DECISION_CHAIN.map((step) => (
              <li
                key={step.order}
                className="rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/50 px-3.5 py-2.5"
              >
                <div className="flex flex-wrap items-center gap-2">
                  <PreviewBadge tone="accent">{step.order}</PreviewBadge>
                  <span className="text-xs font-semibold text-[var(--pv-text)]">{step.signal}</span>
                </div>
                <p className="mt-1 text-xs text-[var(--pv-text-muted)]">{step.action}</p>
              </li>
            ))}
          </ol>
        </PreviewCard>
      </div>

      {/* Main Content: Daily Plan + Notifications */}
      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <PreviewCard
          title={`Today's Budgeted Sequence (${DEMO_STUDENT_PROFILE.dailyBudgetLabel})`}
          subtitle="Instead of 6 separate feeds, one prioritised queue connects every agent"
          className="lg:col-span-2"
        >
          <div className="space-y-3">
            {INITIAL_DAILY_PLAN.map((block) => {
              const checked = Boolean(planDoneMap[block.id]);
              return (
                <article
                  key={block.id}
                  className={`rounded-[var(--pv-radius-md)] border p-3.5 transition ${
                    checked
                      ? "border-[var(--pv-success-border)] bg-[var(--pv-success-soft)]/35"
                      : "border-[var(--pv-border)] bg-[var(--pv-surface)]"
                  }`}
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <PreviewBadge tone="neutral">{block.category}</PreviewBadge>
                        <span className="text-[11px] font-semibold text-[var(--pv-text-subtle)]">
                          {block.slotLabel} · Example: {block.minutesExample} min
                        </span>
                      </div>
                      <h3 className="mt-1.5 text-sm font-bold text-[var(--pv-text)]">{block.title}</h3>
                      <p className="mt-1 text-xs text-[var(--pv-text-muted)]">{block.whyChosen}</p>
                      <p className="mt-1 text-[11px] italic text-[var(--pv-text-subtle)]">{block.evidenceRuleNote}</p>
                    </div>

                    <div className="flex shrink-0 items-center gap-2">
                      <PreviewButton
                        variant={checked ? "secondary" : "primary"}
                        size="sm"
                        onClick={() => togglePlanItem(block.id)}
                        aria-pressed={checked}
                      >
                        {checked ? (
                          <>
                            <IconCheck className="h-3.5 w-3.5" />
                            <span>Done</span>
                          </>
                        ) : (
                          <span>Mark done</span>
                        )}
                      </PreviewButton>
                      <Link
                        href={block.targetHref}
                        className="rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] px-2.5 py-1.5 text-xs font-semibold text-[var(--pv-accent)] hover:bg-[var(--pv-surface-2)]"
                      >
                        Open →
                      </Link>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        </PreviewCard>

        <PreviewCard
          title="Notifications & Guardrails"
          subtitle="Approval gates and agent alerts for Asha Verma (Example alerts)"
          action={<IconBell className="h-4 w-4 text-[var(--pv-text-muted)]" />}
        >
          <div className="space-y-3">
            {PREVIEW_NOTIFICATIONS.map((notif) => (
              <Link
                key={notif.id}
                href={notif.href}
                className="block rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/40 p-3 transition hover:border-[var(--pv-accent)]"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold text-[var(--pv-text)]">{notif.title}</span>
                  <PreviewBadge tone={notif.tone}>{notif.tag}</PreviewBadge>
                </div>
                <p className="mt-1 text-xs leading-relaxed text-[var(--pv-text-muted)]">{notif.detail}</p>
              </Link>
            ))}
          </div>

          <div className="mt-4 rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)] p-3 text-[11px] text-[var(--pv-text-muted)]">
            <p className="font-semibold text-[var(--pv-text)]">Want to see the live backend instead?</p>
            <Link href="/student/dashboard" className="mt-1 inline-block font-semibold text-[var(--pv-accent)] underline">
              Switch to Working Student MVP →
            </Link>
          </div>
        </PreviewCard>
      </div>
    </div>
  );
}
