"use client";

import { useState } from "react";
import { IconSpark } from "@/preview/components/Icons";
import { PageHeader, PreviewBadge, PreviewButton, PreviewCard, TabList } from "@/preview/components/ui";
import { NOTE_TOPICS } from "@/preview/data/learning";

type NoteTab = "detailed" | "revision" | "map";

export default function PreviewNotesPage() {
  const note = NOTE_TOPICS[0];
  const [activeTab, setActiveTab] = useState<NoteTab>("detailed");
  const [selectedChip, setSelectedChip] = useState<"Explain simpler" | "Real-world example" | "Interview answer">(
    "Explain simpler",
  );

  const activeTutorPreset =
    note.tutorPresets.find((preset) => preset.chip === selectedChip) ?? note.tutorPresets[0];

  return (
    <div>
      <PageHeader
        eyebrow="Concept Screen 3 · Agent 2 (Knowledge Synthesis)"
        title={note.title}
        purpose="Structured revision notes with a worked SQL example, a one-page cheat sheet, an inline prerequisite concept map, and pre-written Tutor example responses."
        actions={<PreviewBadge tone="info">Pillar: {note.pillar}</PreviewBadge>}
      />

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Note Viewer (2 columns) */}
        <div className="lg:col-span-2">
          <PreviewCard>
            <TabList
              ariaLabel="Note viewer tabs"
              active={activeTab}
              onChange={setActiveTab}
              tabs={[
                { id: "detailed", label: "Detailed notes" },
                { id: "revision", label: "One-page revision sheet" },
                { id: "map", label: "Concept map" },
              ]}
            />

            {activeTab === "detailed" && (
              <div className="mt-4 space-y-5">
                <div>
                  <h3 className="text-sm font-bold text-[var(--pv-text)]">Core Definitions</h3>
                  <dl className="mt-2 grid gap-2 sm:grid-cols-3">
                    {note.definitions.map((d) => (
                      <div
                        key={d.term}
                        className="rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/50 p-3"
                      >
                        <dt className="text-xs font-bold text-[var(--pv-accent)]">{d.term}</dt>
                        <dd className="mt-1 text-xs leading-relaxed text-[var(--pv-text-muted)]">{d.text}</dd>
                      </div>
                    ))}
                  </dl>
                </div>

                <div>
                  <h3 className="text-sm font-bold text-[var(--pv-text)]">Syntax Pattern</h3>
                  <pre className="preview-mono mt-2 overflow-x-auto rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-slate-950 p-3 text-xs text-slate-100">
                    {note.syntax}
                  </pre>
                </div>

                <div>
                  <h3 className="text-sm font-bold text-[var(--pv-text)]">Worked SQL Example</h3>
                  <p className="mt-1 text-xs text-[var(--pv-text-muted)]">{note.workedExample.scenario}</p>
                  <pre className="preview-mono mt-2 overflow-x-auto rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-slate-950 p-3 text-xs text-slate-100">
                    {note.workedExample.query}
                  </pre>
                  <div className="mt-2 overflow-x-auto rounded-[var(--pv-radius-md)] border border-[var(--pv-border)]">
                    <table className="w-full border-collapse text-left text-xs">
                      <thead className="bg-[var(--pv-surface-2)]">
                        <tr>
                          {note.workedExample.outputColumns.map((col) => (
                            <th key={col} className="px-3 py-1.5 font-semibold text-[var(--pv-text)]">
                              {col}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[var(--pv-border)]">
                        {note.workedExample.outputRows.map((row, idx) => (
                          <tr key={idx}>
                            {row.map((cell, cIdx) => (
                              <td key={cIdx} className="preview-mono px-3 py-1.5 text-[var(--pv-text-muted)]">
                                {cell}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  <p className="mt-2 text-xs text-[var(--pv-text-muted)]">{note.workedExample.takeaway}</p>
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="rounded-[var(--pv-radius-md)] border border-[var(--pv-danger-border)] bg-[var(--pv-danger-soft)]/40 p-3">
                    <h4 className="text-xs font-bold text-[var(--pv-danger)]">Common Mistakes</h4>
                    <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs text-[var(--pv-text)]">
                      {note.commonMistakes.map((m) => (
                        <li key={m}>{m}</li>
                      ))}
                    </ul>
                  </div>
                  <div className="rounded-[var(--pv-radius-md)] border border-[var(--pv-success-border)] bg-[var(--pv-success-soft)]/40 p-3">
                    <h4 className="text-xs font-bold text-[var(--pv-success)]">Interview Points</h4>
                    <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs text-[var(--pv-text)]">
                      {note.interviewPoints.map((pt) => (
                        <li key={pt}>{pt}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>
            )}

            {activeTab === "revision" && (
              <div className="mt-4 space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <h3 className="text-sm font-bold text-[var(--pv-text)]">One-Page SQL Join Cheat Sheet</h3>
                  <PreviewBadge tone="neutral">Compact Reference</PreviewBadge>
                </div>
                <div className="divide-y divide-[var(--pv-border)] rounded-[var(--pv-radius-md)] border border-[var(--pv-border)]">
                  {note.revisionSheet.map((row) => (
                    <div key={row.rule} className="grid gap-1 p-3 sm:grid-cols-2">
                      <span className="text-xs font-bold text-[var(--pv-text)]">{row.rule}</span>
                      <span className="text-xs text-[var(--pv-text-muted)]">{row.whenToUse}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {activeTab === "map" && (
              <div className="mt-4">
                <h3 className="text-sm font-bold text-[var(--pv-text)]">SQL Prerequisite Concept Map</h3>
                <p className="mt-1 text-xs text-[var(--pv-text-muted)]">
                  Inline vector prerequisite graph showing why NULL handling unlocks safe LEFT / Anti-Joins.
                </p>
                <div className="mt-3 overflow-x-auto rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/50 p-4">
                  <svg viewBox="0 0 680 210" className="h-auto w-full min-w-[460px]" role="img" aria-label="SQL prerequisite diagram">
                    <defs>
                      <marker id="pv-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                        <path d="M 0 1 L 10 5 L 0 9 z" fill="currentColor" className="text-indigo-500" />
                      </marker>
                    </defs>
                    <g stroke="currentColor" strokeWidth="1.8" className="text-indigo-500" markerEnd="url(#pv-arrow)">
                      <line x1="145" y1="55" x2="215" y2="55" />
                      <line x1="355" y1="55" x2="425" y2="55" />
                      <line x1="495" y1="80" x2="495" y2="125" />
                      <line x1="285" y1="80" x2="285" y2="125" />
                    </g>

                    {[
                      { x: 20, y: 30, label: "1. SELECT & WHERE", sub: "Row filtering" },
                      { x: 220, y: 30, label: "2. NULL & IS NULL", sub: "3-valued logic" },
                      { x: 430, y: 30, label: "3. INNER & LEFT JOIN", sub: "Unmatched NULL rows" },
                      { x: 220, y: 130, label: "4a. GROUP BY / HAVING", sub: "Safe pre-join agg" },
                      { x: 430, y: 130, label: "4b. Anti-Join & Windows", sub: "Production queries" },
                    ].map((node) => (
                      <g key={node.label} transform={`translate(${node.x}, ${node.y})`}>
                        <rect width="140" height="50" rx="8" fill="var(--pv-surface)" stroke="var(--pv-accent)" strokeWidth="1.5" />
                        <text x="10" y="21" fontSize="11" fontWeight="700" fill="var(--pv-text)">
                          {node.label}
                        </text>
                        <text x="10" y="38" fontSize="10" fill="var(--pv-text-muted)">
                          {node.sub}
                        </text>
                      </g>
                    ))}
                  </svg>
                </div>
              </div>
            )}
          </PreviewCard>
        </div>

        {/* Tutor Side Panel */}
        <aside aria-label="Revision tutor example side panel">
          <PreviewCard
            title="Concept Tutor Panel"
            subtitle="Pre-written example responses for quick revision"
            action={<IconSpark className="h-4 w-4 text-[var(--pv-accent)]" />}
          >
            <div className="flex flex-wrap gap-1.5">
              {note.tutorPresets.map((preset) => {
                const active = preset.chip === selectedChip;
                return (
                  <PreviewButton
                    key={preset.chip}
                    size="sm"
                    variant={active ? "primary" : "secondary"}
                    onClick={() => setSelectedChip(preset.chip)}
                    aria-pressed={active}
                  >
                    {preset.chip}
                  </PreviewButton>
                );
              })}
            </div>

            <div className="mt-4 rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/60 p-3.5">
              <div className="mb-1.5 flex items-center justify-between gap-2">
                <span className="text-[11px] font-bold text-[var(--pv-text)]">{activeTutorPreset.chip}</span>
                <PreviewBadge tone="warning">example response</PreviewBadge>
              </div>
              <p className="text-xs leading-relaxed text-[var(--pv-text)]">{activeTutorPreset.response}</p>
            </div>
          </PreviewCard>
        </aside>
      </div>
    </div>
  );
}
