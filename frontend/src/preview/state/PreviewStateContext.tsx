"use client";

import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";
import { INITIAL_DAILY_PLAN } from "@/preview/data/dashboard";
import type { PreviewRole } from "@/preview/data/navigation";

export type ThemeChoice = "system" | "light" | "dark";

export type OpportunityStatus =
  | "Discovered"
  | "Recommended"
  | "Saved"
  | "Preparing"
  | "Applied"
  | "Shortlisted"
  | "Selected"
  | "Rejected"
  | "Expired";

export interface PreviewToast {
  id: number;
  message: string;
  tone: "info" | "success" | "warning";
}

export interface PassportShareToggles {
  verifiedSkills: boolean;
  provisionalSkills: boolean;
  projects: boolean;
  interviews: boolean;
  recipientType: "Recruiter (Consent Link)" | "University Placement Cell" | "Public Portfolio Link (Off)";
}

interface PreviewStateContextValue {
  theme: ThemeChoice;
  setTheme: (theme: ThemeChoice) => void;
  cycleTheme: () => void;
  role: PreviewRole;
  setRole: (role: PreviewRole) => void;
  toast: PreviewToast | null;
  notify: (message: string, tone?: PreviewToast["tone"]) => void;
  dismissToast: () => void;
  planDoneMap: Record<string, boolean>;
  togglePlanItem: (id: string) => void;
  opportunityStatuses: Record<string, OpportunityStatus>;
  setOpportunityStatus: (id: string, status: OpportunityStatus) => void;
  opportunityReminders: Record<string, boolean>;
  toggleOpportunityReminder: (id: string) => void;
  projectMilestones: Record<string, boolean>;
  toggleProjectMilestone: (id: string) => void;
  githubRepoUrl: string;
  setGithubRepoUrl: (url: string) => void;
  passportSharing: PassportShareToggles;
  setPassportSharing: (next: PassportShareToggles) => void;
  verificationDecisions: Record<string, "Pending" | "Approved (Example)" | "Returned for Edit">;
  setVerificationDecision: (id: string, decision: "Pending" | "Approved (Example)" | "Returned for Edit") => void;
}

const PreviewStateContext = createContext<PreviewStateContextValue | null>(null);

const INITIAL_PLAN_MAP: Record<string, boolean> = Object.fromEntries(
  INITIAL_DAILY_PLAN.map((item) => [item.id, Boolean(item.defaultDone)]),
);

const INITIAL_MILESTONES: Record<string, boolean> = {
  "m-w1-1": true,
  "m-w1-2": true,
  "m-w2-1": true,
  "m-w2-2": false,
  "m-w3-1": false,
  "m-w3-2": false,
  "m-w4-1": false,
  "m-w4-2": false,
};

export function PreviewStateProvider({ children }: { children: ReactNode }) {
  const [theme, setTheme] = useState<ThemeChoice>("system");
  const [role, setRole] = useState<PreviewRole>("student");
  const [toast, setToast] = useState<PreviewToast | null>(null);
  const [planDoneMap, setPlanDoneMap] = useState<Record<string, boolean>>(INITIAL_PLAN_MAP);
  const [opportunityStatuses, setOpportunityStatuses] = useState<Record<string, OpportunityStatus>>({
    "opp-int-1": "Recommended",
    "opp-sch-1": "Saved",
    "opp-hack-1": "Preparing",
    "opp-oss-1": "Discovered",
  });
  const [opportunityReminders, setOpportunityReminders] = useState<Record<string, boolean>>({
    "opp-int-1": true,
    "opp-sch-1": true,
  });
  const [projectMilestones, setProjectMilestones] = useState<Record<string, boolean>>(INITIAL_MILESTONES);
  const [githubRepoUrl, setGithubRepoUrl] = useState("https://github.com/asha-verma-example/retail-returns-sql-analysis");
  const [passportSharing, setPassportSharing] = useState<PassportShareToggles>({
    verifiedSkills: true,
    provisionalSkills: false,
    projects: true,
    interviews: false,
    recipientType: "University Placement Cell",
  });
  const [verificationDecisions, setVerificationDecisions] = useState<
    Record<string, "Pending" | "Approved (Example)" | "Returned for Edit">
  >({
    "vq-1": "Pending",
    "vq-2": "Pending",
    "vq-3": "Pending",
  });

  const notify = useCallback((message: string, tone: PreviewToast["tone"] = "info") => {
    setToast({ id: Date.now(), message, tone });
  }, []);

  const dismissToast = useCallback(() => {
    setToast(null);
  }, []);

  const cycleTheme = useCallback(() => {
    setTheme((prev) => {
      const next = prev === "system" ? "dark" : prev === "dark" ? "light" : "system";
      return next;
    });
  }, []);

  const togglePlanItem = useCallback(
    (id: string) => {
      setPlanDoneMap((prev) => {
        const nextVal = !prev[id];
        return { ...prev, [id]: nextVal };
      });
      notify("Updated Asha's daily checklist (in memory only — refresh resets).", "success");
    },
    [notify],
  );

  const setOpportunityStatus = useCallback(
    (id: string, status: OpportunityStatus) => {
      setOpportunityStatuses((prev) => ({ ...prev, [id]: status }));
      notify(`Example tracker updated to "${status}" (in memory only).`, "info");
    },
    [notify],
  );

  const toggleOpportunityReminder = useCallback(
    (id: string) => {
      setOpportunityReminders((prev) => {
        const nextVal = !prev[id];
        return { ...prev, [id]: nextVal };
      });
      notify("Updated example deadline reminder preference (in memory only).", "info");
    },
    [notify],
  );

  const toggleProjectMilestone = useCallback(
    (id: string) => {
      setProjectMilestones((prev) => ({ ...prev, [id]: !prev[id] }));
      notify("Updated Week milestone checklist (in memory only).", "success");
    },
    [notify],
  );

  const setVerificationDecision = useCallback(
    (id: string, decision: "Pending" | "Approved (Example)" | "Returned for Edit") => {
      setVerificationDecisions((prev) => ({ ...prev, [id]: decision }));
      notify(`Human verification queue marked "${decision}" (in-memory preview).`, "info");
    },
    [notify],
  );

  const value = useMemo<PreviewStateContextValue>(
    () => ({
      theme,
      setTheme,
      cycleTheme,
      role,
      setRole,
      toast,
      notify,
      dismissToast,
      planDoneMap,
      togglePlanItem,
      opportunityStatuses,
      setOpportunityStatus,
      opportunityReminders,
      toggleOpportunityReminder,
      projectMilestones,
      toggleProjectMilestone,
      githubRepoUrl,
      setGithubRepoUrl,
      passportSharing,
      setPassportSharing,
      verificationDecisions,
      setVerificationDecision,
    }),
    [
      theme,
      cycleTheme,
      role,
      toast,
      notify,
      dismissToast,
      planDoneMap,
      togglePlanItem,
      opportunityStatuses,
      setOpportunityStatus,
      opportunityReminders,
      toggleOpportunityReminder,
      projectMilestones,
      toggleProjectMilestone,
      githubRepoUrl,
      passportSharing,
      verificationDecisions,
      setVerificationDecision,
    ],
  );

  return <PreviewStateContext.Provider value={value}>{children}</PreviewStateContext.Provider>;
}

export function usePreviewState() {
  const ctx = useContext(PreviewStateContext);
  if (!ctx) {
    throw new Error("usePreviewState must be used within PreviewStateProvider");
  }
  return ctx;
}
