export interface VideoInterviewQuestion {
  id: string;
  topicLabel: string;
  question: string;
  keywords: string[];
  acknowledgements: {
    matched: string;
    missed: string;
  };
  followUpWhenMatched?: string;
  followUpWhenMissed?: string;
  dimensionKey: InterviewDimensionKey;
}

export type InterviewDimensionKey =
  | "conceptual"
  | "accuracy"
  | "practical"
  | "problemSolving"
  | "project"
  | "clarity";

export interface RecordedInterviewTurn {
  id: string;
  questionIndex: number;
  isFollowUp: boolean;
  topicLabel: string;
  prompt: string;
  answer: string;
  matchedKeywords: string[];
  dimensionKey: InterviewDimensionKey;
}

export const VIDEO_INTERVIEW_BANK: VideoInterviewQuestion[] = [
  {
    id: "vq-intro",
    topicLabel: "Introduction",
    question:
      "Hello Nandini, welcome. Could you introduce yourself briefly and share what kind of Data Analyst problems excite you most?",
    keywords: ["data", "sql", "excel", "python", "analysis", "dashboard", "project", "internship"],
    acknowledgements: {
      matched: "Thanks for sharing that focus.",
      missed: "Thank you for the introduction.",
    },
    dimensionKey: "clarity",
  },
  {
    id: "vq-joins",
    topicLabel: "SQL join types",
    question:
      "When joining an orders table to a returns table with a LEFT JOIN, what happens if you place a condition on the returns table inside the WHERE clause?",
    keywords: ["null", "inner", "filter", "drop", "unmatched", "on"],
    acknowledgements: {
      matched: "Good point on how unmatched rows behave.",
      missed: "Understood — thank you.",
    },
    followUpWhenMatched:
      "Quick follow-up: where should that filter live instead if you want to keep every left-table order?",
    followUpWhenMissed:
      "Quick follow-up: since unmatched left rows hold NULL on the right side, how could putting a condition in ON change the result?",
    dimensionKey: "accuracy",
  },
  {
    id: "vq-window",
    topicLabel: "GROUP BY vs window function",
    question:
      "How does aggregating rows with GROUP BY differ from ranking with ROW_NUMBER over a city partition?",
    keywords: ["collapse", "row", "grain", "partition", "aggregate", "detail", "rank"],
    acknowledgements: {
      matched: "Nice distinction around row granularity.",
      missed: "Got it, let's look one step deeper.",
    },
    followUpWhenMatched:
      "Follow-up: when might you prefer DENSE_RANK over ROW_NUMBER on tie values?",
    followUpWhenMissed:
      "Follow-up: think about whether the output shrinks to one row per city or preserves individual order rows.",
    dimensionKey: "conceptual",
  },
  {
    id: "vq-missing",
    topicLabel: "Handling missing data",
    question:
      "Suppose a vendor CSV arrives with dropped leading zeros in postal codes and missing return dates. How do you clean it before analysis?",
    keywords: ["text", "string", "dtype", "null", "coalesce", "duplicate", "check", "impute"],
    acknowledgements: {
      matched: "Sensible hygiene check on import types.",
      missed: "Thanks for walking through your instinct.",
    },
    followUpWhenMatched:
      "Follow-up: how do you decide when to keep NULLs explicit versus filling with a default?",
    followUpWhenMissed:
      "Follow-up: why is reading identifier columns as text strings safer before running summary totals?",
    dimensionKey: "practical",
  },
  {
    id: "vq-project",
    topicLabel: "Project walkthrough",
    question:
      "Walk me through your Supply Chain Returns project. How did you verify that joining shipments and partial refunds did not double-count revenue?",
    keywords: ["cte", "distinct", "grain", "count", "aggregate", "verify", "test", "before"],
    acknowledgements: {
      matched: "Checking row counts before and after joins is solid discipline.",
      missed: "Thanks for walking through the project structure.",
    },
    dimensionKey: "project",
  },
  {
    id: "vq-closing",
    topicLabel: "Closing",
    question:
      "Finally, if a stakeholder noticed two reports disagreed on weekly return rate by a few rows, what first step would you take to trace why?",
    keywords: ["filter", "timezone", "date", "null", "join", "definition", "compare", "grain"],
    acknowledgements: {
      matched: "Good calm debugging mindset — comparing definitions and join grain early saves hours.",
      missed: "Thank you — that concludes our questions.",
    },
    dimensionKey: "problemSolving",
  },
];

export const DIMENSION_LABELS: {
  key: InterviewDimensionKey;
  title: string;
  genericTip: string;
}[] = [
  {
    key: "conceptual",
    title: "Conceptual understanding",
    genericTip: "Contrast aggregate grain (GROUP BY) with row-preserving partitions (OVER).",
  },
  {
    key: "accuracy",
    title: "Technical accuracy",
    genericTip: "State explicitly how NULLs evaluate in WHERE predicates after a LEFT JOIN.",
  },
  {
    key: "practical",
    title: "Practical application",
    genericTip: "Preserve identifier columns as text strings on ingestion and audit missingness rates.",
  },
  {
    key: "problemSolving",
    title: "Problem-solving",
    genericTip: "Compare metric definitions, date boundaries, and join grain systematically.",
  },
  {
    key: "project",
    title: "Project understanding",
    genericTip: "Back project claims with pre- and post-join row count invariants.",
  },
  {
    key: "clarity",
    title: "Communication clarity",
    genericTip: "Lead with the core takeaway in one sentence before adding supporting SQL details.",
  },
];

export function buildInterviewFeedback(turns: RecordedInterviewTurn[]) {
  return DIMENSION_LABELS.map((dim) => {
    const relevantTurns = turns.filter((t) => t.dimensionKey === dim.key && t.answer !== "(Skipped)");
    const detected = Array.from(new Set(relevantTurns.flatMap((t) => t.matchedKeywords)));
    const answeredCount = relevantTurns.length;

    let levelUnits = 1;
    let levelLabel = "Not enough spoken detail captured";
    let note = dim.genericTip;

    if (answeredCount > 0 && detected.length >= 2) {
      levelUnits = 4;
      levelLabel = "Clear coverage";
      note = `Detected relevant concepts (${detected.join(", ")}). Tip: ${dim.genericTip}`;
    } else if (answeredCount > 0 && detected.length === 1) {
      levelUnits = 3;
      levelLabel = "Solid start";
      note = `Detected key reference (${detected[0]}). To go further: ${dim.genericTip}`;
    } else if (answeredCount > 0) {
      levelUnits = 2;
      levelLabel = "Developing response";
      note = `Answer recorded; consider naming concrete SQL/data mechanisms. Tip: ${dim.genericTip}`;
    }

    return {
      key: dim.key,
      title: dim.title,
      levelUnits,
      levelLabel,
      note,
    };
  });
}
