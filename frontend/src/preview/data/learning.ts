export interface ContentTopic {
  id: string;
  title: string;
  pillar: "SQL" | "Spreadsheets" | "Python Basics" | "BI & Dashboards";
  whyChosen: string;
  resources: {
    id: string;
    title: string;
    source: string;
    url: string;
    level: "Beginner" | "Intermediate";
    durationExample: string;
    clarityExample: string;
    recencyExample: string;
    isPrimaryPick?: boolean;
    pickReason: string;
  }[];
}

export interface NoteTopic {
  id: string;
  title: string;
  pillar: string;
  definitions: { term: string; text: string }[];
  syntax: string;
  workedExample: {
    scenario: string;
    query: string;
    outputColumns: string[];
    outputRows: string[][];
    takeaway: string;
  };
  commonMistakes: string[];
  interviewPoints: string[];
  revisionSheet: {
    rule: string;
    whenToUse: string;
  }[];
  tutorPresets: {
    chip: "Explain simpler" | "Real-world example" | "Interview answer";
    response: string;
  }[];
}

export interface ExternalPracticeLink {
  id: string;
  platform: string;
  title: string;
  url: string;
  topicTag: string;
  note: string;
}

export const CONTENT_TOPICS: ContentTopic[] = [
  {
    id: "topic-sql-joins",
    title: "SQL Joins & Filtering Logic",
    pillar: "SQL",
    whyChosen:
      "PrepAI will recommend SQL join mechanics first because Asha's baseline gap centered on preserving unmatched rows with LEFT JOIN and avoiding accidental INNER filtering in WHERE clauses.",
    resources: [
      {
        id: "res-yt-joins",
        title: "YouTube Search: SQL joins tutorial",
        source: "YouTube Search Results",
        url: "https://www.youtube.com/results?search_query=SQL+joins+tutorial",
        level: "Beginner",
        durationExample: "~20 min search pick (Example)",
        clarityExample: "High visual clarity (Example rating)",
        recencyExample: "Live search results",
        isPrimaryPick: true,
        pickReason: "Starts with visual Venn-to-row diagrams before multi-table join keys.",
      },
      {
        id: "res-pg-joins",
        title: "PostgreSQL Official Tutorial: Joins Between Tables",
        source: "PostgreSQL Docs",
        url: "https://www.postgresql.org/docs/current/tutorial-join.html",
        level: "Beginner",
        durationExample: "~15 min read (Example)",
        clarityExample: "Concise syntax reference (Example rating)",
        recencyExample: "Current Postgres docs",
        pickReason: "Exact PostgreSQL join syntax used in PrepAI SQL drills.",
      },
    ],
  },
  {
    id: "topic-sql-windows",
    title: "SQL Window Functions (ROW_NUMBER, LAG)",
    pillar: "SQL",
    whyChosen:
      "PrepAI will sequence window functions immediately after GROUP BY so Asha can rank categories and compute period-over-period revenue deltas without collapsing row grain.",
    resources: [
      {
        id: "res-yt-windows",
        title: "YouTube Search: SQL window functions tutorial",
        source: "YouTube Search Results",
        url: "https://www.youtube.com/results?search_query=SQL+window+functions+tutorial",
        level: "Intermediate",
        durationExample: "~25 min search pick (Example)",
        clarityExample: "Step-by-step OVER() demos (Example rating)",
        recencyExample: "Live search results",
        isPrimaryPick: true,
        pickReason: "Builds intuition around PARTITION BY vs GROUP BY row granularity.",
      },
    ],
  },
  {
    id: "topic-pandas",
    title: "Python & pandas DataFrames Basics",
    pillar: "Python Basics",
    whyChosen:
      "PrepAI will focus pandas time on filtering, missing-value handling, and groupby aggregation directly relevant to Asha's Week 2 CSV cleaning milestone.",
    resources: [
      {
        id: "res-yt-pandas",
        title: "YouTube Search: pandas basics data analysis",
        source: "YouTube Search Results",
        url: "https://www.youtube.com/results?search_query=pandas+basics+data+analysis",
        level: "Beginner",
        durationExample: "~25 min search pick (Example)",
        clarityExample: "Applied notebook walk-through (Example rating)",
        recencyExample: "Live search results",
        isPrimaryPick: true,
        pickReason: "Covers practical tabular transforms instead of generic Python OOP.",
      },
      {
        id: "res-pd-10min",
        title: "pandas Official Guide: 10 Minutes to pandas",
        source: "pandas Docs",
        url: "https://pandas.pydata.org/docs/user_guide/10min.html",
        level: "Beginner",
        durationExample: "~15 min read (Example)",
        clarityExample: "Official concise API tour (Example rating)",
        recencyExample: "Current pandas docs",
        pickReason: "Trustworthy syntax reference for Series, DataFrame selection, and GroupBy.",
      },
    ],
  },
  {
    id: "topic-powerbi",
    title: "BI Storytelling & Power BI Dashboards",
    pillar: "BI & Dashboards",
    whyChosen:
      "PrepAI will recommend dashboard layout hierarchy right before Asha's Week 4 project presentation so KPIs answer business questions clearly.",
    resources: [
      {
        id: "res-yt-pbi",
        title: "YouTube Search: Power BI dashboard tutorial",
        source: "YouTube Search Results",
        url: "https://www.youtube.com/results?search_query=Power+BI+dashboard+tutorial",
        level: "Intermediate",
        durationExample: "~30 min search pick (Example)",
        clarityExample: "End-to-end visual walk-through (Example rating)",
        recencyExample: "Live search results",
        isPrimaryPick: true,
        pickReason: "Demonstrates slicer hierarchy, KPI cards, and chart selection trade-offs.",
      },
    ],
  },
  {
    id: "topic-excel",
    title: "Spreadsheets & Excel PivotTables",
    pillar: "Spreadsheets",
    whyChosen:
      "PrepAI will keep PivotTables in quick rotation for fast stakeholder slicing and ad-hoc cohort sanity checks.",
    resources: [
      {
        id: "res-yt-excel",
        title: "YouTube Search: Excel pivot tables tutorial",
        source: "YouTube Search Results",
        url: "https://www.youtube.com/results?search_query=Excel+pivot+tables+tutorial",
        level: "Beginner",
        durationExample: "~15 min search pick (Example)",
        clarityExample: "Hands-on sheet demo (Example rating)",
        recencyExample: "Live search results",
        isPrimaryPick: true,
        pickReason: "Reinforces calculated columns, rows vs values, and quick anomaly checks.",
      },
    ],
  },
];

export const NOTE_TOPICS: NoteTopic[] = [
  {
    id: "note-joins",
    title: "SQL Joins & Anti-Join Patterns",
    pillar: "SQL Core",
    definitions: [
      {
        term: "INNER JOIN",
        text: "Returns only rows where the join condition matches in both tables.",
      },
      {
        term: "LEFT JOIN (LEFT OUTER JOIN)",
        text: "Keeps every row from the left table and fills unmatched right-table columns with NULL.",
      },
      {
        term: "Anti-Join (LEFT JOIN + IS NULL)",
        text: "Finds rows in the left table with zero matching records in the right table.",
      },
    ],
    syntax: `SELECT o.order_id, o.customer_id, r.return_id
FROM orders AS o
LEFT JOIN returns AS r
  ON r.order_id = o.order_id
WHERE r.return_id IS NULL;`,
    workedExample: {
      scenario: "Orders table has rows (101, 102, 103); Returns table has only (order_id=102). Find non-returned orders.",
      query: `SELECT o.order_id, o.amount_inr
FROM orders o
LEFT JOIN returns r ON r.order_id = o.order_id
WHERE r.order_id IS NULL
ORDER BY o.order_id;`,
      outputColumns: ["order_id", "amount_inr"],
      outputRows: [
        ["101", "1250"],
        ["103", "890"],
      ],
      takeaway: "Order 102 matched in returns so r.order_id was non-NULL and filtered out; 101 and 103 stayed with r.order_id IS NULL.",
    },
    commonMistakes: [
      "Placing a right-table filter (like r.status = 'VALID') in WHERE turns a LEFT JOIN back into an INNER JOIN.",
      "Joining on a non-unique key without checking grain duplicates revenue totals (many-to-many blow-up).",
      "Writing r.order_id = NULL instead of r.order_id IS NULL (in SQL, NULL = NULL evaluates to UNKNOWN).",
    ],
    interviewPoints: [
      "Always explain row counts before vs after a join to show you guard against fan-out duplication.",
      "Contrast LEFT JOIN + IS NULL with NOT EXISTS when the right column could contain NULL values.",
    ],
    revisionSheet: [
      { rule: "Keep all left rows + unmatched NULLs", whenToUse: "LEFT JOIN; move right-table predicates into ON." },
      { rule: "Find missing records in child table", whenToUse: "LEFT JOIN ... WHERE child.pk IS NULL (or NOT EXISTS)." },
      { rule: "Preserve join grain sanity check", whenToUse: "Compare COUNT(*) before & after JOIN against primary keys." },
      { rule: "Compare against NULL safely", whenToUse: "Use IS NULL / IS NOT NULL / COALESCE(), never '='." },
    ],
    tutorPresets: [
      {
        chip: "Explain simpler",
        response:
          "Example response: Imagine an attendance sheet of all enrolled students on the left, and a quiz-submissions sheet on the right. INNER JOIN shows only students who submitted. LEFT JOIN keeps every student and leaves quiz columns blank (NULL) for anyone who has not submitted yet.",
      },
      {
        chip: "Real-world example",
        response:
          "Example response: In an e-commerce warehouse audit, Finance asks 'Which shipped orders had zero payment settlement rows?' Doing orders LEFT JOIN settlements WHERE settlements.order_id IS NULL surfaces missing payouts immediately.",
      },
      {
        chip: "Interview answer",
        response:
          "Example response: 'Putting a filter on the right table inside WHERE removes rows where the right side is NULL, silently converting a LEFT JOIN into an INNER JOIN. When I want to filter optional right-side records while keeping all left-table rows, I place that condition inside the ON clause instead.'",
      },
    ],
  },
];

export const EXTERNAL_PRACTICE_LINKS: ExternalPracticeLink[] = [
  {
    id: "ext-lc-db",
    platform: "LeetCode",
    title: "Database / SQL Problemset (includes Second Highest Salary, Combine Two Tables, Department Highest Salary)",
    url: "https://leetcode.com/problemset/database/",
    topicTag: "SQL",
    note: "Official LeetCode Database problemset hub. Note: LeetCode uses browser anti-bot checks, so automated scripts may receive HTTP 403 while desktop browsers open cleanly.",
  },
  {
    id: "ext-hr-sql",
    platform: "HackerRank",
    title: "HackerRank SQL Domain",
    url: "https://www.hackerrank.com/domains/sql",
    topicTag: "SQL",
    note: "Structured Select, Join, and Aggregation tracks.",
  },
  {
    id: "ext-kaggle-learn",
    platform: "Kaggle",
    title: "Kaggle Learn (Intro to SQL & pandas micro-tracks)",
    url: "https://www.kaggle.com/learn/",
    topicTag: "SQL & Python",
    note: "Interactive notebook exercises.",
  },
  {
    id: "ext-sqlbolt",
    platform: "SQLBolt",
    title: "SQLBolt Interactive SQL Lessons",
    url: "https://sqlbolt.com",
    topicTag: "SQL",
    note: "Browser-based JOIN and GROUP BY step-by-step practice.",
  },
  {
    id: "ext-pgex",
    platform: "PGExercises",
    title: "PostgreSQL Exercises",
    url: "https://pgexercises.com",
    topicTag: "PostgreSQL",
    note: "Schema-driven PostgreSQL join and window practice.",
  },
];

export const ORIGINAL_SQL_ASSESSMENT = {
  title: "Orders With No Return Event Within 14 Days (Example Original Item)",
  scenarioPrompt:
    "Given tables orders(order_id, city, order_date, net_inr) and returns(return_id, order_id, return_date), write a PostgreSQL query returning city and unreturned_order_count for orders delivered before 2026-11-01 that have zero rows in returns, ordered by city ASC.",
  starterSql: `SELECT o.city,
       COUNT(*) AS unreturned_order_count
FROM orders AS o
LEFT JOIN returns AS r
  ON r.order_id = o.order_id
WHERE o.order_date < '2026-11-01'
  AND r.return_id IS NULL
GROUP BY o.city
ORDER BY o.city ASC;`,
  simulatedOutput: {
    columns: ["city", "unreturned_order_count"],
    rows: [
      ["Bengaluru", "14"],
      ["Hyderabad", "9"],
      ["Pune", "11"],
    ],
  },
  vivaPrompt:
    "Why is checking `r.return_id IS NULL` safer here than `WHERE o.order_id NOT IN (SELECT order_id FROM returns)` if `returns.order_id` can ever contain a NULL?",
  vivaExpectedReasoning:
    "Example reasoning: If a subquery returns even one NULL, SQL's `NOT IN (...)` evaluates every comparison to UNKNOWN and outputs zero rows, whereas `LEFT JOIN ... WHERE r.return_id IS NULL` or `NOT EXISTS` handles NULLs safely.",
};

export const FOUR_EVIDENCE_STAGES_INFO = [
  {
    stage: "1. Self-Reported",
    meaning: "Student claims familiarity or completed external links (e.g., LeetCode/YouTube).",
    rule: "Never displayed as verified ability.",
  },
  {
    stage: "2. Learning Completed",
    meaning: "Studied PrepAI notes and passed a short concept check.",
    rule: "Preliminary check only — excluded from employer verification.",
  },
  {
    stage: "3. Assessment Verified",
    meaning: "Completed unseen original sandboxed SQL problem variations + viva defence without external copy.",
    rule: "Requires deterministic result-set checks (planned Phase 3).",
  },
  {
    stage: "4. Practically Demonstrated",
    meaning: "Built multi-week portfolio project milestone with repo review and oral defence.",
    rule: "Backed by artifact & rubric record (planned Phase 3/4).",
  },
] as const;
