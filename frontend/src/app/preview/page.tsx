import Link from "next/link";
import { PageHeader, PreviewBadge, PreviewCard } from "@/preview/components/ui";
import { PREVIEW_NAV_ITEMS, WORKING_TODAY_LINKS } from "@/preview/data/navigation";

export default function PreviewIndexPage() {
  const conceptScreens = PREVIEW_NAV_ITEMS.filter((item) => item.href !== "/preview");

  return (
    <div>
      <PageHeader
        eyebrow="Disposable Investor Walkthrough"
        title="PrepAI Product Map: Working Today vs. Concept Preview"
        purpose="Clear separation between what already runs end-to-end against PostgreSQL 16 (Working today) and simulated interactive mockups (Concept) built solely for this walkthrough."
      />

      {/* Explicit Legend */}
      <div className="mb-6 flex flex-wrap items-center gap-3 rounded-[var(--pv-radius-lg)] border border-[var(--pv-border)] bg-[var(--pv-surface)] p-4">
        <span className="text-xs font-bold uppercase tracking-wider text-[var(--pv-text-subtle)]">Legend:</span>
        <PreviewBadge tone="success">Working today — Real FastAPI + PostgreSQL 16 routes</PreviewBadge>
        <PreviewBadge tone="warning">Concept — Simulated in-memory UI preview (not yet built)</PreviewBadge>
      </div>

      {/* Working Today Section */}
      <PreviewCard
        title="Working Today (Live Phase 1–2 MVP)"
        subtitle="Real implemented routes outside /preview. Note: starting these requires local FastAPI + PostgreSQL 16; catalog items carry DRAFT status pending human approval."
        action={<PreviewBadge tone="success">Working today</PreviewBadge>}
        className="mb-6"
      >
        <div className="grid gap-3 sm:grid-cols-2">
          {WORKING_TODAY_LINKS.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="group flex flex-col justify-between rounded-[var(--pv-radius-md)] border border-[var(--pv-success-border)] bg-[var(--pv-success-soft)]/50 p-4 transition hover:border-[var(--pv-success)]"
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <h3 className="text-sm font-bold text-[var(--pv-text)]">{item.title}</h3>
                  <PreviewBadge tone="success">Working today</PreviewBadge>
                </div>
                <p className="mt-1.5 text-xs leading-relaxed text-[var(--pv-text-muted)]">{item.description}</p>
              </div>
              <p className="mt-3 text-xs font-semibold text-[var(--pv-success)] group-hover:underline">
                Open {item.href} →
              </p>
            </Link>
          ))}
        </div>
      </PreviewCard>

      {/* Concept Screens Grid */}
      <PreviewCard
        title="Concept Preview Screens (Asha Verma · Data Analyst)"
        subtitle="Frontend-only interactive concepts covering Agents 1–6, Career Passport, Mentor/Activity log, and University/Admin views."
        action={<PreviewBadge tone="warning">Concept</PreviewBadge>}
      >
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {conceptScreens.map((screen) => (
            <Link
              key={screen.href}
              href={screen.href}
              className="group flex flex-col justify-between rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/40 p-4 transition hover:border-[var(--pv-accent)]"
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <h3 className="text-sm font-bold text-[var(--pv-text)]">{screen.label}</h3>
                  <PreviewBadge tone="warning">Concept</PreviewBadge>
                </div>
                <p className="mt-1 text-[11px] font-medium text-[var(--pv-text-subtle)]">
                  Perspective: {screen.roleGroup} · {screen.tag}
                </p>
              </div>
              <p className="mt-3 text-xs font-semibold text-[var(--pv-accent)] group-hover:underline">
                Open {screen.href} →
              </p>
            </Link>
          ))}
        </div>
      </PreviewCard>
    </div>
  );
}
