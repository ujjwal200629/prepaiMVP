export interface ProjectWeekItem {
  week: string;
  title: string;
  focus: string;
  milestones: { id: string; text: string }[];
}

export const MONTHLY_PROJECT_DATA = {
  title: "Supply Chain Returns & Delivery Analysis",
  subtitle: "Monthly Data Analyst build demonstrating real SQL joins, data cleaning, and KPI clarity",
  weeks: [
    {
      week: "Week 1",
      title: "Schema & Repo Setup",
      focus: "Define metric boundaries and grain before writing aggregations.",
      milestones: [
        { id: "pw-1", text: "Document order_id vs return_id join grain in README.md" },
        { id: "pw-2", text: "Preserve postal codes and SKU IDs as text fields on CSV import" },
      ],
    },
    {
      week: "Week 2",
      title: "SQL Joins & Cleaning",
      focus: "Eliminate silent duplicate row inflation on partial refunds.",
      milestones: [
        { id: "pw-3", text: "Handle NULL return_dates cleanly inside staging SQL views" },
        { id: "pw-4", text: "Verify total net_inr stays unchanged before and after LEFT JOIN" },
      ],
    },
    {
      week: "Week 3",
      title: "Window Metrics & Checks",
      focus: "Compute rolling warehouse trends and sanity assertions.",
      milestones: [
        { id: "pw-5", text: "Build city-level 7-day rolling return queries with window functions" },
        { id: "pw-6", text: "Add python assertion script flagging unexpected null spikes" },
      ],
    },
    {
      week: "Week 4",
      title: "Storytelling & Defence",
      focus: "Turn queries into concise operational recommendations.",
      milestones: [
        { id: "pw-7", text: "Design clean 3-KPI executive Power BI summary page" },
        { id: "pw-8", text: "Practise explaining schema trade-offs in oral defence" },
      ],
    },
  ] as ProjectWeekItem[],
  feedbackPanel: {
    heading: "Scripted milestone review note",
    detail:
      "Your Week 1 schema documentation cleanly separates shipped orders from refund rows. Before wrapping Week 2, add an explicit COUNT(DISTINCT order_id) check in the SQL view so partial refunds never double-count net revenue.",
  },
  defenceQuestions: [
    {
      q: "If one order receives two partial refunds, how does your SQL view prevent counting order revenue twice?",
      a: "Pre-aggregate refund amounts per order_id inside a CTE before joining to the orders header table.",
    },
    {
      q: "Why did you pair median delivery delay with P90 delay in Week 3?",
      a: "Outlier stalled shipments distort the arithmetic average, so median plus P90 reflects normal operations clearly.",
    },
  ],
};

export const OPEN_SOURCE_DIRECTORY_LINKS = [
  {
    id: "oss-gh-py",
    title: "GitHub Good First Issues — Python",
    description: "Live open beginner tasks filtered for Python repositories.",
    url: 'https://github.com/search?q=label%3A%22good+first+issue%22+language%3APython+state%3Aopen&type=issues',
  },
  {
    id: "oss-gh-topic",
    title: "GitHub Topic: good-first-issue",
    description: "Curated topic directory of beginner-friendly open repositories.",
    url: "https://github.com/topics/good-first-issue",
  },
  {
    id: "oss-gfi",
    title: "goodfirstissue.dev",
    description: "Directory highlighting active beginner issues across popular tools.",
    url: "https://goodfirstissue.dev",
  },
  {
    id: "oss-ufg",
    title: "Up For Grabs",
    description: "Long-running index of curated starter issues sorted by project and tag.",
    url: "https://up-for-grabs.net",
  },
] as const;

export const HOW_TO_CONTRIBUTE_STEPS = [
  {
    title: "Check activity",
    detail: "Confirm recent maintainer commits and read CONTRIBUTING.md first.",
    state: "done" as const,
  },
  {
    title: "Reproduce locally",
    detail: "Run existing tests cleanly before changing a single line.",
    state: "current" as const,
  },
  {
    title: "Focused branch",
    detail: "Keep changes narrow and pair them with a clear test or doc update.",
    state: "upcoming" as const,
  },
  {
    title: "Clean pull request",
    detail: "Explain what changed, how you tested it, and respond calmly to review.",
    state: "upcoming" as const,
  },
];

export interface PassportSkillRecord {
  name: string;
  level: "Demonstrated" | "Assessment verified" | "Learning completed" | "Claimed";
  units: number; // 1..4 subtle bar indicator
  sourceNote: string;
}

export const PASSPORT_SKILL_GROUPS: {
  level: PassportSkillRecord["level"];
  description: string;
  items: PassportSkillRecord[];
}[] = [
  {
    level: "Demonstrated",
    description: "Applied inside multi-week project milestones with documented code checks.",
    items: [
      {
        name: "CSV Schema Hygiene & Duplicate Detection",
        level: "Demonstrated",
        units: 4,
        sourceNote: "Supply Chain Returns Week 1–2 project milestone",
      },
    ],
  },
  {
    level: "Assessment verified",
    description: "Passed unseen SQL query verification with reasoning explanation.",
    items: [
      {
        name: "LEFT JOIN & Anti-Join Debugging",
        level: "Assessment verified",
        units: 3,
        sourceNote: "PrepAI original SQL assessment check",
      },
      {
        name: "Excel Formulas & PivotTables",
        level: "Assessment verified",
        units: 3,
        sourceNote: "Structured formula & lookup check",
      },
    ],
  },
  {
    level: "Learning completed",
    description: "Reviewed notes and finished preliminary concept checks.",
    items: [
      {
        name: "SQL Window Functions (ROW_NUMBER, LAG)",
        level: "Learning completed",
        units: 2,
        sourceNote: "Completed Learn module and revision sheet",
      },
      {
        name: "Python & pandas GroupBy",
        level: "Learning completed",
        units: 2,
        sourceNote: "Practised aggregation patterns",
      },
    ],
  },
  {
    level: "Claimed",
    description: "Self-reported during onboarding; not yet tested or demonstrated.",
    items: [
      {
        name: "Power BI Dashboard Storytelling",
        level: "Claimed",
        units: 1,
        sourceNote: "Scheduled for Week 4 project deliverable",
      },
    ],
  },
];

export const FLOATING_ASK_CHIPS = [
  {
    id: "ask-next",
    question: "What should I learn next?",
    answer:
      "Recommended for you: finish your Week 2 SQL duplicate-shipment check, run the Orders With No Return Event practice task, and then step into SQL window functions.",
  },
  {
    id: "ask-sql",
    question: "Why is SQL hard for me?",
    answer:
      "Matched to your profile: your filtering and grouping syntax is clean, while errors show up when right-table conditions move from ON into WHERE on a LEFT JOIN or when NULL values enter NOT IN.",
  },
  {
    id: "ask-intern",
    question: "Am I ready for an internship?",
    answer:
      "Based on your profile checklist: Excel hygiene is verified and your summer project is underway. Completing one SQL anti-join verification check and Week 2 milestones closes the remaining items for summer analyst applications.",
  },
] as const;
