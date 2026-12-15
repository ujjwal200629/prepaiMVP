"use client";

import Link from "next/link";
import { IconBuilding } from "@/preview/components/Icons";
import { PageHeader, PreviewBadge, PreviewCard } from "@/preview/components/ui";
import {
  UNIVERSITY_CONCEPT_COHORTS,
  UNIVERSITY_SKILL_DISTRIBUTION_EXAMPLE,
} from "@/preview/data/portals";

export default function PreviewUniversityPage() {
  return (
    <div>
      <PageHeader
        eyebrow="Concept Screen 10 · University Placement View"
        title="Institution Cohort & Employability Intelligence (Concept)"
        purpose="Aggregate-only placement visibility with small-cohort privacy protection (hidden to protect privacy), readiness bands instead of single scores, and project progression."
        actions={
          <Link
            href="/university/dashboard"
            className="inline-flex items-center gap-1.5 rounded-[var(--pv-radius-md)] border border-[var(--pv-success-border)] bg-[var(--pv-success-soft)] px-3 py-1.5 text-xs font-semibold text-[var(--pv-success)]"
          >
            <IconBuilding className="h-3.5 w-3.5" />
            <span>Open Working University Portal →</span>
          </Link>
        }
      />

      {/* Privacy Rule Notice */}
      <div className="mb-6 rounded-[var(--pv-radius-lg)] border border-[var(--pv-info-border)] bg-[var(--pv-info-soft)]/50 p-4 text-xs text-[var(--pv-text)]">
        <strong>Privacy &amp; Fair Evaluation Rules:</strong> Universities view{" "}
        <strong>group summaries only</strong>. Small cohorts (<code className="preview-mono">n &lt; 5</code>) and
        complementary cells are marked <strong>hidden to protect privacy</strong> so individual students cannot be
        deduced by subtraction. Readiness is displayed as <strong>bands</strong>, never a single numeric percentage.
      </div>

      {/* Cohort Overview & Project Progress */}
      <PreviewCard
        title="Cohort Overview, Placement-Readiness Bands & Project Progress"
        subtitle="Example department-level distribution across batches (illustrative only)"
        action={<PreviewBadge tone="warning">No Single Readiness Score</PreviewBadge>}
        className="mb-6"
      >
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[var(--pv-border)] text-[var(--pv-text-subtle)]">
                <th className="py-2 pr-3 font-semibold">Cohort Group</th>
                <th className="py-2 pr-3 font-semibold">Diagnostic Participation (Example)</th>
                <th className="py-2 pr-3 font-semibold">Placement-Readiness Bands (Example)</th>
                <th className="py-2 font-semibold">Monthly Project Progress (Example)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--pv-border)]">
              {UNIVERSITY_CONCEPT_COHORTS.map((row) => (
                <tr key={row.cohortName}>
                  <td className="py-3 pr-3 font-semibold text-[var(--pv-text)]">{row.cohortName}</td>
                  <td className="py-3 pr-3">
                    {row.suppressed ? (
                      <PreviewBadge tone="warning">hidden to protect privacy</PreviewBadge>
                    ) : (
                      <span className="text-[var(--pv-text)]">{row.diagnosticStartedLabel}</span>
                    )}
                  </td>
                  <td className="py-3 pr-3">
                    {row.suppressed ? (
                      <span className="text-[var(--pv-warning)] font-semibold">hidden to protect privacy</span>
                    ) : (
                      <span className="text-[var(--pv-text-muted)]">{row.readinessBandExample}</span>
                    )}
                  </td>
                  <td className="py-3">
                    {row.suppressed ? (
                      <span className="text-[var(--pv-warning)] font-semibold">hidden to protect privacy</span>
                    ) : (
                      <span className="text-[var(--pv-text-muted)]">{row.projectProgressExample}</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </PreviewCard>

      {/* Skill Distribution Across Pillars */}
      <PreviewCard
        title="Cohort Skill Band Distribution (Illustrative Visual Proportions)"
        subtitle="Visual band share across Data Analyst pillars — strictly example proportions, not live institutional metrics"
        action={<PreviewBadge tone="info">Example Distribution</PreviewBadge>}
      >
        <div className="space-y-4">
          {UNIVERSITY_SKILL_DISTRIBUTION_EXAMPLE.map((item) => (
            <div key={item.pillar} className="text-xs">
              <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
                <span className="font-bold text-[var(--pv-text)]">{item.pillar}</span>
                <span className="text-[11px] text-[var(--pv-text-muted)]">
                  Foundation · Developing · Verified Target (Illustrative balance)
                </span>
              </div>
              <div className="flex h-3.5 w-full overflow-hidden rounded-full bg-[var(--pv-surface-2)]">
                <div
                  className="bg-amber-500/80"
                  style={{ width: `${item.needsFoundationExample}%` }}
                  title="Needs foundation (illustrative)"
                />
                <div
                  className="bg-indigo-500/80"
                  style={{ width: `${item.developingExample}%` }}
                  title="Developing (illustrative)"
                />
                <div
                  className="bg-emerald-600/85"
                  style={{ width: `${item.verifiedExample}%` }}
                  title="Verified target (illustrative)"
                />
              </div>
            </div>
          ))}
        </div>
      </PreviewCard>
    </div>
  );
}
