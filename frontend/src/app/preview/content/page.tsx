"use client";

import { IconExternal } from "@/preview/components/Icons";
import { PageHeader, PreviewBadge, PreviewCard } from "@/preview/components/ui";
import { CONTENT_TOPICS } from "@/preview/data/learning";

export default function PreviewContentPage() {
  return (
    <div>
      <PageHeader
        eyebrow="Concept Screen 2 · Agent 1 (Content Intelligence)"
        title="Curated Data Analyst Learning Path"
        purpose="Resources compared across level, duration, clarity, and recency — every card explains why PrepAI will choose it for Asha's skill gap and opens real external references."
      />

      <div className="space-y-5">
        {CONTENT_TOPICS.map((topic) => (
          <PreviewCard
            key={topic.id}
            title={topic.title}
            subtitle={`Track Pillar: ${topic.pillar}`}
            action={<PreviewBadge tone="accent">PrepAI Recommended Sequence</PreviewBadge>}
          >
            {/* Why this was chosen */}
            <div className="mb-4 rounded-[var(--pv-radius-md)] border border-[var(--pv-info-border)] bg-[var(--pv-info-soft)]/50 p-3 text-xs">
              <p className="font-bold text-[var(--pv-info)]">Why this was chosen for Asha</p>
              <p className="mt-1 leading-relaxed text-[var(--pv-text)]">{topic.whyChosen}</p>
            </div>

            {/* Resource Comparison Grid */}
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-[var(--pv-border)] text-[var(--pv-text-subtle)]">
                    <th className="py-2 pr-3 font-semibold">Resource</th>
                    <th className="py-2 pr-3 font-semibold">Level</th>
                    <th className="py-2 pr-3 font-semibold">Duration (Example)</th>
                    <th className="py-2 pr-3 font-semibold">Clarity (Example)</th>
                    <th className="py-2 pr-3 font-semibold">Recency</th>
                    <th className="py-2 text-right font-semibold">Open Link</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--pv-border)]">
                  {topic.resources.map((res) => (
                    <tr key={res.id}>
                      <td className="py-3 pr-3 align-top">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="font-semibold text-[var(--pv-text)]">{res.title}</span>
                          {res.isPrimaryPick && <PreviewBadge tone="success">Primary Pick</PreviewBadge>}
                        </div>
                        <p className="mt-1 text-[11px] text-[var(--pv-text-muted)]">
                          {res.source} · {res.pickReason}
                        </p>
                      </td>
                      <td className="py-3 pr-3 align-top text-[var(--pv-text-muted)]">{res.level}</td>
                      <td className="py-3 pr-3 align-top text-[var(--pv-text-muted)]">{res.durationExample}</td>
                      <td className="py-3 pr-3 align-top text-[var(--pv-text-muted)]">{res.clarityExample}</td>
                      <td className="py-3 pr-3 align-top text-[var(--pv-text-muted)]">{res.recencyExample}</td>
                      <td className="py-3 text-right align-top">
                        <a
                          href={res.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1 rounded-[var(--pv-radius-md)] border border-[var(--pv-accent)]/40 bg-[var(--pv-accent-soft)] px-2.5 py-1 text-xs font-semibold text-[var(--pv-accent-text)] hover:opacity-90"
                        >
                          <span>Open</span>
                          <IconExternal className="h-3 w-3" />
                        </a>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </PreviewCard>
        ))}
      </div>
    </div>
  );
}
