"use client";

import { Chip, GlassCard, PreviewButton, SectionHeader } from "@/preview/components/ui";
import { STUDENT_PROFILE } from "@/preview/data/navigation";
import { PASSPORT_SKILL_GROUPS } from "@/preview/data/projectsPassportAsk";
import { usePreviewState } from "@/preview/state/PreviewStateContext";

export default function PreviewPassportPage() {
  const { passportPrefs, setPassportPrefs, showToast } = usePreviewState();

  return (
    <div>
      <SectionHeader
        title="Career Passport"
        purpose={`${STUDENT_PROFILE.name} · ${STUDENT_PROFILE.track} · ${STUDENT_PROFILE.degree} · ${STUDENT_PROFILE.universityPlain}`}
      />

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Skills by Evidence Level + Projects & Interview Highlights */}
        <div className="space-y-6 lg:col-span-2">
          {PASSPORT_SKILL_GROUPS.map((group) => (
            <GlassCard key={group.level} title={group.level} subtitle={group.description}>
              <div className="space-y-3">
                {group.items.map((skill) => (
                  <div
                    key={skill.name}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] p-3.5"
                  >
                    <div className="min-w-0">
                      <p className="text-sm font-semibold text-[var(--pv-text)]">{skill.name}</p>
                      <p className="mt-0.5 text-xs text-[var(--pv-text-muted)]">{skill.sourceNote}</p>
                    </div>
                    <div className="flex items-center gap-1.5" aria-label={`${skill.name}: ${skill.level}`}>
                      {[1, 2, 3, 4].map((dot) => (
                        <span
                          key={dot}
                          className={`h-2 w-5 rounded-full ${
                            dot <= skill.units
                              ? "bg-[var(--pv-accent)]"
                              : "border border-[var(--pv-glass-outer-ring)] bg-transparent"
                          }`}
                        />
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </GlassCard>
          ))}

          <div className="grid gap-6 sm:grid-cols-2">
            <GlassCard title="Projects" subtitle="Documented deliverables">
              <p className="text-sm font-semibold text-[var(--pv-text)]">Supply Chain Returns &amp; Delivery Analysis</p>
              <p className="mt-1 text-xs leading-relaxed text-[var(--pv-text-muted)]">
                SQL grain normalization and duplicate shipment checks in progress across Week 1–4 milestones.
              </p>
            </GlassCard>

            <GlassCard title="Interview highlights" subtitle="Communication & reasoning checks">
              <p className="text-sm font-semibold text-[var(--pv-text)]">SQL Joins &amp; Schema Defence</p>
              <p className="mt-1 text-xs leading-relaxed text-[var(--pv-text-muted)]">
                Clear explanation of join cardinality and NULL predicate behavior. Speaking pace and accent are never
                scored.
              </p>
            </GlassCard>
          </div>
        </div>

        {/* Sharing Control Panel */}
        <GlassCard title="Sharing controls" subtitle="Only you decide who sees this.">
          <div className="mb-4 rounded-[var(--pv-radius-inner)] border border-[var(--pv-accent-border)] bg-[var(--pv-accent-soft)] p-3 text-xs font-medium text-[var(--pv-text)]">
            Only you decide who sees this. Sections remain private until you turn sharing on.
          </div>

          <div className="space-y-2.5 text-xs">
            {(
              [
                { key: "verifiedSkills", label: "Assessment verified skills" },
                { key: "learningCompleted", label: "Learning completed checks" },
                { key: "projects", label: "Monthly project milestones" },
                { key: "interviewHighlights", label: "Scripted interview highlights" },
              ] as const
            ).map((toggle) => (
              <label
                key={toggle.key}
                className="flex cursor-pointer items-center justify-between gap-2 rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] p-3"
              >
                <span className="font-medium text-[var(--pv-text)]">{toggle.label}</span>
                <input
                  type="checkbox"
                  checked={passportPrefs[toggle.key]}
                  onChange={(e) =>
                    setPassportPrefs({
                      ...passportPrefs,
                      [toggle.key]: e.target.checked,
                    })
                  }
                  className="h-4 w-4 accent-[var(--pv-accent)]"
                />
              </label>
            ))}
          </div>

          <div className="mt-4">
            <label htmlFor="pv-share-recipient" className="block text-xs font-semibold text-[var(--pv-text)]">
              Audience
            </label>
            <select
              id="pv-share-recipient"
              value={passportPrefs.recipientLabel}
              onChange={(e) =>
                setPassportPrefs({
                  ...passportPrefs,
                  recipientLabel: e.target.value,
                })
              }
              className="mt-1.5 w-full rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-solid)] px-3 py-2 text-xs text-[var(--pv-text)]"
            >
              <option value="University placement coordinator">University placement coordinator</option>
              <option value="Recruiter link (consent required)">Recruiter link (consent required)</option>
              <option value="Private only (no external link)">Private only (no external link)</option>
            </select>
          </div>

          <div className="mt-4 flex items-center justify-between gap-2">
            <Chip tone="success">Student controlled</Chip>
            <PreviewButton
              size="sm"
              onClick={() => showToast(`Saved sharing preferences for: ${passportPrefs.recipientLabel}.`)}
            >
              Save preferences
            </PreviewButton>
          </div>
        </GlassCard>
      </div>
    </div>
  );
}
