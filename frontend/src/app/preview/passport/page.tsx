"use client";

import { IconBadgeCheck } from "@/preview/components/Icons";
import { PageHeader, PreviewBadge, PreviewButton, PreviewCard } from "@/preview/components/ui";
import { PASSPORT_SKILLS } from "@/preview/data/ecosystem";
import { usePreviewState } from "@/preview/state/PreviewStateContext";

const STAGES_ORDER = [
  "Assessment Verified",
  "Practically Demonstrated",
  "Learning Completed",
  "Self-Reported",
] as const;

export default function PreviewPassportPage() {
  const { passportSharing, setPassportSharing, notify } = usePreviewState();

  return (
    <div>
      <PageHeader
        eyebrow="Concept Screen 8 · Verified Career Passport"
        title="Asha Verma — Competency & Evidence Passport"
        purpose="Separates self-reported claims from learning checks, verified unseen assessments, and demonstrated project artifacts — shared strictly under student control."
        actions={<PreviewBadge tone="warning">Recruiter Portal: Future / Post-MVP</PreviewBadge>}
      />

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Evidence-Grouped Skills + Projects + Interview Summary */}
        <div className="space-y-5 lg:col-span-2">
          {STAGES_ORDER.map((stageName) => {
            const matching = PASSPORT_SKILLS.filter((s) => s.stage === stageName);
            const tone =
              stageName === "Assessment Verified" || stageName === "Practically Demonstrated"
                ? "success"
                : stageName === "Learning Completed"
                  ? "info"
                  : "neutral";

            return (
              <PreviewCard
                key={stageName}
                title={`Stage: ${stageName}`}
                subtitle={
                  stageName === "Self-Reported"
                    ? "Displayed clearly as unverified claim — never promoted automatically"
                    : "Example evidence entries with illustrative confidence & recency labels"
                }
                action={<PreviewBadge tone={tone}>{stageName}</PreviewBadge>}
              >
                <div className="space-y-2.5">
                  {matching.map((entry) => (
                    <div
                      key={entry.skill}
                      className="rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/40 p-3 text-xs"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-bold text-[var(--pv-text)]">{entry.skill}</span>
                        <div className="flex flex-wrap gap-1.5">
                          <PreviewBadge tone="neutral">Confidence: {entry.confidenceExample}</PreviewBadge>
                          <PreviewBadge tone="neutral">Recency: {entry.recencyExample}</PreviewBadge>
                        </div>
                      </div>
                      <p className="mt-1 text-[var(--pv-text-muted)]">Source: {entry.evidenceSource}</p>
                    </div>
                  ))}
                </div>
              </PreviewCard>
            );
          })}

          {/* Verified Project & Interview Summaries */}
          <PreviewCard title="Projects, Contributions & Scripted Interview Summary" subtitle="Concept record previews">
            <div className="grid gap-3 sm:grid-cols-2 text-xs">
              <div className="rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/40 p-3">
                <p className="font-bold text-[var(--pv-text)]">Project Artifact (Example)</p>
                <p className="mt-1 text-[var(--pv-text-muted)]">
                  Retail Returns SQL Warehouse · Week 1–2 milestones checked · Open-source contributor flow queued.
                </p>
              </div>
              <div className="rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/40 p-3">
                <div className="flex items-center justify-between gap-2">
                  <p className="font-bold text-[var(--pv-text)]">Interview Summary</p>
                  <PreviewBadge tone="warning">Concept: scripted demo interview</PreviewBadge>
                </div>
                <p className="mt-1 text-[var(--pv-text-muted)]">
                  Clear SQL explanation structure; accent, pace, and fluency are explicitly never scored as ability.
                </p>
              </div>
            </div>
          </PreviewCard>
        </div>

        {/* Student-Controlled Sharing Panel */}
        <aside aria-label="Career Passport sharing controls">
          <PreviewCard
            title="Student-Controlled Sharing"
            subtitle="Approval Required before any external link activates"
            action={<IconBadgeCheck className="h-4 w-4 text-[var(--pv-accent)]" />}
          >
            <div className="mb-3 rounded-[var(--pv-radius-md)] border border-[var(--pv-warning-border)] bg-[var(--pv-warning-soft)] p-3 text-xs text-[var(--pv-warning)]">
              <strong>Approval Required:</strong> Nothing is shared with external recruiters unless Asha explicitly
              confirms consent and section toggles below.
            </div>

            <div className="space-y-2.5 text-xs">
              {(
                [
                  { key: "verifiedSkills", label: "Share Stage 3–4 verified skills & artifacts" },
                  { key: "projects", label: "Share verified monthly project summary" },
                  { key: "provisionalSkills", label: "Include provisional diagnostic & Stage 2 checks" },
                  { key: "interviews", label: "Include scripted interview example report" },
                ] as const
              ).map((toggle) => (
                <label
                  key={toggle.key}
                  className="flex cursor-pointer items-center justify-between gap-2 rounded-[var(--pv-radius-sm)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/40 p-2.5"
                >
                  <span className="text-[var(--pv-text)]">{toggle.label}</span>
                  <input
                    type="checkbox"
                    checked={passportSharing[toggle.key]}
                    onChange={(e) =>
                      setPassportSharing({
                        ...passportSharing,
                        [toggle.key]: e.target.checked,
                      })
                    }
                    className="h-4 w-4 accent-[var(--pv-accent)]"
                  />
                </label>
              ))}
            </div>

            <div className="mt-4">
              <label htmlFor="passport-share-with" className="block text-xs font-bold text-[var(--pv-text)]">
                Share with
              </label>
              <select
                id="passport-share-with"
                value={passportSharing.recipientType}
                onChange={(e) =>
                  setPassportSharing({
                    ...passportSharing,
                    recipientType: e.target.value as typeof passportSharing.recipientType,
                  })
                }
                className="mt-1.5 w-full rounded-[var(--pv-radius-sm)] border border-[var(--pv-border)] bg-[var(--pv-surface)] px-2.5 py-2 text-xs text-[var(--pv-text)]"
              >
                <option value="University Placement Cell">University Placement Cell</option>
                <option value="Recruiter (Consent Link)">Recruiter (Consent Link)</option>
                <option value="Public Portfolio Link (Off)">Public Portfolio Link (Off)</option>
              </select>
            </div>

            <PreviewButton
              className="mt-4 w-full"
              onClick={() =>
                notify(
                  `Sharing consent preview updated for "${passportSharing.recipientType}" (in memory only — not published).`,
                  "success",
                )
              }
            >
              Confirm Sharing Preferences (Preview)
            </PreviewButton>
          </PreviewCard>
        </aside>
      </div>
    </div>
  );
}
