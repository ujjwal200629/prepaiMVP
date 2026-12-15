"use client";

import { useState } from "react";
import { IconSpark } from "@/preview/components/Icons";
import { PageHeader, PreviewBadge, PreviewButton, PreviewCard } from "@/preview/components/ui";
import { AGENT_ACTIVITY_LOG, MENTOR_PRESETS } from "@/preview/data/ecosystem";

interface ChatTurn {
  id: string;
  question: string;
  response: string;
  sources: string[];
}

export default function PreviewMentorPage() {
  const first = MENTOR_PRESETS[0];
  const [thread, setThread] = useState<ChatTurn[]>([
    {
      id: first.id,
      question: first.chipLabel,
      response: first.response,
      sources: first.groundedSources,
    },
  ]);

  function askPreset(presetId: string) {
    const found = MENTOR_PRESETS.find((p) => p.id === presetId);
    if (!found) return;
    setThread((prev) => [
      ...prev,
      {
        id: `${found.id}-${prev.length}`,
        question: found.chipLabel,
        response: found.response,
        sources: found.groundedSources,
      },
    ]);
  }

  return (
    <div>
      <PageHeader
        eyebrow="Concept Screen 9 · Career Mentor & Agent Activity Centre"
        title="Grounded Career Mentor & Transparent Agent Audit Feed"
        purpose="Pre-written example Q&A grounded in Asha's records, paired with a plain-language log of what each of the six agent workflows did, recommended, and gated behind human approval."
      />

      <div className="grid gap-6 lg:grid-cols-5">
        {/* Mentor Chat Panel (2 cols) */}
        <PreviewCard
          title="Career Mentor (Example Q&A)"
          subtitle="Click a prompt chip to append a pre-written grounded example response"
          action={<IconSpark className="h-4 w-4 text-[var(--pv-accent)]" />}
          className="lg:col-span-2"
        >
          <div className="flex flex-wrap gap-1.5">
            {MENTOR_PRESETS.map((preset) => (
              <PreviewButton
                key={preset.id}
                size="sm"
                variant="secondary"
                onClick={() => askPreset(preset.id)}
              >
                {preset.chipLabel}
              </PreviewButton>
            ))}
          </div>

          <div className="mt-4 space-y-3" aria-live="polite">
            {thread.map((turn) => (
              <div
                key={turn.id}
                className="rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/40 p-3 text-xs"
              >
                <p className="font-bold text-[var(--pv-accent)]">Asha asked: {turn.question}</p>
                <div className="mt-2 rounded bg-[var(--pv-surface)] p-2.5">
                  <div className="mb-1 flex items-center justify-between">
                    <span className="text-[11px] font-semibold text-[var(--pv-text-subtle)]">Mentor Note</span>
                    <PreviewBadge tone="warning">example response</PreviewBadge>
                  </div>
                  <p className="leading-relaxed text-[var(--pv-text)]">{turn.response}</p>
                  <p className="mt-2 text-[11px] text-[var(--pv-text-subtle)]">
                    Cited records: {turn.sources.join(" · ")}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </PreviewCard>

        {/* Agent Activity Centre (3 cols) */}
        <PreviewCard
          title="Agent Activity Centre (All 6 Workflows)"
          subtitle="Plain-language audit trail: action, source, recommendation, approval gate, and failure handling"
          action={<PreviewBadge tone="info">Single Orchestrated Log (Example)</PreviewBadge>}
          className="lg:col-span-3"
        >
          <div className="space-y-3">
            {AGENT_ACTIVITY_LOG.map((entry) => (
              <article
                key={entry.id}
                className="rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/35 p-3.5 text-xs"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="font-bold text-[var(--pv-text)]">{entry.agent}</h3>
                  <PreviewBadge tone={entry.needsApproval.includes("REQUIRED") ? "warning" : "neutral"}>
                    {entry.needsApproval}
                  </PreviewBadge>
                </div>
                <dl className="mt-2 grid gap-1.5 sm:grid-cols-2">
                  <div>
                    <dt className="font-semibold text-[var(--pv-text)]">What it did:</dt>
                    <dd className="text-[var(--pv-text-muted)]">{entry.didWhat}</dd>
                  </div>
                  <div>
                    <dt className="font-semibold text-[var(--pv-text)]">Source used:</dt>
                    <dd className="text-[var(--pv-text-muted)]">{entry.sourceUsed}</dd>
                  </div>
                  <div>
                    <dt className="font-semibold text-[var(--pv-text)]">Recommends:</dt>
                    <dd className="text-[var(--pv-text-muted)]">{entry.recommends}</dd>
                  </div>
                  <div>
                    <dt className="font-semibold text-[var(--pv-danger)]">Failure / fallback:</dt>
                    <dd className="text-[var(--pv-text-muted)]">{entry.failureOrFallback}</dd>
                  </div>
                </dl>
              </article>
            ))}
          </div>
        </PreviewCard>
      </div>
    </div>
  );
}
