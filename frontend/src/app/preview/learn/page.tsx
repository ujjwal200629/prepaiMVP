"use client";

import { useState } from "react";
import { IconExternal } from "@/preview/components/Icons";
import { Chip, GlassCard, PreviewButton, SectionHeader, Stepper, Tabs } from "@/preview/components/ui";
import { LEARN_PILLARS, type LearnPillarId } from "@/preview/data/learnPractice";

export default function PreviewLearnPage() {
  const [selectedPillar, setSelectedPillar] = useState<LearnPillarId>("sql");
  const [noteTab, setNoteTab] = useState<"detailed" | "revision" | "map">("detailed");
  const [askIdx, setAskIdx] = useState(0);

  const pillar = LEARN_PILLARS.find((p) => p.id === selectedPillar) ?? LEARN_PILLARS[1];
  const activeAsk = pillar.inlineAskChips[askIdx] ?? pillar.inlineAskChips[0];

  return (
    <div>
      <SectionHeader
        title="Learn"
        purpose="A stepped Data Analyst roadmap — Excel, SQL, Python, and Power BI — with vetted search tutorials, revision notes, and visual concept maps."
      />

      {/* Stepped Data Analyst Roadmap */}
      <GlassCard title="Data Analyst Roadmap" subtitle="Select any pillar below to switch notes and resources" className="mb-6">
        <Stepper
          steps={LEARN_PILLARS.map((p) => ({
            title: p.name,
            detail: p.stepDetail,
            state: p.stepState,
          }))}
        />
        <div className="mt-4">
          <Tabs
            ariaLabel="Select Data Analyst learning pillar"
            active={selectedPillar}
            onChange={(id) => {
              setSelectedPillar(id);
              setAskIdx(0);
            }}
            items={LEARN_PILLARS.map((p) => ({ id: p.id, label: p.name }))}
          />
        </div>
      </GlassCard>

      {/* Recommended Resources */}
      <GlassCard
        title={`Recommended ${pillar.name} Resources`}
        subtitle="Matched to your profile — every link opens a real tutorial search or official guide"
        className="mb-6"
      >
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {pillar.resources.map((res) => (
            <article
              key={res.id}
              className="flex flex-col justify-between rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] p-4"
            >
              <div>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <Chip tone="accent">{res.level}</Chip>
                  <span className="pv-tabular text-xs font-medium text-[var(--pv-text-subtle)]">{res.duration}</span>
                </div>
                <h3 className="mt-2.5 text-sm font-semibold text-[var(--pv-text)]">{res.title}</h3>
                <p className="mt-1.5 text-xs leading-relaxed text-[var(--pv-text-muted)]">
                  <strong className="text-[var(--pv-text)]">Why this for you:</strong> {res.whyForYou}
                </p>
              </div>
              <a
                href={res.url}
                target="_blank"
                rel="noopener noreferrer"
                className="mt-4 inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--pv-accent)] hover:underline"
              >
                <span>Open on {res.source}</span>
                <IconExternal className="h-3.5 w-3.5" />
              </a>
            </article>
          ))}
        </div>
      </GlassCard>

      {/* Notes Viewer + Inline Ask Helper */}
      <div className="grid gap-6 lg:grid-cols-3">
        <GlassCard title={pillar.noteSummary.title} className="lg:col-span-2">
          <Tabs
            ariaLabel="Notes viewer tabs"
            active={noteTab}
            onChange={setNoteTab}
            items={[
              { id: "detailed", label: "Detailed" },
              { id: "revision", label: "Quick revision" },
              { id: "map", label: "Concept map" },
            ]}
          />

          {noteTab === "detailed" && (
            <div className="mt-5 space-y-4">
              <div className="grid gap-3 sm:grid-cols-2">
                {pillar.noteSummary.definitions.map((d) => (
                  <div
                    key={d.term}
                    className="rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] p-3.5"
                  >
                    <p className="text-xs font-bold text-[var(--pv-accent)]">{d.term}</p>
                    <p className="mt-1 text-xs leading-relaxed text-[var(--pv-text-muted)]">{d.text}</p>
                  </div>
                ))}
              </div>

              <div>
                <p className="text-xs font-semibold text-[var(--pv-text)]">Syntax Pattern</p>
                <pre className="pv-mono mt-1.5 overflow-x-auto rounded-[var(--pv-radius-inner)] bg-slate-950 p-3.5 text-xs text-slate-100">
                  {pillar.noteSummary.syntax}
                </pre>
              </div>

              <div>
                <p className="text-xs font-semibold text-[var(--pv-text)]">{pillar.noteSummary.workedPrompt}</p>
                <div className="mt-2 overflow-x-auto rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)]">
                  <table className="w-full border-collapse text-left text-xs">
                    <thead className="bg-[var(--pv-surface-subtle)]">
                      <tr>
                        {pillar.noteSummary.workedColumns.map((col) => (
                          <th key={col} className="px-3 py-2 font-semibold text-[var(--pv-text)]">
                            {col}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[var(--pv-glass-outer-ring)]">
                      {pillar.noteSummary.workedRows.map((row, idx) => (
                        <tr key={idx}>
                          {row.map((cell, ci) => (
                            <td key={ci} className="pv-mono px-3 py-2 text-[var(--pv-text-muted)]">
                              {cell}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              <div className="rounded-[var(--pv-radius-inner)] border border-[var(--pv-warning-border)] bg-[var(--pv-warning-soft)] p-3.5">
                <p className="text-xs font-bold text-[var(--pv-warning)]">Watch out for</p>
                <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs text-[var(--pv-text)]">
                  {pillar.noteSummary.mistakes.map((m) => (
                    <li key={m}>{m}</li>
                  ))}
                </ul>
              </div>
            </div>
          )}

          {noteTab === "revision" && (
            <div className="mt-5 space-y-2.5">
              {pillar.noteSummary.quickRevision.map((item) => (
                <div
                  key={item.rule}
                  className="rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] p-3.5"
                >
                  <p className="text-xs font-bold text-[var(--pv-text)]">{item.rule}</p>
                  <p className="mt-1 text-xs text-[var(--pv-text-muted)]">{item.detail}</p>
                </div>
              ))}
            </div>
          )}

          {noteTab === "map" && (
            <div className="mt-5 overflow-x-auto rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] p-4">
              <svg viewBox="0 0 640 190" className="h-auto w-full min-w-[440px]" role="img" aria-label="Prerequisite concept map">
                <defs>
                  <marker id="pv-learn-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                    <path d="M 0 1 L 10 5 L 0 9 z" fill="currentColor" className="text-indigo-500" />
                  </marker>
                </defs>
                <g stroke="currentColor" strokeWidth="1.8" className="text-indigo-500" markerEnd="url(#pv-learn-arrow)">
                  <line x1="145" y1="48" x2="220" y2="48" />
                  <line x1="365" y1="48" x2="440" y2="48" />
                  <line x1="292" y1="74" x2="292" y2="118" />
                  <line x1="512" y1="74" x2="512" y2="118" />
                </g>
                {[
                  { x: 15, y: 24, t: "Excel Hygiene", s: "Clean types & keys" },
                  { x: 225, y: 24, t: "SQL Joins & NULLs", s: "Grain & predicates" },
                  { x: 445, y: 24, t: "Window Functions", s: "Rank without collapse" },
                  { x: 225, y: 122, t: "Python & pandas", s: "Repeatable checks" },
                  { x: 445, y: 122, t: "Power BI Dashboards", s: "Executive KPIs" },
                ].map((n) => (
                  <g key={n.t} transform={`translate(${n.x}, ${n.y})`}>
                    <rect width="140" height="48" rx="12" fill="var(--pv-surface-solid)" stroke="var(--pv-accent)" strokeWidth="1.4" />
                    <text x="12" y="21" fontSize="11" fontWeight="700" fill="var(--pv-text)">
                      {n.t}
                    </text>
                    <text x="12" y="37" fontSize="10" fill="var(--pv-text-muted)">
                      {n.s}
                    </text>
                  </g>
                ))}
              </svg>
            </div>
          )}
        </GlassCard>

        {/* Inline Ask Helper */}
        <GlassCard title="Ask about this topic" subtitle="Scripted quick answers for your track">
          <div className="flex flex-wrap gap-1.5">
            {pillar.inlineAskChips.map((chip, idx) => (
              <PreviewButton
                key={chip.id}
                size="sm"
                variant={askIdx === idx ? "primary" : "secondary"}
                aria-pressed={askIdx === idx}
                onClick={() => setAskIdx(idx)}
              >
                {chip.question}
              </PreviewButton>
            ))}
          </div>

          <div className="mt-4 rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] p-4">
            <p className="text-[11px] font-semibold text-[var(--pv-accent)]">{activeAsk.question}</p>
            <p className="mt-1.5 text-xs leading-relaxed text-[var(--pv-text)]">{activeAsk.answer}</p>
          </div>
        </GlassCard>
      </div>
    </div>
  );
}
