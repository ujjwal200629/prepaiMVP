"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { TODAYS_FOCUS_TASKS } from "@/preview/data/home";

export type ThemeMode = "light" | "dark";

export type PipelineStage = "Saved" | "Preparing" | "Applied" | "Shortlisted";

export interface PassportSharePrefs {
  verifiedSkills: boolean;
  learningCompleted: boolean;
  projects: boolean;
  interviewHighlights: boolean;
  recipientLabel: string;
}

interface PreviewStateValue {
  theme: ThemeMode;
  toggleTheme: () => void;
  toastMessage: string | null;
  showToast: (msg: string) => void;
  dismissToast: () => void;
  focusDone: Record<string, boolean>;
  toggleFocusTask: (id: string) => void;
  opportunityPipeline: Record<string, PipelineStage | null>;
  setOpportunityStage: (id: string, stage: PipelineStage | null) => void;
  projectMilestones: Record<string, boolean>;
  toggleProjectMilestone: (id: string) => void;
  projectRepoUrl: string;
  setProjectRepoUrl: (url: string) => void;
  passportPrefs: PassportSharePrefs;
  setPassportPrefs: (next: PassportSharePrefs) => void;
}

const PreviewStateContext = createContext<PreviewStateValue | null>(null);

const INITIAL_FOCUS_MAP: Record<string, boolean> = Object.fromEntries(
  TODAYS_FOCUS_TASKS.map((task) => [task.id, Boolean(task.defaultDone)]),
);

const INITIAL_MILESTONES: Record<string, boolean> = {
  "pw-1": true,
  "pw-2": true,
  "pw-3": true,
  "pw-4": false,
  "pw-5": false,
  "pw-6": false,
  "pw-7": false,
  "pw-8": false,
};

export function PreviewStateProvider({ children }: { children: ReactNode }) {
  const [theme, setTheme] = useState<ThemeMode>("light");
  const [toastMessage, setToastMessage] = useState<string | null>(null);
  const [focusDone, setFocusDone] = useState<Record<string, boolean>>(INITIAL_FOCUS_MAP);
  const [opportunityPipeline, setOpportunityPipeline] = useState<Record<string, PipelineStage | null>>({
    "opp-int-1": "Preparing",
    "opp-sch-1": "Saved",
    "opp-hack-1": "Saved",
    "opp-oss-1": "Saved",
  });
  const [projectMilestones, setProjectMilestones] = useState<Record<string, boolean>>(INITIAL_MILESTONES);
  const [projectRepoUrl, setProjectRepoUrl] = useState(
    "https://github.com/nandini-dwivedi-sample/supply-chain-returns-sql",
  );
  const [passportPrefs, setPassportPrefs] = useState<PassportSharePrefs>({
    verifiedSkills: true,
    learningCompleted: true,
    projects: true,
    interviewHighlights: false,
    recipientLabel: "University placement coordinator",
  });

  const toastTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (typeof window !== "undefined" && typeof window.matchMedia === "function") {
      if (window.matchMedia("(prefers-color-scheme: dark)").matches) {
        setTheme("dark");
      }
    }
    return () => {
      if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    };
  }, []);

  const showToast = useCallback((msg: string) => {
    if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    setToastMessage(msg);
    toastTimerRef.current = setTimeout(() => {
      setToastMessage(null);
    }, 3200);
  }, []);

  const dismissToast = useCallback(() => {
    if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    setToastMessage(null);
  }, []);

  const toggleTheme = useCallback(() => {
    setTheme((prev) => (prev === "light" ? "dark" : "light"));
  }, []);

  const toggleFocusTask = useCallback(
    (id: string) => {
      setFocusDone((prev) => ({ ...prev, [id]: !prev[id] }));
      showToast("Updated today's focus list.");
    },
    [showToast],
  );

  const setOpportunityStage = useCallback(
    (id: string, stage: PipelineStage | null) => {
      setOpportunityPipeline((prev) => ({ ...prev, [id]: stage }));
      showToast(stage ? `Saved to tracker (${stage}).` : "Removed from saved list.");
    },
    [showToast],
  );

  const toggleProjectMilestone = useCallback(
    (id: string) => {
      setProjectMilestones((prev) => ({ ...prev, [id]: !prev[id] }));
      showToast("Updated project milestone.");
    },
    [showToast],
  );

  const value = useMemo<PreviewStateValue>(
    () => ({
      theme,
      toggleTheme,
      toastMessage,
      showToast,
      dismissToast,
      focusDone,
      toggleFocusTask,
      opportunityPipeline,
      setOpportunityStage,
      projectMilestones,
      toggleProjectMilestone,
      projectRepoUrl,
      setProjectRepoUrl,
      passportPrefs,
      setPassportPrefs,
    }),
    [
      theme,
      toggleTheme,
      toastMessage,
      showToast,
      dismissToast,
      focusDone,
      toggleFocusTask,
      opportunityPipeline,
      setOpportunityStage,
      projectMilestones,
      toggleProjectMilestone,
      projectRepoUrl,
      passportPrefs,
    ],
  );

  return <PreviewStateContext.Provider value={value}>{children}</PreviewStateContext.Provider>;
}

export function usePreviewState() {
  const ctx = useContext(PreviewStateContext);
  if (!ctx) throw new Error("usePreviewState must be used inside PreviewStateProvider");
  return ctx;
}
