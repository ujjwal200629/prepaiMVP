"use client";

import { useState } from "react";
import { IconBell, IconExternal } from "@/preview/components/Icons";
import {
  PageHeader,
  PreviewBadge,
  PreviewButton,
  PreviewCard,
  PreviewDialog,
  TabList,
} from "@/preview/components/ui";
import {
  EXAMPLE_OPPORTUNITIES,
  type ExampleOpportunityCard,
  OPPORTUNITY_CATEGORIES,
  type OpportunityCategory,
  OPPORTUNITY_STATUS_FLOW,
} from "@/preview/data/opportunities";
import { type OpportunityStatus, usePreviewState } from "@/preview/state/PreviewStateContext";

export default function PreviewOpportunitiesPage() {
  const {
    opportunityStatuses,
    setOpportunityStatus,
    opportunityReminders,
    toggleOpportunityReminder,
    notify,
  } = usePreviewState();

  const [viewMode, setViewMode] = useState<"categories" | "calendar">("categories");
  const [activeCategory, setActiveCategory] = useState<OpportunityCategory>("Internships");
  const [applyTarget, setApplyTarget] = useState<ExampleOpportunityCard | null>(null);

  const visibleCards = EXAMPLE_OPPORTUNITIES.filter((card) => card.category === activeCategory);

  const calendarMonths = ["Jan 2027 (Example)", "Feb 2027 (Example)", "Mar 2027 (Example)"] as const;

  return (
    <div>
      <PageHeader
        eyebrow="Concept Screen 5 · Agent 4 (Global Opportunity Intelligence)"
        title="Verified-Hub Opportunity Matching & Tracker"
        purpose="Illustrative example opportunities matched to Asha's eligibility gaps — paired with real external discovery hubs, a 9-state tracker, calendar reminders, and human-in-the-loop apply confirmation."
        actions={
          <div className="flex flex-wrap gap-1.5">
            <PreviewButton
              size="sm"
              variant={viewMode === "categories" ? "primary" : "secondary"}
              onClick={() => setViewMode("categories")}
              aria-pressed={viewMode === "categories"}
            >
              12 Category Tabs
            </PreviewButton>
            <PreviewButton
              size="sm"
              variant={viewMode === "calendar" ? "primary" : "secondary"}
              onClick={() => setViewMode("calendar")}
              aria-pressed={viewMode === "calendar"}
            >
              Opportunity Calendar
            </PreviewButton>
          </div>
        }
      />

      {viewMode === "categories" ? (
        <>
          <div className="mb-5">
            <TabList
              ariaLabel="Opportunity categories"
              active={activeCategory}
              onChange={setActiveCategory}
              tabs={OPPORTUNITY_CATEGORIES.map((cat) => ({ id: cat, label: cat }))}
            />
          </div>

          <div className="grid gap-5 lg:grid-cols-2">
            {visibleCards.map((opp) => {
              const currentStatus = opportunityStatuses[opp.id] ?? opp.defaultStatus;
              const reminderOn = Boolean(opportunityReminders[opp.id]);

              return (
                <PreviewCard
                  key={opp.id}
                  title={opp.title}
                  subtitle={`${opp.organization} · ${opp.deadlineLabel}`}
                  action={<PreviewBadge tone="warning">Example opportunity</PreviewBadge>}
                >
                  <div className="mb-3 flex flex-wrap items-center gap-2 text-xs">
                    <PreviewBadge tone="info">{opp.fundingDetail}</PreviewBadge>
                    <PreviewBadge tone="accent">Tracker: {currentStatus}</PreviewBadge>
                  </div>

                  {/* Eligibility Checklist */}
                  <div className="rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/50 p-3">
                    <p className="text-[11px] font-bold uppercase tracking-wide text-[var(--pv-text-subtle)]">
                      Eligibility Checklist
                    </p>
                    <ul className="mt-1.5 space-y-1 text-xs">
                      {opp.eligibilityChecklist.map((item) => (
                        <li key={item.label} className="flex items-center justify-between gap-2">
                          <span className="text-[var(--pv-text)]">{item.label}</span>
                          <PreviewBadge tone={item.met ? "success" : "warning"}>
                            {item.met ? "Met" : "Missing"}
                          </PreviewBadge>
                        </li>
                      ))}
                    </ul>
                  </div>

                  {/* Why Match / Improve / Prep */}
                  <div className="mt-3 space-y-2 text-xs">
                    <p>
                      <strong className="text-[var(--pv-text)]">Why you match:</strong>{" "}
                      <span className="text-[var(--pv-text-muted)]">{opp.whyYouMatch}</span>
                    </p>
                    <p>
                      <strong className="text-[var(--pv-text)]">What to improve:</strong>{" "}
                      <span className="text-[var(--pv-text-muted)]">{opp.whatToImprove}</span>
                    </p>
                    <div>
                      <strong className="text-[var(--pv-text)]">Preparation roadmap:</strong>
                      <ul className="mt-1 list-disc pl-4 text-[var(--pv-text-muted)]">
                        {opp.preparationRoadmap.map((step) => (
                          <li key={step}>{step}</li>
                        ))}
                      </ul>
                    </div>
                  </div>

                  {/* Controls Row: Tracker + Apply + Reminder + Real Link */}
                  <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-[var(--pv-border)] pt-3">
                    <label className="flex items-center gap-1.5 text-xs">
                      <span className="font-medium text-[var(--pv-text-muted)]">Status:</span>
                      <select
                        aria-label={`Status for ${opp.title}`}
                        value={currentStatus}
                        onChange={(e) => setOpportunityStatus(opp.id, e.target.value as OpportunityStatus)}
                        className="rounded-[var(--pv-radius-sm)] border border-[var(--pv-border)] bg-[var(--pv-surface)] px-2 py-1 text-xs font-medium text-[var(--pv-text)]"
                      >
                        {OPPORTUNITY_STATUS_FLOW.map((s) => (
                          <option key={s} value={s}>
                            {s}
                          </option>
                        ))}
                      </select>
                    </label>

                    <div className="flex flex-wrap items-center gap-2">
                      <PreviewButton
                        size="sm"
                        variant={reminderOn ? "secondary" : "ghost"}
                        onClick={() => toggleOpportunityReminder(opp.id)}
                        aria-pressed={reminderOn}
                      >
                        <IconBell className="h-3.5 w-3.5" />
                        <span>{reminderOn ? "Reminder On" : "Remind me"}</span>
                      </PreviewButton>

                      <PreviewButton
                        size="sm"
                        onClick={() => setApplyTarget(opp)}
                        disabled={currentStatus === "Applied"}
                      >
                        {currentStatus === "Applied" ? "Marked Applied" : "Apply (Approval Required)"}
                      </PreviewButton>

                      <a
                        href={opp.hubUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] px-2.5 py-1.5 text-xs font-semibold text-[var(--pv-accent)] hover:bg-[var(--pv-surface-2)]"
                      >
                        <span>{opp.hubLabel}</span>
                        <IconExternal className="h-3 w-3" />
                      </a>
                    </div>
                  </div>
                </PreviewCard>
              );
            })}
          </div>
        </>
      ) : (
        /* Opportunity Calendar + Deadline Reminder View */
        <div className="space-y-5">
          <PreviewCard
            title="Opportunity Calendar & Deadline Reminders (Example Schedule)"
            subtitle="Consolidates upcoming deadlines across tracked scholarships, internships, hackathons, and OSS cohorts"
            action={<PreviewBadge tone="info">Concept Calendar</PreviewBadge>}
          >
            <div className="grid gap-4 md:grid-cols-3">
              {calendarMonths.map((month) => {
                const items = EXAMPLE_OPPORTUNITIES.filter((o) => o.calendarMonth === month);
                return (
                  <div
                    key={month}
                    className="rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/40 p-3.5"
                  >
                    <h3 className="border-b border-[var(--pv-border)] pb-2 text-xs font-bold text-[var(--pv-text)]">
                      {month}
                    </h3>
                    <ul className="mt-2.5 space-y-2.5">
                      {items.map((item) => {
                        const rem = Boolean(opportunityReminders[item.id]);
                        const st = opportunityStatuses[item.id] ?? item.defaultStatus;
                        return (
                          <li
                            key={item.id}
                            className="rounded-[var(--pv-radius-sm)] border border-[var(--pv-border)] bg-[var(--pv-surface)] p-2.5 text-xs"
                          >
                            <div className="flex items-center justify-between gap-1">
                              <span className="font-semibold text-[var(--pv-text)]">{item.category}</span>
                              <PreviewBadge tone="accent">{st}</PreviewBadge>
                            </div>
                            <p className="mt-1 font-medium text-[var(--pv-text)]">{item.title}</p>
                            <p className="mt-0.5 text-[11px] text-[var(--pv-text-muted)]">{item.deadlineLabel}</p>
                            <button
                              type="button"
                              onClick={() => toggleOpportunityReminder(item.id)}
                              className="mt-2 text-[11px] font-semibold text-[var(--pv-accent)] hover:underline"
                            >
                              {rem ? "Deadline reminder enabled (Click to mute)" : "+ Set example reminder"}
                            </button>
                          </li>
                        );
                      })}
                    </ul>
                  </div>
                );
              })}
            </div>
          </PreviewCard>
        </div>
      )}

      {/* Approval-Required Apply Modal */}
      <PreviewDialog
        open={Boolean(applyTarget)}
        title="Approval Required: Confirm Application Action"
        onClose={() => setApplyTarget(null)}
      >
        {applyTarget && (
          <div className="space-y-3 text-xs">
            <div className="rounded-[var(--pv-radius-md)] border border-[var(--pv-warning-border)] bg-[var(--pv-warning-soft)] p-3 text-[var(--pv-warning)]">
              <strong>Explicit Approval Guardrail:</strong> PrepAI never submits external applications automatically.
              Nothing is sent externally in this Concept Preview.
            </div>
            <p className="text-[var(--pv-text)]">
              Opportunity: <strong>{applyTarget.title}</strong> ({applyTarget.organization})
            </p>
            <p className="text-[var(--pv-text-muted)]">
              Confirming below marks this example tracker item as <strong>Applied</strong> in memory only, or use the
              official hub link to view real opportunities.
            </p>
            <div className="flex flex-wrap justify-end gap-2 pt-2">
              <PreviewButton variant="secondary" size="sm" onClick={() => setApplyTarget(null)}>
                Cancel
              </PreviewButton>
              <PreviewButton
                size="sm"
                onClick={() => {
                  setOpportunityStatus(applyTarget.id, "Applied");
                  notify(`Explicit approval logged — marked "${applyTarget.title}" as Applied (in memory).`, "success");
                  setApplyTarget(null);
                }}
              >
                Confirm &amp; Mark Applied
              </PreviewButton>
            </div>
          </div>
        )}
      </PreviewDialog>
    </div>
  );
}
