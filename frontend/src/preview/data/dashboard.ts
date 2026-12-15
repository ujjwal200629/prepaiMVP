export interface DashboardPlanBlock {
  id: string;
  slotLabel: string;
  minutesExample: number;
  category: "Learn" | "Notes" | "Practice" | "Project" | "Interview";
  title: string;
  targetHref: string;
  whyChosen: string;
  evidenceRuleNote: string;
  defaultDone?: boolean;
}

export interface OrchestratorDecisionFactor {
  order: string;
  signal: string;
  action: string;
}

export interface PreviewNotification {
  id: string;
  title: string;
  detail: string;
  tag: string;
  tone: "warning" | "info" | "accent";
  href: string;
}

export const DEMO_STUDENT_PROFILE = {
  name: "Asha Verma",
  track: "Data Analyst",
  cohortExample: "B.Tech Final Year (Example Profile)",
  dailyBudgetLabel: "120 min (Example daily schedule)",
} as const;

export const INITIAL_DAILY_PLAN: DashboardPlanBlock[] = [
  {
    id: "plan-learn",
    slotLabel: "Block 1 · SQL Join Foundations",
    minutesExample: 25,
    category: "Learn",
    title: "Watch & compare curated SQL joins + NULL semantics tutorials",
    targetHref: "/preview/content",
    whyChosen: "PrepAI will recommend closing foundational SQL join gaps before timed drills.",
    evidenceRuleNote: "Completing a video link logs activity only — never verified mastery.",
    defaultDone: true,
  },
  {
    id: "plan-notes",
    slotLabel: "Block 2 · Revision Synthesis",
    minutesExample: 15,
    category: "Notes",
    title: "Review LEFT vs INNER JOIN note sheet + concept map",
    targetHref: "/preview/notes",
    whyChosen: "PrepAI will place concise worked examples right before practical queries.",
    evidenceRuleNote: "Reviewing notes builds Stage 2 learning prep ahead of checks.",
    defaultDone: false,
  },
  {
    id: "plan-practice",
    slotLabel: "Block 3 · Original SQL Verification Drill",
    minutesExample: 30,
    category: "Practice",
    title: "Solve 'Orders With No Return Event' in sandbox concept + viva prompt",
    targetHref: "/preview/practice",
    whyChosen: "PrepAI will prioritize unseen scenario variations over copied benchmark tasks.",
    evidenceRuleNote: "Sandboxed execution + viva defence concept represents future Stage 3.",
    defaultDone: false,
  },
  {
    id: "plan-interview",
    slotLabel: "Block 4 · Short Structured Mock",
    minutesExample: 15,
    category: "Interview",
    title: "Complete 1 scripted Data Analyst SQL + project defence question",
    targetHref: "/preview/interview",
    whyChosen: "PrepAI will pair SQL coding with brief verbal explanation practice.",
    evidenceRuleNote: "Concept: scripted demo interview (accent & speed never scored).",
    defaultDone: false,
  },
  {
    id: "plan-project",
    slotLabel: "Block 5 · Monthly Project Milestone (Adjusted)",
    minutesExample: 35,
    category: "Project",
    title: "Week 2 Milestone: Clean supply-chain returns CSV & push SQL summary view",
    targetHref: "/preview/projects",
    whyChosen: "PrepAI will trim today's project block by 10 min so you can review an internship deadline.",
    evidenceRuleNote: "Practical demonstration (Stage 4) requires human/rubric milestone checks.",
    defaultDone: false,
  },
];

export const ORCHESTRATOR_DECISION_CHAIN: OrchestratorDecisionFactor[] = [
  {
    order: "1st Priority",
    signal: "SQL join & NULL gap detected in baseline diagnostic (Example signal)",
    action: "Placed Learn + Notes + Original SQL Drill at the start while focus is highest.",
  },
  {
    order: "2nd Priority",
    signal: "Upcoming Data Analyst interview prep cadence (Example signal)",
    action: "Inserted a short 15-min scripted SQL & project explanation block right after practice.",
  },
  {
    order: "3rd Priority",
    signal: "Monthly project Week 2 milestone on track + 120-min budget cap",
    action: "Adjusted project slice so total example schedule stays within the daily budget.",
  },
  {
    order: "4th Priority",
    signal: "Tracked opportunity deadline approaching (Example reminder)",
    action: "Surfaced an eligibility & deadline review card — no submission happens without explicit student approval.",
  },
];

export const PREVIEW_NOTIFICATIONS: PreviewNotification[] = [
  {
    id: "notif-deadline",
    title: "Example Opportunity Deadline Check (In 5 Days)",
    detail: "Junior Analytics Intern track has 1 missing SQL milestone noted — review checklist before applying.",
    tag: "Approval Required",
    tone: "warning",
    href: "/preview/opportunities",
  },
  {
    id: "notif-project",
    title: "Monthly Project Feedback Ready (Example)",
    detail: "Example rubric comment added on join grain check in Week 2 warehouse schema.",
    tag: "Project Concept",
    tone: "info",
    href: "/preview/projects",
  },
  {
    id: "notif-activity",
    title: "Single Coordinated Plan Updated (Example Log)",
    detail: "See why the Orchestrator prioritized SQL practice ahead of the Week 2 project block.",
    tag: "Audit Trail",
    tone: "accent",
    href: "/preview/mentor",
  },
];
