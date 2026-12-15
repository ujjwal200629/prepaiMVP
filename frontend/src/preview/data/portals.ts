export interface ConceptCohortRow {
  cohortName: string;
  suppressed: boolean;
  diagnosticStartedLabel: string;
  readinessBandExample: string;
  projectProgressExample: string;
}

export interface ConceptSkillDistRow {
  pillar: string;
  needsFoundationExample: number;
  developingExample: number;
  verifiedExample: number;
}

export interface VerificationQueueItem {
  id: string;
  kind: "Question Item" | "Opportunity Entry" | "Curated Resource";
  title: string;
  submittedBy: string;
}

export const UNIVERSITY_CONCEPT_COHORTS: ConceptCohortRow[] = [
  {
    cohortName: "CSE Batch 2027 (Example Group)",
    suppressed: false,
    diagnosticStartedLabel: "22 of 30 completed baseline (Example)",
    readinessBandExample: "Band: 8 Foundation · 10 Developing · 4 Strong Baseline (Example)",
    projectProgressExample: "Week 2 in progress (Example)",
  },
  {
    cohortName: "DSAI Batch 2027 (Example Group)",
    suppressed: false,
    diagnosticStartedLabel: "18 of 24 completed baseline (Example)",
    readinessBandExample: "Band: 5 Foundation · 9 Developing · 4 Strong Baseline (Example)",
    projectProgressExample: "Week 2–3 active (Example)",
  },
  {
    cohortName: "ECE Batch 2027 (Complementary Suppression)",
    suppressed: true,
    diagnosticStartedLabel: "hidden to protect privacy",
    readinessBandExample: "hidden to protect privacy",
    projectProgressExample: "hidden to protect privacy",
  },
  {
    cohortName: "MECH Batch 2027 (Small Cohort n < 5)",
    suppressed: true,
    diagnosticStartedLabel: "hidden to protect privacy",
    readinessBandExample: "hidden to protect privacy",
    projectProgressExample: "hidden to protect privacy",
  },
];

export const UNIVERSITY_SKILL_DISTRIBUTION_EXAMPLE: ConceptSkillDistRow[] = [
  { pillar: "Spreadsheets", needsFoundationExample: 20, developingExample: 45, verifiedExample: 35 },
  { pillar: "SQL Joins & Queries", needsFoundationExample: 42, developingExample: 40, verifiedExample: 18 },
  { pillar: "Python & pandas", needsFoundationExample: 35, developingExample: 45, verifiedExample: 20 },
  { pillar: "BI Storytelling", needsFoundationExample: 50, developingExample: 35, verifiedExample: 15 },
];

export const ADMIN_TENANT_EXAMPLES = [
  { slug: "horizon-demo-uni", name: "Horizon Demo University (Fictional)", status: "Synthetic Preview", rls: "FORCE RLS" },
  { slug: "kaveri-eng-college", name: "Kaveri Engineering College (Fictional)", status: "Pilot Candidate Example", rls: "FORCE RLS" },
  { slug: "prepai-platform", name: "Reserved Platform Tenant", status: "Super Admin Only", rls: "MFA Gate (Pre-Pilot)" },
] as const;

export const ADMIN_VERIFICATION_QUEUE: VerificationQueueItem[] = [
  {
    id: "vq-1",
    kind: "Question Item",
    title: "SQL Anti-Join with NULL return_id edge case (DRAFT seed item)",
    submittedBy: "Content Authoring Pipeline",
  },
  {
    id: "vq-2",
    kind: "Opportunity Entry",
    title: "Example Civic Data & Governance Fellowship (Verify official source link & cutoff)",
    submittedBy: "Opportunity Curation Queue",
  },
  {
    id: "vq-3",
    kind: "Curated Resource",
    title: "PostgreSQL Window Functions Official Tutorial",
    submittedBy: "Content Intelligence Queue",
  },
];

export const ADMIN_AGENT_CONFIG_ROWS = [
  { agent: "Content Intelligence", mode: "AUTOMATIC", detail: "Ranks official & search links; zero scraping." },
  { agent: "Knowledge Synthesis", mode: "AUTOMATIC (Human Reviewed)", detail: "Pre-generated notes stored as DRAFT until approved." },
  { agent: "Practice & Assessment", mode: "CONTROLLED", detail: "Deterministic SQL result checks; Stage 3/4 gated." },
  { agent: "Opportunity Intelligence", mode: "APPROVAL REQUIRED (Apply)", detail: "Human verification flag required before publishing." },
  { agent: "Project & Open-Source", mode: "APPROVAL REQUIRED (Repo Writes)", detail: "Read-only GitHub link-in; no auto commits." },
  { agent: "Voice Interview", mode: "CONSENT REQUIRED", detail: "Web Speech opt-in; accent/speed never scored." },
] as const;

export const ADMIN_ILLUSTRATIVE_AI_COSTS = [
  { item: "Offline Note & Question Draft Generation (Pre-reviewed)", estimateExample: "Example: ~5–15 INR / active student / mo" },
  { item: "Short Grounded Mentor Queries", estimateExample: "Example: ~5–25 INR / active student / mo" },
  { item: "Deterministic SQL Grading, Planner & Analytics", estimateExample: "0 INR LLM cost (runs deterministically)" },
] as const;

export const ADMIN_AUDIT_LOG_EXAMPLES = [
  { time: "Today 09:14 (Example)", actor: "university_admin", action: "invite_sent", scope: "CSE Batch 2027 (cohort-scoped)" },
  { time: "Today 08:42 (Example)", actor: "orchestrator_engine", action: "daily_plan_ordered", scope: "Asha Verma (SQL gap priority)" },
  { time: "Yesterday 18:10 (Example)", actor: "super_admin", action: "content_approval_checked", scope: "Catalog remains DRAFT pre-signoff" },
] as const;
