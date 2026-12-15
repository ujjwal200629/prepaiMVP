import Link from "next/link";
import { Chip, GlassCard, SectionHeader } from "@/preview/components/ui";
import { STUDENT_NAV_ITEMS, WORKING_APP_LINKS_FOR_INDEX } from "@/preview/data/navigation";

export default function PrivatePreviewIndexPage() {
  return (
    <div>
      <SectionHeader
        title="Founder Directory — Working App vs. Student Preview"
        purpose="Unlisted route kept solely for jumping cleanly between implemented Phase 1–2 endpoints and the student-only frontend prototype."
      />

      <GlassCard title="Working today (Phase 1–2 PostgreSQL + FastAPI)" className="mb-6">
        <div className="grid gap-3 sm:grid-cols-2">
          {WORKING_APP_LINKS_FOR_INDEX.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="rounded-[var(--pv-radius-inner)] border border-[var(--pv-success-border)] bg-[var(--pv-success-soft)] p-4 transition hover:opacity-90"
            >
              <div className="flex items-center justify-between gap-2">
                <h3 className="text-sm font-bold text-[var(--pv-text)]">{item.title}</h3>
                <Chip tone="success">Working</Chip>
              </div>
              <p className="mt-1 text-xs text-[var(--pv-text-muted)]">{item.detail}</p>
            </Link>
          ))}
        </div>
      </GlassCard>

      <GlassCard title="Student Prototype Routes (Nandini Dwivedi · Data Analyst)">
        <div className="grid gap-3 sm:grid-cols-3">
          {STUDENT_NAV_ITEMS.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] p-4 transition hover:border-[var(--pv-accent-border)]"
            >
              <p className="text-sm font-semibold text-[var(--pv-text)]">{item.label}</p>
              <p className="mt-1 text-xs text-[var(--pv-accent)]">Open {item.href} →</p>
            </Link>
          ))}
        </div>
      </GlassCard>
    </div>
  );
}
