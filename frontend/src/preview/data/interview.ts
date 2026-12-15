export interface ScriptedInterviewQuestion {
  id: string;
  topic: "SQL joins" | "GROUP BY" | "Window functions" | "Data-cleaning scenario" | "Project question";
  prompt: string;
  expectedKeywords: string[];
  followUpWhenMatched: string;
  followUpWhenMissed: string;
  sampleStrongPoints: string;
}

export const SCRIPTED_INTERVIEW_BANK: ScriptedInterviewQuestion[] = [
  {
    id: "iv-joins",
    topic: "SQL joins",
    prompt:
      "In a LEFT JOIN between orders and returns, what happens if you put returns.status = 'APPROVED' inside the WHERE clause instead of the ON clause?",
    expectedKeywords: ["null", "inner", "filter", "on", "unmatched"],
    followUpWhenMatched:
      "Follow-up: Good distinction on NULL rows. When is an explicit NOT EXISTS preferable to LEFT JOIN + IS NULL?",
    followUpWhenMissed:
      "Follow-up: Notice unmatched left rows get NULL for returns.status — so WHERE returns.status = 'APPROVED' drops them and acts like an INNER JOIN.",
    sampleStrongPoints: "Identifies unmatched NULLs, INNER JOIN conversion risk, and placing optional filters in ON.",
  },
  {
    id: "iv-groupby",
    topic: "GROUP BY",
    prompt:
      "When should an analyst filter rows in WHERE versus HAVING, and how does GROUP BY group NULL values?",
    expectedKeywords: ["before", "after", "aggregate", "single", "bucket", "group"],
    followUpWhenMatched:
      "Follow-up: How can filtering early in WHERE reduce memory before GROUP BY executes?",
    followUpWhenMissed:
      "Follow-up: Key rule: WHERE filters raw rows before grouping; HAVING filters grouped aggregates after. SQL places all NULLs into one shared group.",
    sampleStrongPoints: "Contrasts pre-aggregation WHERE vs post-aggregation HAVING and NULL grouping behavior.",
  },
  {
    id: "iv-windows",
    topic: "Window functions",
    prompt:
      "How does ROW_NUMBER() OVER (PARTITION BY city ORDER BY net_inr DESC) differ from using GROUP BY city?",
    expectedKeywords: ["row", "collapse", "grain", "partition", "detail"],
    followUpWhenMatched:
      "Follow-up: When would you pick DENSE_RANK() over ROW_NUMBER() for a revenue leaderboard?",
    followUpWhenMissed:
      "Follow-up: GROUP BY collapses rows down to one row per city; window functions compute across the partition while keeping every original row intact.",
    sampleStrongPoints: "Preserving row grain vs collapsing to aggregate grain.",
  },
  {
    id: "iv-cleaning",
    topic: "Data-cleaning scenario",
    prompt:
      "You import a vendor CSV where postal codes lost leading zeros and order_id appears twice for partial refunds. Walk through your cleaning checks before computing KPIs.",
    expectedKeywords: ["text", "string", "duplicate", "distinct", "null", "grain"],
    followUpWhenMatched:
      "Follow-up: How would you report data-quality rejections transparently to operations?",
    followUpWhenMissed:
      "Follow-up: Keep identifiers as text on import so leading zeros remain intact, and validate order_id grain before summing revenue.",
    sampleStrongPoints: "Type hygiene for leading zeros plus grain deduplication before arithmetic.",
  },
  {
    id: "iv-project",
    topic: "Project question",
    prompt:
      "In Asha's Retail Returns Warehouse project, how would you defend against silent double-counting when joining shipments and refunds?",
    expectedKeywords: ["cte", "aggregate", "distinct", "grain", "count", "before"],
    followUpWhenMatched:
      "Follow-up: What automated sanity check would you run after the join in Week 3?",
    followUpWhenMissed:
      "Follow-up: Pre-aggregate refunds to 1 row per order_id inside a CTE and assert input vs output order counts stay identical.",
    sampleStrongPoints: "Pre-aggregation CTE + COUNT(*) invariants.",
  },
];

export const EXAMPLE_INTERVIEW_DIMENSIONS = [
  {
    dimension: "Conceptual understanding",
    bandExample: "Solid foundation (Example)",
    observation: "Understands row grain vs aggregate grain across multi-table SQL.",
  },
  {
    dimension: "Technical accuracy",
    bandExample: "Developing SQL edge cases (Example)",
    observation: "Correctly catches NULL comparison rules once prompted on ON vs WHERE.",
  },
  {
    dimension: "Practical application",
    bandExample: "Clear step-by-step checks (Example)",
    observation: "Applies text-type preservation and pre-join count invariants cleanly.",
  },
  {
    dimension: "Problem-solving",
    bandExample: "Structured approach (Example)",
    observation: "Diagnoses potential fan-out bugs before writing downstream window queries.",
  },
  {
    dimension: "Project understanding",
    bandExample: "Good ownership (Example)",
    observation: "Articulates schema trade-offs in the Retail Returns Warehouse design.",
  },
  {
    dimension: "Communication clarity",
    bandExample: "Clear technical reasoning (Example)",
    observation: "Concise explanations focused on data behavior — accent, pace, and fluency are never scored.",
  },
] as const;
