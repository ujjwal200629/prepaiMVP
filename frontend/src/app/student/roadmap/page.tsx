"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { DraftContentBanner } from "@/components/DraftContentBanner";
import { PortalShell } from "@/components/PortalShell";
import { Stage2CheckPanel } from "@/components/Stage2CheckPanel";
import { StudentNav } from "@/components/StudentNav";
import { useAuth } from "@/context/AuthContext";
import { ApiError } from "@/lib/auth-client";
import {
  checkStudentConsentGate,
  fetchStudentRoadmap,
  isConsentRequiredError,
  type RoadmapResponse,
  type RoadmapSkill,
} from "@/lib/learning-client";

const PILLAR_ORDER = ["spreadsheets", "sql", "python_basics", "bi_storytelling"] as const;

const PILLAR_META: Record<string, { title: string; subtitle: string }> = {
  spreadsheets: {
    title: "Spreadsheets",
    subtitle: "Cleaning, formulas, conditional logic, lookups, and PivotTables",
  },
  sql: {
    title: "SQL",
    subtitle: "Filtering, joins, aggregations, CTEs, and window functions",
  },
  python_basics: {
    title: "Python basics",
    subtitle: "Core data structures, loops, pandas Series/DataFrames, and grouping",
  },
  bi_storytelling: {
    title: "BI & Storytelling",
    subtitle: "Chart selection, distributions, KPI hierarchy, and executive storytelling",
  },
};

const EVIDENCE_STAGES_LEGEND = [
  {
    label: "Not tested",
    badgeClass: "border-slate-300 bg-slate-100 text-slate-800",
    description: "No diagnostic or comprehension check evidence has been recorded yet.",
  },
  {
    label: "Diagnostic estimate (Provisional)",
    badgeClass: "border-amber-300 bg-amber-100 text-amber-950",
    description: "Starting estimate from unproctored baseline questions only; never proves mastery.",
  },
  {
    label: "Learning completed (passed a short check)",
    badgeClass: "border-emerald-300 bg-emerald-100 text-emerald-950",
    description:
      "Passed a short 2-item check after learning (low confidence 0.35 — preliminary check only). Marking a plan item done does not change a skill's stage; only passing the check does.",
  },
  {
    label: "Assessment verified (Available in a later phase)",
    badgeClass: "border-indigo-200 bg-indigo-50 text-indigo-900",
    description: "Timed proctored assessments and sandboxed SQL grading — available in a later phase.",
  },
  {
    label: "Practically demonstrated (Available in a later phase)",
    badgeClass: "border-purple-200 bg-purple-50 text-purple-900",
    description: "Project milestones, repo review, and viva defence — available in a later phase.",
  },
] as const;

function getSkillStageDisplay(skill: RoadmapSkill): { text: string; badgeClass: string; helperNote: string } {
  if (skill.stage >= 4) {
    return {
      text: "Practically demonstrated — Available in a later phase",
      badgeClass: "border-purple-200 bg-purple-50 text-purple-900",
      helperNote: "Stage 4 evidence demonstrated.",
    };
  }
  if (skill.stage === 3) {
    return {
      text: "Assessment verified — Available in a later phase",
      badgeClass: "border-indigo-200 bg-indigo-50 text-indigo-900",
      helperNote: "Stage 3 evidence verified.",
    };
  }
  if (skill.stage === 2) {
    return {
      text: "Learning completed — passed a short check",
      badgeClass: "border-emerald-300 bg-emerald-100 text-emerald-950",
      helperNote:
        skill.stage2_method === "check_passed"
          ? "Passed a short 2-item check (low confidence 0.35; preliminary learning check only)."
          : "Stage 2 complete (low confidence).",
    };
  }
  if (skill.diagnostic_estimate) {
    return {
      text: `Diagnostic estimate (Provisional: ${skill.diagnostic_estimate.signal.replace("_", " ")})`,
      badgeClass: "border-amber-300 bg-amber-100 text-amber-950",
      helperNote: "Baseline signal only; complete a Stage 2 check to reach Learning completed.",
    };
  }
  return {
    text: "Not tested",
    badgeClass: "border-slate-300 bg-slate-100 text-slate-800",
    helperNote: "No check or diagnostic signal recorded yet.",
  };
}

export default function StudentRoadmapPage() {
  const { status } = useAuth();
  const router = useRouter();
  const routerRef = useRef(router);
  routerRef.current = router;

  const [loading, setLoading] = useState(true);
  const [roadmap, setRoadmap] = useState<RoadmapResponse | null>(null);
  const [expandedPillars, setExpandedPillars] = useState<Record<string, boolean>>({});
  const [activeCheckSkill, setActiveCheckSkill] = useState<RoadmapSkill | null>(null);
  const [error, setError] = useState("");

  const loadRoadmap = useCallback(async (silent = false) => {
    if (!silent) setLoading(true);
    setError("");
    try {
      await checkStudentConsentGate();
      const rm = await fetchStudentRoadmap();
      setRoadmap(rm);
    } catch (err) {
      if (isConsentRequiredError(err)) {
        routerRef.current.replace("/student/consent");
        return;
      }
      setError(err instanceof ApiError ? err.message : "Could not load your learning roadmap.");
    } finally {
      if (!silent) setLoading(false);
    }
  }, []);

  const handleConsentRequired = useCallback(() => {
    routerRef.current.replace("/student/consent");
  }, []);

  const refreshRoadmapSilently = useCallback(async () => {
    await loadRoadmap(true);
  }, [loadRoadmap]);

  useEffect(() => {
    if (status === "authenticated") {
      void loadRoadmap();
    }
  }, [status, loadRoadmap]);

  function togglePillarExpanded(pillar: string) {
    setExpandedPillars((prev) => ({ ...prev, [pillar]: !prev[pillar] }));
  }

  return (
    <PortalShell title="Student Portal" allowedRoles={["student"]} simulated={false}>
      <StudentNav />

      {error && (
        <p role="alert" className="mb-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
          {error}
        </p>
      )}

      {loading || !roadmap ? (
        <p className="text-sm text-slate-600">Loading your prerequisite-ordered skill roadmap...</p>
      ) : (
        <div className="space-y-6">
          <DraftContentBanner visible={roadmap.draft_content_banner} />

          {/* Plain-language Evidence Stages Legend (text labels, never color alone) */}
          <section
            aria-label="Evidence stages legend"
            className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs sm:p-5"
          >
            <h2 className="text-base font-semibold text-slate-900">How PrepAI Tracks Skill Evidence</h2>
            <p className="mt-1 text-xs text-slate-700">
              Checking off or marking a plan item done does not change a skill&apos;s stage; only passing a check does.
            </p>
            <ul className="mt-3 grid grid-cols-1 gap-2.5 sm:grid-cols-2">
              {EVIDENCE_STAGES_LEGEND.map((item) => (
                <li key={item.label} className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                  <span className={`inline-block rounded border px-2 py-0.5 text-[11px] font-semibold ${item.badgeClass}`}>
                    {item.label}
                  </span>
                  <p className="mt-1.5 text-slate-700">{item.description}</p>
                </li>
              ))}
            </ul>
          </section>

          {/* Active Stage 2 Comprehension Check Panel */}
          {activeCheckSkill && (
            <Stage2CheckPanel
              key={activeCheckSkill.skill_id}
              skill={activeCheckSkill}
              onConsentRequired={handleConsentRequired}
              onSkillPromoted={refreshRoadmapSilently}
              onClose={() => setActiveCheckSkill(null)}
            />
          )}

          {/* Pillar-Grouped Roadmap: "Next up" ready skills shown first + collapsible full pillar list */}
          <div className="space-y-5">
            {PILLAR_ORDER.map((pillarKey) => {
              const allInPillar = roadmap.skills
                .filter((s) => s.pillar === pillarKey)
                .sort((a, b) => {
                  const aOrder = a.is_next_up ? 0 : a.stage >= 2 ? 2 : 1;
                  const bOrder = b.is_next_up ? 0 : b.stage >= 2 ? 2 : 1;
                  if (aOrder !== bOrder) return aOrder - bOrder;
                  return a.topo_rank - b.topo_rank;
                });

              if (allInPillar.length === 0) return null;

              const nextUpSkills = allInPillar.filter((s) => s.is_next_up);
              const isExpanded = Boolean(expandedPillars[pillarKey]);
              const visibleSkills = isExpanded
                ? allInPillar
                : nextUpSkills.length > 0
                  ? nextUpSkills.slice(0, 4)
                  : allInPillar.slice(0, 2);

              const completedCount = allInPillar.filter((s) => s.stage >= 2).length;
              const pillarMeta = PILLAR_META[pillarKey] ?? { title: pillarKey, subtitle: "" };

              return (
                <section
                  key={pillarKey}
                  aria-labelledby={`pillar-heading-${pillarKey}`}
                  className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs sm:p-5"
                >
                  <div className="flex flex-col gap-3 border-b border-slate-200 pb-3 sm:flex-row sm:items-center sm:justify-between">
                    <div className="min-w-0">
                      <h2 id={`pillar-heading-${pillarKey}`} className="text-base font-bold text-slate-900">
                        {pillarMeta.title}
                      </h2>
                      <p className="mt-0.5 text-xs text-slate-600">{pillarMeta.subtitle}</p>
                      <p className="mt-1 text-xs font-medium text-slate-700">
                        {nextUpSkills.length} next up · {completedCount} of {allInPillar.length} at Learning completed
                      </p>
                    </div>
                    <button
                      type="button"
                      aria-expanded={isExpanded}
                      onClick={() => togglePillarExpanded(pillarKey)}
                      className="w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-50 sm:w-auto"
                    >
                      {isExpanded
                        ? `Hide full list — ${pillarMeta.title}`
                        : `Show full list (${allInPillar.length} skills) — ${pillarMeta.title}`}
                    </button>
                  </div>

                  <ul className="mt-4 space-y-3">
                    {visibleSkills.map((skill) => {
                      const stageUi = getSkillStageDisplay(skill);
                      const inCooldown = skill.check_status.in_cooldown;
                      return (
                        <li
                          key={skill.skill_id}
                          className="rounded-lg border border-slate-200 bg-slate-50 p-3.5 sm:p-4"
                        >
                          <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                            <div className="min-w-0 space-y-1.5">
                              <div className="flex flex-wrap items-center gap-2">
                                {skill.is_next_up && (
                                  <span className="rounded bg-blue-100 px-2 py-0.5 text-[11px] font-bold text-blue-900">
                                    Next up
                                  </span>
                                )}
                                <h3 className="text-sm font-semibold text-slate-900">{skill.name}</h3>
                                <span
                                  className={`rounded border px-2 py-0.5 text-[11px] font-semibold ${stageUi.badgeClass}`}
                                >
                                  {stageUi.text}
                                </span>
                              </div>

                              <p className="text-xs text-slate-600">
                                {skill.is_core ? "Core skill" : "Supporting skill"} · ~{skill.estimated_mins} min ·{" "}
                                {skill.unmet_must_have_prereqs === 0
                                  ? "Prerequisites met"
                                  : `Requires: ${skill.prerequisite_names.join(", ")}`}
                              </p>
                              <p className="text-xs text-slate-700">{stageUi.helperNote}</p>

                              {skill.resources.length > 0 && (
                                <div className="pt-1">
                                  <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-600">
                                    Curated Resources
                                  </p>
                                  <ul className="mt-1 space-y-1">
                                    {skill.resources.map((res) => (
                                      <li key={res.resource_id} className="flex flex-wrap items-center gap-2 text-xs">
                                        <a
                                          href={res.url}
                                          target="_blank"
                                          rel="noopener noreferrer"
                                          className="font-medium text-blue-700 hover:underline"
                                        >
                                          {res.title} ↗
                                        </a>
                                        <span className="text-[11px] text-slate-600">
                                          ({res.duration_mins} min · L{res.difficulty})
                                        </span>
                                        {res.status === "DRAFT" && (
                                          <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-900">
                                            DRAFT
                                          </span>
                                        )}
                                      </li>
                                    ))}
                                  </ul>
                                </div>
                              )}
                            </div>

                            <div className="flex shrink-0 flex-col items-stretch gap-1.5 sm:items-end">
                              {skill.stage >= 2 ? (
                                <span className="rounded-lg border border-emerald-300 bg-emerald-50 px-3 py-1.5 text-center text-xs font-semibold text-emerald-900">
                                  Passed a short check
                                </span>
                              ) : (
                                <button
                                  type="button"
                                  onClick={() => setActiveCheckSkill(skill)}
                                  className="rounded-lg bg-blue-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-800"
                                >
                                  {(skill.check_status.items_passed_in_round ?? 0) > 0
                                    ? `Continue short check (${skill.check_status.items_passed_in_round}/${skill.check_status.items_required ?? 2})`
                                    : "Start short check"}
                                </button>
                              )}
                              {skill.stage < 2 && inCooldown && (
                                <span className="text-[11px] font-medium text-amber-800">
                                  Cooldown active (24h — review resources first)
                                </span>
                              )}
                              {skill.stage < 2 && !inCooldown && (
                                <span className="text-[11px] text-slate-600">
                                  {skill.check_status.attempts_remaining} of {skill.check_status.max_attempts} check attempts ready
                                </span>
                              )}
                            </div>
                          </div>
                        </li>
                      );
                    })}
                  </ul>
                </section>
              );
            })}
          </div>
        </div>
      )}
    </PortalShell>
  );
}
