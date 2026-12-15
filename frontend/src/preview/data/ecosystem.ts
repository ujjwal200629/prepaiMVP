export interface ProjectWeekPlan {
  week: string;
  title: string;
  focus: string;
  milestones: { id: string; label: string }[];
}

export interface OpenSourcePath {
  id: string;
  title: string;
  url: string;
  description: string;
  healthExample: string;
}

export interface PassportSkillEntry {
  skill: string;
  stage: "Self-Reported" | "Learning Completed" | "Assessment Verified" | "Practically Demonstrated";
  confidenceExample: string;
  recencyExample: string;
  evidenceSource: string;
}

export interface MentorPresetQA {
  id: string;
  chipLabel: string;
  response: string;
  groundedSources: string[];
}

export interface AgentActivityEntry {
  id: string;
  agent: string;
  didWhat: string;
  sourceUsed: string;
  recommends: string;
  needsApproval: string;
  failureOrFallback: string;
}

export const MONTHLY_PROJECT_PLAN: ProjectWeekPlan[] = [
  {
    week: "Week 1",
    title: "Planning & Repo Setup",
    focus: "Define returns-reconciliation business questions, schema ER sketch, and clean repo hygiene.",
    milestones: [
      { id: "m-w1-1", label: "Define primary metric definitions & join keys in docs/METRICS.md" },
      { id: "m-w1-2", label: "Set up clean folder structure, .gitignore, and reproducible CSV seed sample" },
    ],
  },
  {
    week: "Week 2",
    title: "Core Implementation",
    focus: "Implement SQL anti-joins + pandas missing-value assertions across orders and returns tables.",
    milestones: [
      { id: "m-w2-1", label: "Handle NULL return_dates and duplicate shipment IDs in SQL staging views" },
      { id: "m-w2-2", label: "Push clean reconciliation SQL scripts with zero fan-out duplication" },
    ],
  },
  {
    week: "Week 3",
    title: "Advanced Features & Testing",
    focus: "Add rolling 7-day window metrics (LAG/DENSE_RANK) and row-count sanity assertions.",
    milestones: [
      { id: "m-w3-1", label: "Build cohort return-rate window query partitioned by warehouse city" },
      { id: "m-w3-2", label: "Add repeatable data-quality check script verifying totals match raw input" },
    ],
  },
  {
    week: "Week 4",
    title: "Documentation, Presentation & Defence",
    focus: "Executive BI layout, concise walkthrough README, and viva defence readiness.",
    milestones: [
      { id: "m-w4-1", label: "Create 1-page stakeholder summary deck answering root causes of return leaks" },
      { id: "m-w4-2", label: "Complete oral project defence check answering schema & trade-off questions" },
    ],
  },
];

export const PROJECT_MENTOR_FEEDBACK_EXAMPLE = {
  label: "example feedback",
  reviewer: "PrepAI Rubric Preview (Example)",
  summary:
    "Week 1 schema documentation clearly defines the order grain. Before marking Week 2 complete, verify whether partial refunds create two rows per order_id — add an explicit COUNT(DISTINCT order_id) check in your staging query.",
};

export const PROJECT_DEFENCE_QUESTIONS = [
  {
    question: "If a single order_id appears twice in returns, how does your query prevent double-counting net_inr?",
    exampleAnswer:
      "Example answer: Aggregate returns to one row per order_id inside a CTE before joining to orders, or assert uniqueness on the staging view first.",
  },
  {
    question: "Why did you pick median delivery delay alongside mean delay in Week 3?",
    exampleAnswer:
      "Example answer: A small number of stuck shipments skewed the arithmetic mean, so showing median + P90 reflects typical customer experience honestly.",
  },
];

export const OPEN_SOURCE_PATHS: OpenSourcePath[] = [
  {
    id: "oss-gh-py",
    title: "GitHub Good First Issues (Python Filter)",
    url: 'https://github.com/search?q=label%3A%22good+first+issue%22+language%3APython+state%3Aopen&type=issues',
    description: "Live open beginner issues across Python repositories directly on GitHub.",
    healthExample: "Illustrative health cue: check recent commit within 30 days & active maintainer review (Example).",
  },
  {
    id: "oss-topics",
    title: "GitHub Topic: good-first-issue",
    url: "https://github.com/topics/good-first-issue",
    description: "Curated topic directory of beginner-friendly open-source projects.",
    healthExample: "Illustrative health cue: look for CONTRIBUTING.md and passing CI checks (Example).",
  },
  {
    id: "oss-gfi-dev",
    title: "goodfirstissue.dev Directory",
    url: "https://goodfirstissue.dev",
    description: "Community index grouping curated starter tasks by language and maintainer activity.",
    healthExample: "Illustrative health cue: verify issue was not silently claimed in comments (Example).",
  },
  {
    id: "oss-upforgrabs",
    title: "Up For Grabs",
    url: "https://up-for-grabs.net",
    description: "Long-running open-source discovery directory with curated starter labels.",
    healthExample: "Illustrative health cue: prefer projects with deterministic test setup (Example).",
  },
];

export const HOW_TO_CONTRIBUTE_STEPS = [
  "1. Read CONTRIBUTING.md and run existing tests locally before touching code.",
  "2. Pick an unclaimed issue with clear reproduction steps and comment briefly.",
  "3. Work in a focused feature branch and add/update at least one unit test or doc example.",
  "4. Open a concise PR explaining what changed and how you verified it locally.",
  "5. Address maintainer review comments cleanly — never force-push unrequested changes.",
] as const;

export const PASSPORT_SKILLS: PassportSkillEntry[] = [
  {
    skill: "LEFT JOIN & Anti-Join Debugging",
    stage: "Assessment Verified",
    confidenceExample: "0.78 (Example)",
    recencyExample: "2 days ago (Example)",
    evidenceSource: "PrepAI original SQL scenario + viva prompt (Example record)",
  },
  {
    skill: "Retail Returns Warehouse Cleaning (pandas + SQL)",
    stage: "Practically Demonstrated",
    confidenceExample: "0.74 (Example)",
    recencyExample: "5 days ago (Example)",
    evidenceSource: "Week 1–2 project milestones + staging query check (Example record)",
  },
  {
    skill: "SQL Window Functions (ROW_NUMBER, LAG)",
    stage: "Learning Completed",
    confidenceExample: "0.35 (Example)",
    recencyExample: "4 days ago (Example)",
    evidenceSource: "Completed revision notes + preliminary short check (Example record)",
  },
  {
    skill: "Excel PivotTables & XLOOKUP",
    stage: "Learning Completed",
    confidenceExample: "0.40 (Example)",
    recencyExample: "9 days ago (Example)",
    evidenceSource: "Short concept check passed (Example record)",
  },
  {
    skill: "Power BI Executive Storytelling",
    stage: "Self-Reported",
    confidenceExample: "Unverified (Example)",
    recencyExample: "14 days ago (Example)",
    evidenceSource: "Self-reported during onboarding; scheduled for Week 4 project demo",
  },
];

export const MENTOR_PRESETS: MentorPresetQA[] = [
  {
    id: "mentor-sql",
    chipLabel: "Why am I struggling with SQL?",
    response:
      "Example response: Based on Asha's example records, SQL select/aggregation basics are solid, while mistakes happen specifically when right-table filters appear in WHERE during LEFT JOINs and when NULLs appear inside NOT IN subqueries. PrepAI will recommend completing today's 1 anti-join drill and checking the SQL Joins revision card before moving to window functions.",
    groundedSources: ["Diagnostic Record: SQL Joins gap (Example)", "Notes: LEFT vs INNER JOIN"],
  },
  {
    id: "mentor-next",
    chipLabel: "What should I learn next?",
    response:
      "Example response: PrepAI will recommend following this order today: (1) finish the SQL anti-join practice + 1-question viva defence, (2) run a 15-min scripted mock interview question, and (3) complete your Week 2 CSV return-order SQL staging milestone. Power BI storytelling sits right behind Week 2 so your dashboard sits on verified clean data.",
    groundedSources: ["Orchestrator Plan: 120-min Example Queue", "Project Week 2 Milestone"],
  },
  {
    id: "mentor-ready",
    chipLabel: "Am I ready for an internship?",
    response:
      "Example response: You already meet the spreadsheet hygiene requirement for the Supply Chain Analyst internship example, while one SQL join verification and one completed Week 2/4 portfolio artifact remain open. Rather than showing a fake percentage score, PrepAI shows the exact 2 items left to close before applying.",
    groundedSources: ["Opportunity Checklist: Supply Chain Intern (Example)", "Passport: Stage 3 & 4 records"],
  },
];

export const AGENT_ACTIVITY_LOG: AgentActivityEntry[] = [
  {
    id: "act-1",
    agent: "Content Intelligence (Agent 1)",
    didWhat: "Ranked SQL Join tutorials and PostgreSQL official docs by clarity & level.",
    sourceUsed: "Curated metadata table + YouTube search links (no transcript scraping).",
    recommends: "PrepAI will recommend starting with visual SQL join examples before docs.",
    needsApproval: "None (AUTOMATIC read/curate).",
    failureOrFallback: "No external fetch performed; serves pre-checked search URLs cleanly.",
  },
  {
    id: "act-2",
    agent: "Knowledge Synthesis (Agent 2)",
    didWhat: "Linked Asha's SQL join gap to worked example + 1-page cheat sheet.",
    sourceUsed: "Reviewed Data Analyst note seed + prerequisite graph.",
    recommends: "PrepAI will place the NULL-in-WHERE warning directly above today's SQL drill.",
    needsApproval: "None (AUTOMATIC revision prep).",
    failureOrFallback: "Live local LLM notes disabled; falls back cleanly to pre-written reviewed notes.",
  },
  {
    id: "act-3",
    agent: "Practice & Assessment (Agent 3)",
    didWhat: "Prepared an unseen anti-join SQL variation + viva follow-up card.",
    sourceUsed: "PrepAI original SQL bank concept + evidence stage guardrails.",
    recommends: "PrepAI will require viva reasoning in addition to query output before Stage 3.",
    needsApproval: "Stage upgrade requires deterministic check pass (CONTROLLED & audited).",
    failureOrFallback: "Live sandbox execution skipped in preview; displays pre-written example output.",
  },
  {
    id: "act-4",
    agent: "Opportunity Intelligence (Agent 4)",
    didWhat: "Matched example internship deadline in 5 days against Asha's eligibility checklist.",
    sourceUsed: "Verified-hub opportunity metadata + student skill evidence state.",
    recommends: "PrepAI will surface a deadline check card and list 1 missing SQL requirement.",
    needsApproval: "APPLY ACTION BLOCKED until student confirms Approval Required dialog.",
    failureOrFallback: "Handled external scholarship timeout example by keeping cached verified deadline link & flagging unverified status.",
  },
  {
    id: "act-5",
    agent: "Project & Open-Source (Agent 5)",
    didWhat: "Tracked Week 2 warehouse milestone and prepared rubric check reminder.",
    sourceUsed: "Project template milestones + read-only repo URL field.",
    recommends: "PrepAI will suggest adding a COUNT(DISTINCT order_id) assertion before Week 3.",
    needsApproval: "Publishing or editing any public GitHub repo is strictly APPROVAL REQUIRED.",
    failureOrFallback: "GitHub API write actions disabled by design; read-only link only.",
  },
  {
    id: "act-6",
    agent: "Voice Interview (Agent 6)",
    didWhat: "Queued 1 short Data Analyst SQL + project explanation prompt.",
    sourceUsed: "Scripted Data Analyst interview bank (accent/speed never scored).",
    recommends: "PrepAI will prompt for explicit microphone & speech-recognition consent first.",
    needsApproval: "Audio capture & Career Passport inclusion require explicit student consent.",
    failureOrFallback: "If browser speech recognition is unavailable or denied, falls back smoothly to typed-answer mode.",
  },
];
