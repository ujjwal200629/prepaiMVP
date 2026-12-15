"use client";

import { useState } from "react";
import { IconCalendar, IconExternal } from "@/preview/components/Icons";
import {
  Chip,
  GlassCard,
  PreviewButton,
  SectionHeader,
  Sheet,
  Tabs,
} from "@/preview/components/ui";
import {
  DEADLINE_CALENDAR_STRIP,
  OPPORTUNITY_ITEMS,
  OPPORTUNITY_TABS,
  type OpportunityCardItem,
  type OpportunityTab,
  PIPELINE_STAGES,
} from "@/preview/data/opportunities";
import { type PipelineStage, usePreviewState } from "@/preview/state/PreviewStateContext";

export default function PreviewOpportunitiesPage() {
  const { opportunityPipeline, setOpportunityStage, showToast } = usePreviewState();
  const [activeTab, setActiveTab] = useState<OpportunityTab>("Internships");
  const [applyTarget, setApplyTarget] = useState<OpportunityCardItem | null>(null);

  const visibleItems = OPPORTUNITY_ITEMS.filter((item) => item.tab === activeTab);

  return (
    <div>
      <SectionHeader
        title="Opportunities"
        purpose="Matched to your profile across scholarships, internships, jobs, competitions, open source, research, and events — with explicit submission control."
      />

      {/* Deadline Calendar Strip */}
      <GlassCard
        title="Upcoming deadlines"
        action={<IconCalendar className="h-4 w-4 text-[var(--pv-accent)]" />}
        className="mb-6"
      >
        <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
          {DEADLINE_CALENDAR_STRIP.map((entry) => (
            <button
              key={entry.id}
              type="button"
              onClick={() => setActiveTab(entry.tab)}
              className={`rounded-[var(--pv-radius-inner)] border p-3 text-left transition duration-200 ${
                activeTab === entry.tab
                  ? "border-[var(--pv-accent-border)] bg-[var(--pv-accent-soft)]"
                  : "border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] hover:border-[var(--pv-accent-border)]"
              }`}
            >
              <span className="pv-tabular text-[11px] font-bold text-[var(--pv-accent)]">{entry.dateLabel}</span>
              <p className="mt-1 line-clamp-2 text-xs font-semibold text-[var(--pv-text)]">{entry.title}</p>
            </button>
          ))}
        </div>
      </GlassCard>

      {/* 7 Segmented Category Tabs */}
      <div className="mb-6">
        <Tabs
          ariaLabel="Opportunity categories"
          active={activeTab}
          onChange={setActiveTab}
          items={OPPORTUNITY_TABS.map((t) => ({ id: t, label: t }))}
        />
      </div>

      {/* Cards Grid (2-3 per tab) */}
      <div className="grid gap-6 lg:grid-cols-2">
        {visibleItems.map((opp) => {
          const currentStage = opportunityPipeline[opp.id] ?? null;

          return (
            <GlassCard
              key={opp.id}
              title={opp.title}
              subtitle={`${opp.organization} · Deadline: ${opp.deadline}`}
              action={currentStage ? <Chip tone="accent">{currentStage}</Chip> : undefined}
              interactive
            >
              <p className="mb-3 text-xs font-medium text-[var(--pv-text-muted)]">{opp.fundingNote}</p>

              {/* Eligibility Checklist (Met / To improve) */}
              <div className="rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] p-3.5">
                <p className="text-[11px] font-bold uppercase tracking-wider text-[var(--pv-text-subtle)]">
                  Eligibility checklist
                </p>
                <ul className="mt-2 space-y-1.5 text-xs">
                  {opp.eligibility.map((e) => (
                    <li key={e.label} className="flex items-center justify-between gap-2">
                      <span className="text-[var(--pv-text)]">{e.label}</span>
                      <Chip tone={e.met ? "success" : "warning"}>{e.met ? "Met" : "To improve"}</Chip>
                    </li>
                  ))}
                </ul>
              </div>

              {/* Why you match + Prepare */}
              <div className="mt-3 space-y-2 text-xs">
                <p className="leading-relaxed text-[var(--pv-text-muted)]">
                  <strong className="text-[var(--pv-text)]">Why you match:</strong> {opp.whyYouMatch}
                </p>
                <div>
                  <strong className="text-[var(--pv-text)]">Prepare:</strong>
                  <ul className="mt-1 list-disc space-y-0.5 pl-4 text-[var(--pv-text-muted)]">
                    {opp.prepareSteps.map((step) => (
                      <li key={step}>{step}</li>
                    ))}
                  </ul>
                </div>
              </div>

              {/* Pipeline & Actions */}
              <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-[var(--pv-glass-outer-ring)] pt-3.5">
                <div className="flex flex-wrap items-center gap-2">
                  <PreviewButton
                    size="sm"
                    variant={currentStage ? "secondary" : "ghost"}
                    onClick={() => setOpportunityStage(opp.id, currentStage ? null : "Saved")}
                  >
                    {currentStage ? "Saved" : "Save"}
                  </PreviewButton>

                  <select
                    aria-label={`Pipeline status for ${opp.title}`}
                    value={currentStage ?? ""}
                    onChange={(e) =>
                      setOpportunityStage(opp.id, (e.target.value || null) as PipelineStage | null)
                    }
                    className="rounded-[10px] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] px-2.5 py-1.5 text-xs font-medium text-[var(--pv-text)]"
                  >
                    <option value="">Not tracked</option>
                    {PIPELINE_STAGES.map((stage) => (
                      <option key={stage} value={stage}>
                        {stage}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <PreviewButton
                    size="sm"
                    onClick={() => setApplyTarget(opp)}
                    disabled={currentStage === "Applied" || currentStage === "Shortlisted"}
                  >
                    {currentStage === "Applied" ? "Applied" : "Apply"}
                  </PreviewButton>

                  <a
                    href={opp.exploreUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] px-3 py-1.5 text-xs font-semibold text-[var(--pv-accent)] hover:border-[var(--pv-accent-border)]"
                  >
                    <span>Explore real programs</span>
                    <IconExternal className="h-3.5 w-3.5" />
                  </a>
                </div>
              </div>
            </GlassCard>
          );
        })}
      </div>

      {/* Apply Confirmation Sheet */}
      <Sheet
        open={Boolean(applyTarget)}
        title="Confirm application"
        onClose={() => setApplyTarget(null)}
      >
        {applyTarget && (
          <div className="space-y-4 text-xs">
            <div className="rounded-[var(--pv-radius-inner)] border border-[var(--pv-accent-border)] bg-[var(--pv-accent-soft)] p-3.5 font-medium text-[var(--pv-text)]">
              You review and submit; PrepAI never applies for you.
            </div>
            <p className="text-[var(--pv-text-muted)]">
              Role: <strong className="text-[var(--pv-text)]">{applyTarget.title}</strong> ({applyTarget.organization})
            </p>
            <div className="flex flex-wrap justify-end gap-2">
              <PreviewButton size="sm" variant="secondary" onClick={() => setApplyTarget(null)}>
                Cancel
              </PreviewButton>
              <PreviewButton
                size="sm"
                onClick={() => {
                  setOpportunityStage(applyTarget.id, "Applied");
                  showToast("Marked as Applied in your personal tracker.");
                  setApplyTarget(null);
                }}
              >
                Confirm &amp; track Applied
              </PreviewButton>
            </div>
          </div>
        )}
      </Sheet>
    </div>
  );
}
