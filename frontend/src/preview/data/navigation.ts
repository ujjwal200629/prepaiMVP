export type PreviewRole = "student" | "university" | "admin";

export interface PreviewNavItem {
  href: string;
  label: string;
  shortLabel: string;
  tag: string;
  roleGroup: PreviewRole | "index";
}

export const PREVIEW_NAV_ITEMS: PreviewNavItem[] = [
  { href: "/preview", label: "Preview Index", shortLabel: "Index", tag: "Overview", roleGroup: "index" },
  { href: "/preview/dashboard", label: "Asha's Day", shortLabel: "Today", tag: "Orchestrator", roleGroup: "student" },
  { href: "/preview/content", label: "Content Intelligence", shortLabel: "Learn", tag: "Agent 1", roleGroup: "student" },
  { href: "/preview/notes", label: "Knowledge Synthesis", shortLabel: "Notes", tag: "Agent 2", roleGroup: "student" },
  { href: "/preview/practice", label: "Practice & Assessment", shortLabel: "Practice", tag: "Agent 3", roleGroup: "student" },
  { href: "/preview/opportunities", label: "Global Opportunities", shortLabel: "Opps", tag: "Agent 4", roleGroup: "student" },
  { href: "/preview/projects", label: "Projects & Open Source", shortLabel: "Projects", tag: "Agent 5", roleGroup: "student" },
  { href: "/preview/interview", label: "Voice Interview", shortLabel: "Interview", tag: "Agent 6", roleGroup: "student" },
  { href: "/preview/passport", label: "Career Passport", shortLabel: "Passport", tag: "Evidence", roleGroup: "student" },
  { href: "/preview/mentor", label: "Career Mentor & Activity", shortLabel: "Mentor", tag: "Log", roleGroup: "student" },
  { href: "/preview/university", label: "University View", shortLabel: "University", tag: "Concept", roleGroup: "university" },
  { href: "/preview/admin", label: "Admin Ops View", shortLabel: "Admin", tag: "Concept", roleGroup: "admin" },
];

export const PHONE_PRIMARY_NAV_HREFS = [
  "/preview",
  "/preview/dashboard",
  "/preview/practice",
  "/preview/opportunities",
  "/preview/passport",
] as const;

export const WORKING_TODAY_LINKS = [
  {
    href: "/",
    title: "Live App Home",
    description: "Real Next.js + FastAPI authentication shell and health check.",
  },
  {
    href: "/login",
    title: "Auth, OTP & Consent Gate",
    description: "PostgreSQL 16 + RLS multi-tenant sign-in, Argon2id, HttpOnly refresh cookies, and DPDP consent.",
  },
  {
    href: "/student/dashboard",
    title: "Working Student MVP (Phase 2)",
    description: "Live Data Analyst goal budget, 24-item diagnostic save/resume, <=4-item daily plan, and Stage 2 checks.",
  },
  {
    href: "/university/dashboard",
    title: "Working University Portal (Phase 2)",
    description: "Live aggregate-only cohort analytics with n < 5 + differencing privacy suppression and cohort invites.",
  },
] as const;
