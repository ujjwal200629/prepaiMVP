export type LearnPillarId = "excel" | "sql" | "python" | "powerbi";

export interface LearnPillarData {
  id: LearnPillarId;
  name: string;
  stepState: "done" | "current" | "upcoming";
  stepDetail: string;
  resources: {
    id: string;
    title: string;
    source: string;
    level: "Beginner" | "Intermediate";
    duration: string;
    whyForYou: string;
    url: string;
  }[];
  noteSummary: {
    title: string;
    definitions: { term: string; text: string }[];
    syntax: string;
    workedPrompt: string;
    workedColumns: string[];
    workedRows: string[][];
    mistakes: string[];
    quickRevision: { rule: string; detail: string }[];
  };
  inlineAskChips: {
    id: string;
    question: string;
    answer: string;
  }[];
}

export const LEARN_PILLARS: LearnPillarData[] = [
  {
    id: "excel",
    name: "Excel",
    stepState: "done",
    stepDetail: "Cleaning, lookups, PivotTables",
    resources: [
      {
        id: "res-ex-1",
        title: "YouTube Search: Excel pivot tables & XLOOKUP tutorial",
        source: "YouTube Search",
        level: "Beginner",
        duration: "20 min",
        whyForYou: "Recommended for you to keep PivotTable slicing fast for quick cohort checks.",
        url: "https://www.youtube.com/results?search_query=Excel+pivot+tables+tutorial",
      },
      {
        id: "res-ex-2",
        title: "Microsoft Support: XLOOKUP & conditional formulas",
        source: "Microsoft Docs",
        level: "Beginner",
        duration: "15 min",
        whyForYou: "Clean official syntax reference without bloated walkthroughs.",
        url: "https://support.microsoft.com/en-us/office/xlookup-function-b7fd680e-6d10-43e6-84f9-88eae8bf5929",
      },
    ],
    noteSummary: {
      title: "Excel Hygiene: Lookups & PivotTables",
      definitions: [
        { term: "TRIM + CLEAN", text: "Strips leading spaces and non-printable characters from vendor CSV exports." },
        { term: "XLOOKUP", text: "Matches keys across tables cleanly with explicit fallback text when missing." },
      ],
      syntax: `=XLOOKUP(A2, Customers[ID], Customers[City], "Unknown")`,
      workedPrompt: "Standardize postal codes imported as numeric strings before running PivotTable sums:",
      workedColumns: ["raw_pin", "cleaned_text_pin", "city"],
      workedRows: [
        ["110001", "110001", "New Delhi"],
        ["011001", "011001", "Meerut"],
      ],
      mistakes: [
        "Opening CSVs directly drops leading zeros on postal or employee IDs.",
        "Leaving blank subtotal rows inside source ranges breaks PivotTable auto-detection.",
      ],
      quickRevision: [
        { rule: "Keep IDs as Text on import", detail: "Use Power Query / Get Data so leading zeros stay intact." },
        { rule: "Explicit missing-key fallback", detail: "Always set XLOOKUP's 4th argument instead of raw #N/A." },
      ],
    },
    inlineAskChips: [
      {
        id: "ex-ask-1",
        question: "Explain simpler",
        answer: "Matched to your profile: treat Excel columns like strict database fields — IDs stay text, dates stay ISO dates, and amounts stay numeric.",
      },
      {
        id: "ex-ask-2",
        question: "Real-world use",
        answer: "Finance teams often send raw monthly exports; running TRIM + explicit lookup checks catches silent blank keys before reporting.",
      },
      {
        id: "ex-ask-3",
        question: "Interview angle",
        answer: "Highlight XLOOKUP vs VLOOKUP resilience to inserted columns and how PivotTables validate row totals rapidly.",
      },
    ],
  },
  {
    id: "sql",
    name: "SQL",
    stepState: "current",
    stepDetail: "Joins, NULL logic, window functions",
    resources: [
      {
        id: "res-sql-1",
        title: "YouTube Search: SQL joins tutorial",
        source: "YouTube Search",
        level: "Beginner",
        duration: "25 min",
        whyForYou: "Recommended for you first to lock down LEFT JOIN vs WHERE predicate placement.",
        url: "https://www.youtube.com/results?search_query=SQL+joins+tutorial",
      },
      {
        id: "res-sql-2",
        title: "PostgreSQL Official Docs: Joins & Window Functions",
        source: "PostgreSQL Docs",
        level: "Intermediate",
        duration: "20 min",
        whyForYou: "Exact dialect used in PrepAI's original SQL assessments.",
        url: "https://www.postgresql.org/docs/current/tutorial-join.html",
      },
      {
        id: "res-sql-3",
        title: "YouTube Search: SQL window functions tutorial",
        source: "YouTube Search",
        level: "Intermediate",
        duration: "25 min",
        whyForYou: "Next up once anti-joins are clear — builds ranking without collapsing rows.",
        url: "https://www.youtube.com/results?search_query=SQL+window+functions+tutorial",
      },
    ],
    noteSummary: {
      title: "SQL Joins & NULL-Safe Anti-Joins",
      definitions: [
        { term: "LEFT JOIN", text: "Retains every left-table row and populates NULL for missing right-side columns." },
        { term: "Anti-Join", text: "LEFT JOIN ... WHERE right.pk IS NULL returns records absent from the child table." },
      ],
      syntax: `SELECT o.city, COUNT(*) AS unreturned_count
FROM orders AS o
LEFT JOIN returns AS r ON r.order_id = o.order_id
WHERE r.return_id IS NULL
GROUP BY o.city;`,
      workedPrompt: "Find orders 101..103 that lack any row in returns (order 102 returned):",
      workedColumns: ["order_id", "city", "return_id"],
      workedRows: [
        ["101", "Meerut", "NULL"],
        ["103", "Noida", "NULL"],
      ],
      mistakes: [
        "Filtering right-table values inside WHERE drops unmatched NULL rows and mimics an INNER JOIN.",
        "Using NOT IN when the subquery contains even one NULL silently returns zero rows.",
      ],
      quickRevision: [
        { rule: "Keep optional child predicates in ON", detail: "Never filter right-table non-null status inside WHERE on a LEFT JOIN." },
        { rule: "Verify join grain with COUNT(*)", detail: "Pre-aggregate child tables to 1 row per key before joining to order headers." },
      ],
    },
    inlineAskChips: [
      {
        id: "sql-ask-1",
        question: "Explain simpler",
        answer: "Matched to your profile: imagine a class roster on the left and fee receipts on the right. Filtering receipt status inside WHERE throws away everyone who hasn't paid yet.",
      },
      {
        id: "sql-ask-2",
        question: "Real-world use",
        answer: "Your Week 2 Supply Chain Returns project uses LEFT JOIN + IS NULL to reconcile delivered shipments missing refund audit entries.",
      },
      {
        id: "sql-ask-3",
        question: "Interview angle",
        answer: "Interviewers ask why a LEFT JOIN returned fewer rows than the left table — immediately check WHERE clauses and NULL semantics.",
      },
    ],
  },
  {
    id: "python",
    name: "Python",
    stepState: "upcoming",
    stepDetail: "pandas DataFrames, cleaning, groupby",
    resources: [
      {
        id: "res-py-1",
        title: "YouTube Search: pandas basics data analysis",
        source: "YouTube Search",
        level: "Beginner",
        duration: "25 min",
        whyForYou: "Recommended for automating repetitive CSV cleaning checks.",
        url: "https://www.youtube.com/results?search_query=pandas+basics+data+analysis",
      },
      {
        id: "res-py-2",
        title: "pandas Official Guide: 10 Minutes to pandas",
        source: "pandas Docs",
        level: "Beginner",
        duration: "15 min",
        whyForYou: "Concise official lookup for DataFrame filtering and groupby aggregations.",
        url: "https://pandas.pydata.org/docs/user_guide/10min.html",
      },
    ],
    noteSummary: {
      title: "Python & pandas Cleaning Checks",
      definitions: [
        { term: "dtype=str on read_csv", text: "Preserves leading-zero identifiers cleanly on ingestion." },
        { term: "groupby().agg()", text: "Computes grouped counts, medians, and sums cleanly without loops." },
      ],
      syntax: `df = pd.read_csv("orders.csv", dtype={"pin_code": "string"})
summary = df.groupby("city", as_index=False)["net_inr"].agg(["count", "median"])`,
      workedPrompt: "Compare raw duplicate count before and after deduplicating by order_id:",
      workedColumns: ["stage", "row_count"],
      workedRows: [
        ["raw_import", "1240"],
        ["deduplicated_order_id", "1218"],
      ],
      mistakes: [
        "Mutating slices without .copy() triggers SettingWithCopyWarning bugs.",
        "Dropping all rows with dropna() without checking which column caused loss.",
      ],
      quickRevision: [
        { rule: "Always log rows before vs after drop_duplicates", detail: "Makes silent data loss visible immediately." },
        { rule: "Prefer vectorized masks over iterrows", detail: "Cleaner, faster, and less error-prone on medium tables." },
      ],
    },
    inlineAskChips: [
      {
        id: "py-ask-1",
        question: "Explain simpler",
        answer: "Recommended for you: think of a DataFrame like a programmable Excel table where every transform stays repeatable.",
      },
      {
        id: "py-ask-2",
        question: "Real-world use",
        answer: "Automates weekly cleaning pipelines when vendor spreadsheets change headers or casing.",
      },
      {
        id: "py-ask-3",
        question: "Interview angle",
        answer: "Be ready to explain merge() grain validation (validate='many_to_one') in pandas.",
      },
    ],
  },
  {
    id: "powerbi",
    name: "Power BI",
    stepState: "upcoming",
    stepDetail: "Data modeling, DAX basics, KPI hierarchy",
    resources: [
      {
        id: "res-pbi-1",
        title: "YouTube Search: Power BI dashboard tutorial",
        source: "YouTube Search",
        level: "Intermediate",
        duration: "30 min",
        whyForYou: "Recommended ahead of Week 4 project storytelling.",
        url: "https://www.youtube.com/results?search_query=Power+BI+dashboard+tutorial",
      },
      {
        id: "res-pbi-2",
        title: "Microsoft Learn: Visualization types in Power BI",
        source: "Microsoft Learn",
        level: "Beginner",
        duration: "15 min",
        whyForYou: "Helps pick unambiguous charts for trend vs distribution views.",
        url: "https://learn.microsoft.com/en-us/power-bi/visuals/power-bi-visualization-types-for-reports-and-q-and-a",
      },
    ],
    noteSummary: {
      title: "BI Data Modeling & Visual Clarity",
      definitions: [
        { term: "Star Schema", text: "One central fact table linked cleanly to clean dimension tables (Date, City, SKU)." },
        { term: "KPI Hierarchy", text: "Top summary metrics first, followed by trend context and drill-down tables." },
      ],
      syntax: `Return Rate = DIVIDE(COUNTROWS(Returns), COUNTROWS(Orders), 0)`,
      workedPrompt: "Arrange executive return-rate KPIs cleanly without overloaded dual axes:",
      workedColumns: ["section", "visual_choice"],
      workedRows: [
        ["Top Row", "3 headline KPI cards + period delta"],
        ["Bottom Row", "Bar chart by warehouse + exception table"],
      ],
      mistakes: [
        "Using pie charts with more than 4 categories or raw unformatted decimals.",
        "Building bidirectional cross-filtering across large flat tables without testing filter flow.",
      ],
      quickRevision: [
        { rule: "Use DIVIDE() over raw '/'", detail: "Prevents divide-by-zero errors on filtered empty slices." },
        { rule: "One clear takeaway per chart", detail: "Label units and baseline comparisons right in titles." },
      ],
    },
    inlineAskChips: [
      {
        id: "pbi-ask-1",
        question: "Explain simpler",
        answer: "Recommended for you: start every dashboard with the exact decision it informs, not every column available.",
      },
      {
        id: "pbi-ask-2",
        question: "Real-world use",
        answer: "Operations managers scan KPI cards in 10 seconds before drilling into city exceptions.",
      },
      {
        id: "pbi-ask-3",
        question: "Interview angle",
        answer: "Explain why a clean Star Schema outperforms a single giant flattened spreadsheet.",
      },
    ],
  },
];

export const PRACTISE_ANYWHERE_LINKS = [
  {
    id: "pa-lc",
    platform: "LeetCode",
    title: "LeetCode Database Problemset (Second Highest Salary, Combine Two Tables, Department Highest Salary)",
    note: "Official database problemset hub (opens in browser; automated checks encounter bot protection).",
    url: "https://leetcode.com/problemset/database/",
  },
  {
    id: "pa-hr",
    platform: "HackerRank",
    title: "HackerRank SQL Domain",
    note: "Select, Join, and Aggregation tracks for structured query muscle memory.",
    url: "https://www.hackerrank.com/domains/sql",
  },
  {
    id: "pa-kg",
    platform: "Kaggle Learn",
    title: "Kaggle Learn Micro-Courses (SQL & pandas)",
    note: "Interactive browser notebooks with real sample datasets.",
    url: "https://www.kaggle.com/learn/",
  },
  {
    id: "pa-sb",
    platform: "SQLBolt",
    title: "SQLBolt Interactive Exercises",
    note: "Quick browser feedback across JOINs and GROUP BY clauses.",
    url: "https://sqlbolt.com",
  },
  {
    id: "pa-pg",
    platform: "PGExercises",
    title: "PostgreSQL Exercises",
    note: "Relational schema practice matching PostgreSQL syntax.",
    url: "https://pgexercises.com",
  },
] as const;

export const PREPAI_SQL_TASK = {
  title: "Orders With No Return Event",
  prompt:
    "Given orders(order_id, city, order_date, net_inr) and returns(return_id, order_id, return_date), list cities with orders placed before 2026-11-01 that have zero matching rows in returns, sorted alphabetically.",
  starterSql: `SELECT o.city,
       COUNT(*) AS unreturned_count
FROM orders AS o
LEFT JOIN returns AS r
  ON r.order_id = o.order_id
WHERE o.order_date < '2026-11-01'
  AND r.return_id IS NULL
GROUP BY o.city
ORDER BY o.city ASC;`,
  resultColumns: ["city", "unreturned_count"],
  resultRows: [
    ["Bengaluru", "14"],
    ["Meerut", "9"],
    ["Noida", "11"],
  ],
};

export const FOUR_STAGES_STEPPER = [
  {
    title: "Claimed",
    detail: "Self-reported skills or external links completed elsewhere.",
    state: "done" as const,
  },
  {
    title: "Learning completed",
    detail: "Reviewed structured notes and passed short concept checks.",
    state: "done" as const,
  },
  {
    title: "Assessment verified",
    detail: "Passed unseen original SQL execution tasks with follow-up checks.",
    state: "current" as const,
  },
  {
    title: "Demonstrated",
    detail: "Delivered multi-week project milestones with repository review and viva.",
    state: "upcoming" as const,
  },
];
