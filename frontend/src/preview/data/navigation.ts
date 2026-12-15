export interface StudentNavItem {
  href: string;
  label: string;
  shortLabel: string;
}

export const STUDENT_NAV_ITEMS: StudentNavItem[] = [
  { href: "/preview", label: "Home", shortLabel: "Home" },
  { href: "/preview/learn", label: "Learn", shortLabel: "Learn" },
  { href: "/preview/practice", label: "Practice", shortLabel: "Practice" },
  { href: "/preview/opportunities", label: "Opportunities", shortLabel: "Opps" },
  { href: "/preview/projects", label: "Projects", shortLabel: "Projects" },
  { href: "/preview/interview", label: "Interview", shortLabel: "Interview" },
  { href: "/preview/passport", label: "Career Passport", shortLabel: "Passport" },
];

export const STUDENT_PROFILE = {
  name: "Nandini Singh",
  firstName: "Nandini",
  track: "Data Analyst",
  degree: "3rd year B.Sc. Computer Science",
  universityPlain: "Chaudhary Charan Singh University (sample)",
} as const;

export const WORKING_APP_LINKS_FOR_INDEX = [
  { href: "/", title: "Live App Home", detail: "Working Next.js + FastAPI entry shell" },
  { href: "/login", title: "Sign in & Consent Gate", detail: "PostgreSQL 16 + RLS multi-tenant authentication" },
  { href: "/student/dashboard", title: "Working Student MVP", detail: "Live diagnostic save/resume, daily plan & Stage 2 checks" },
  { href: "/university/dashboard", title: "Working University Analytics", detail: "Live aggregate-only cohort view with privacy suppression" },
] as const;
