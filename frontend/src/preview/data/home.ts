export interface HomeTask {
  id: string;
  title: string;
  category: "Learn" | "Practice" | "Projects" | "Interview";
  durationLabel: string;
  href: string;
  note: string;
  defaultDone?: boolean;
}

export interface SkillSnapshotItem {
  name: string;
  levelLabel: "Strong foundation" | "Building" | "Developing" | "Next up";
  unitsFilled: number; // out of 4 subtle dots (decorative visual level only)
}

export const TODAYS_FOCUS_TASKS: HomeTask[] = [
  {
    id: "focus-sql-learn",
    title: "Review LEFT JOIN vs WHERE filter placement",
    category: "Learn",
    durationLabel: "20 min",
    href: "/preview/learn",
    note: "Recommended for you based on recent SQL join practice.",
    defaultDone: true,
  },
  {
    id: "focus-sql-drill",
    title: "Solve Orders With No Return Event in PrepAI assessment",
    category: "Practice",
    durationLabel: "25 min",
    href: "/preview/practice",
    note: "Pairs query logic with a quick reasoning check.",
    defaultDone: true,
  },
  {
    id: "focus-project-step",
    title: "Finish Week 2 duplicate shipment check in monthly project",
    category: "Projects",
    durationLabel: "30 min",
    href: "/preview/projects",
    note: "Keeps your Supply Chain Returns analysis clean before Week 3.",
    defaultDone: false,
  },
  {
    id: "focus-interview",
    title: "Complete one spoken interview session in Video Room",
    category: "Interview",
    durationLabel: "15 min",
    href: "/preview/interview",
    note: "Practise explaining SQL join behavior out loud.",
    defaultDone: false,
  },
];

export const NEXT_BEST_STEP = {
  title: "Tackle the Orders With No Return Event SQL check",
  reason: "Matched to your profile: closing anti-join NULL edge cases prepares you cleanly for both your Week 2 project milestone and summer analyst screenings.",
  ctaLabel: "Open SQL practice",
  href: "/preview/practice",
} as const;

export const UPCOMING_DEADLINE = {
  title: "Junior Data Analytics Summer Internship",
  deadlineText: "Closes in 5 days",
  eligibilityHint: "1 SQL check pending · You review and submit; PrepAI never applies for you.",
  href: "/preview/opportunities",
} as const;

export const WEEKLY_STREAK = {
  daysCompletedLabel: "5 active days this week",
  days: [
    { day: "Mon", active: true },
    { day: "Tue", active: true },
    { day: "Wed", active: true },
    { day: "Thu", active: false },
    { day: "Fri", active: true },
    { day: "Sat", active: true },
    { day: "Sun", active: false },
  ],
} as const;

export const SKILL_SNAPSHOT: SkillSnapshotItem[] = [
  { name: "Excel", levelLabel: "Strong foundation", unitsFilled: 3 },
  { name: "SQL", levelLabel: "Building", unitsFilled: 2 },
  { name: "Python", levelLabel: "Developing", unitsFilled: 2 },
  { name: "Power BI", levelLabel: "Next up", unitsFilled: 1 },
];
