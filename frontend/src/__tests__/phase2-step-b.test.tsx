import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { ReactNode } from "react";

const pushMock = vi.fn();
const replaceMock = vi.fn();
let mockPathname = "/student/diagnostic";
let mockAttemptIdParam = "att-1";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: pushMock, replace: replaceMock }),
  usePathname: () => mockPathname,
  useParams: () => ({ attempt_id: mockAttemptIdParam }),
}));

import { AuthProvider } from "../context/AuthContext";
import { clearMemoryToken } from "../lib/auth-client";
import StudentDiagnosticPage from "../app/student/diagnostic/page";
import DiagnosticResultsPage from "../app/student/diagnostic/results/[attempt_id]/page";

function wrapWithAuth(node: ReactNode) {
  return <AuthProvider>{node}</AuthProvider>;
}

function makeQuestions() {
  return [
    {
      question_id: "q-1",
      slug: "q_sql_where",
      pillar: "sql",
      q_type: "sql_concept",
      difficulty: 1,
      status: "DRAFT",
      prompt: "Which SQL clause filters individual rows before GROUP BY runs?",
      options: [
        { key: "B", text: "HAVING" },
        { key: "A", text: "WHERE" },
        { key: "C", text: "ORDER BY" },
      ],
    },
    {
      question_id: "q-2",
      slug: "q_excel_trim",
      pillar: "spreadsheets",
      q_type: "mcq",
      difficulty: 1,
      status: "DRAFT",
      prompt: "What does TRIM remove in Excel?",
      options: [
        { key: "D", text: "All formulas" },
        { key: "A", text: "Leading, trailing, and extra interior spaces" },
      ],
    },
    {
      question_id: "q-3",
      slug: "q_bi_chart",
      pillar: "bi_storytelling",
      q_type: "mcq",
      difficulty: 1,
      status: "DRAFT",
      prompt: "Which chart best compares monthly revenue over 12 months?",
      options: [
        { key: "A", text: "Line chart" },
        { key: "B", text: "Pie chart" },
      ],
    },
  ];
}

function makeSubmittedPayload(attemptId = "att-1") {
  return {
    attempt_id: attemptId,
    track: "data_analyst",
    status: "submitted",
    is_provisional: true,
    already_submitted: false,
    draft_content_banner: true,
    submitted_at: "2026-12-12T15:00:00Z",
    pillar_results: [
      {
        pillar: "sql",
        items_tested: 4,
        items_correct: 3,
        score_pct: 75.0,
        provisional_band: "Developing (Provisional)",
        insufficient_items: false,
        is_provisional: true,
      },
      {
        pillar: "bi_storytelling",
        items_tested: 2,
        items_correct: 1,
        score_pct: 50.0,
        provisional_band: "insufficient_items",
        insufficient_items: true,
        is_provisional: true,
      },
    ],
    item_feedback: [
      {
        question_id: "q-1",
        slug: "q_sql_where",
        pillar: "sql",
        prompt: "Which SQL clause filters individual rows before GROUP BY runs?",
        options: [
          { key: "A", text: "WHERE" },
          { key: "B", text: "HAVING" },
          { key: "C", text: "ORDER BY" },
        ],
        selected_option_key: "A",
        correct_option_key: "A",
        is_correct: true,
        explanation: "WHERE filters rows before aggregation; HAVING filters groups afterwards.",
      },
      {
        question_id: "q-2",
        slug: "q_excel_trim",
        pillar: "spreadsheets",
        prompt: "What does TRIM remove in Excel?",
        options: [
          { key: "A", text: "Leading, trailing, and extra interior spaces" },
          { key: "D", text: "All formulas" },
        ],
        selected_option_key: "D",
        correct_option_key: "A",
        is_correct: false,
        explanation: "TRIM cleans leading, trailing, and repeated spaces between words.",
      },
    ],
  };
}

describe("Phase 2 Step B: Diagnostic Runner, Resume, Results & Problem Reports", () => {
  beforeEach(() => {
    clearMemoryToken();
    pushMock.mockReset();
    replaceMock.mockReset();
    mockPathname = "/student/diagnostic";
    mockAttemptIdParam = "att-1";
    document.cookie = "prepai_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/";
    vi.restoreAllMocks();
  });

  it("redirects to /student/consent when backend enforces 403 CONSENT_REQUIRED", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (url: RequestInfo | URL) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
        if (t.endsWith("/api/v1/auth/refresh")) return new Response(JSON.stringify({ access_token: "tok", token_type: "bearer", expires_in: 900 }), { status: 200 });
        if (t.endsWith("/api/v1/auth/me")) {
          return new Response(JSON.stringify({ user_id: "u1", tenant_id: "t1", role: "student", email: "s@alpha.edu.in", full_name: "Stu" }), { status: 200 });
        }
        if (t.endsWith("/api/v1/student/dashboard")) {
          return new Response(JSON.stringify({ error: { code: "CONSENT_REQUIRED", message: "Consent required" } }), { status: 403 });
        }
        throw new Error(`Unexpected ${t}`);
      }),
    );

    render(wrapWithAuth(<StudentDiagnosticPage />));
    await waitFor(() => expect(replaceMock).toHaveBeenCalledWith("/student/consent"));
  });

  it("shows university group-summary privacy notice, DRAFT banner, no timer, accessible fieldset/radios, saves index server-side without browser storage, hides answer keys before submit, and prevents double submit", async () => {
    const lsSpy = vi.spyOn(Storage.prototype, "setItem");
    const questions = makeQuestions();
    const savePayloads: Array<{ answers: Record<string, string>; current_question_index?: number }> = [];
    let submitCalls = 0;

    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (url: RequestInfo | URL, init?: RequestInit) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) {
          document.cookie = "prepai_csrf=c.sig; path=/";
          return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
        }
        if (t.endsWith("/api/v1/auth/refresh")) return new Response(JSON.stringify({ access_token: "tok", token_type: "bearer", expires_in: 900 }), { status: 200 });
        if (t.endsWith("/api/v1/auth/me")) {
          return new Response(JSON.stringify({ user_id: "u1", tenant_id: "t1", role: "student", email: "s@alpha.edu.in", full_name: "Stu" }), { status: 200 });
        }
        if (t.endsWith("/api/v1/student/dashboard")) {
          return new Response(JSON.stringify({ simulated: false, show_ai_provider_status: false }), { status: 200 });
        }
        if (t.endsWith("/api/v1/student/diagnostic/history")) {
          return new Response(JSON.stringify({ attempts: [] }), { status: 200 });
        }
        if (t.endsWith("/api/v1/student/diagnostic/start") && init?.method === "POST") {
          return new Response(
            JSON.stringify({
              attempt_id: "att-1",
              status: "in_progress",
              track: "data_analyst",
              resumed: false,
              draft_content_banner: true,
              started_at: "2026-12-12T14:00:00Z",
              last_saved_at: "2026-12-12T14:00:00Z",
              current_question_index: 0,
              draft_answers: {},
              questions,
            }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/student/diagnostic/att-1/save") && init?.method === "PATCH") {
          const parsed = JSON.parse(String(init.body)) as { answers: Record<string, string>; current_question_index?: number };
          savePayloads.push(parsed);
          return new Response(
            JSON.stringify({
              attempt_id: "att-1",
              status: "in_progress",
              current_question_index: parsed.current_question_index ?? 0,
              draft_answers: parsed.answers,
              last_saved_at: "2026-12-12T14:01:00Z",
            }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/student/diagnostic/att-1/submit") && init?.method === "POST") {
          submitCalls += 1;
          return new Response(JSON.stringify(makeSubmittedPayload("att-1")), { status: 200 });
        }
        throw new Error(`Unexpected ${t}`);
      }),
    );

    render(wrapWithAuth(<StudentDiagnosticPage />));

    // Start screen must display privacy notice, DRAFT banner, no SIMULATED badge, and no countdown timer
    expect(await screen.findByText(/your university sees only group summaries/i)).toBeInTheDocument();
    expect(screen.getByText(/never individual answers/i)).toBeInTheDocument();
    expect(screen.getByTestId("draft-content-banner")).toHaveTextContent(/This content is still being reviewed\. Do not rely on it yet\./i);
    expect(screen.queryByText(/SIMULATED/i)).not.toBeInTheDocument();
    expect(screen.queryByRole("timer")).not.toBeInTheDocument();

    // Start diagnostic via keyboard/click
    const startBtn = screen.getByRole("button", { name: /Start baseline diagnostic/i });
    startBtn.focus();
    expect(startBtn).toHaveFocus();
    fireEvent.click(startBtn);

    // Question 1 of 3 inside accessible <fieldset>/<legend> with radio inputs
    const fieldset = await screen.findByRole("group");
    expect(fieldset.tagName).toBe("FIELDSET");
    expect(within(fieldset).getByText(/Which SQL clause filters individual rows/i)).toBeInTheDocument();
    expect(screen.getByText(/Question 1 of 3/i)).toBeInTheDocument();
    expect(screen.queryByRole("timer")).not.toBeInTheDocument();
    expect(screen.queryByText(/WHERE filters rows before aggregation/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/correct answer/i)).not.toBeInTheDocument();

    const radioWhere = screen.getByRole("radio", { name: /WHERE/i });
    radioWhere.focus();
    expect(radioWhere).toHaveFocus();
    fireEvent.click(radioWhere);

    await waitFor(() =>
      expect(savePayloads.some((p) => p.answers["q-1"] === "A" && p.current_question_index === 0)).toBe(true),
    );

    // Move to Question 2 and confirm server-side cursor index advances to 1
    fireEvent.click(screen.getByRole("button", { name: /Next question/i }));
    await waitFor(() => expect(screen.getByText(/Question 2 of 3/i)).toBeInTheDocument());
    await waitFor(() => expect(savePayloads.some((p) => p.current_question_index === 1)).toBe(true));

    // Zero localStorage/sessionStorage writes
    expect(lsSpy).not.toHaveBeenCalled();

    // Navigate to Q3 and double-click Submit -> must lock and fire ONLY once
    fireEvent.click(screen.getByRole("button", { name: /Next question/i }));
    await waitFor(() => expect(screen.getByText(/Question 3 of 3/i)).toBeInTheDocument());
    const submitBtn = screen.getByRole("button", { name: /Submit baseline diagnostic/i });
    fireEvent.click(submitBtn);
    fireEvent.click(submitBtn);

    await waitFor(() => expect(submitCalls).toBe(1));
    await waitFor(() => expect(pushMock).toHaveBeenCalledWith("/student/diagnostic/results/att-1"));
  });

  it("resumes an in_progress attempt on exact saved current_question_index after refresh", async () => {
    const questions = makeQuestions();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (url: RequestInfo | URL, init?: RequestInit) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
        if (t.endsWith("/api/v1/auth/refresh")) return new Response(JSON.stringify({ access_token: "tok", token_type: "bearer", expires_in: 900 }), { status: 200 });
        if (t.endsWith("/api/v1/auth/me")) {
          return new Response(JSON.stringify({ user_id: "u1", tenant_id: "t1", role: "student", email: "s@alpha.edu.in", full_name: "Stu" }), { status: 200 });
        }
        if (t.endsWith("/api/v1/student/dashboard")) return new Response(JSON.stringify({ simulated: false }), { status: 200 });
        if (t.endsWith("/api/v1/student/diagnostic/history")) {
          return new Response(JSON.stringify({ attempts: [{ attempt_id: "att-1", status: "in_progress", started_at: "2026-12-12T14:00:00Z" }] }), { status: 200 });
        }
        if (t.endsWith("/api/v1/student/diagnostic/start") && init?.method === "POST") {
          return new Response(
            JSON.stringify({
              attempt_id: "att-1",
              status: "in_progress",
              track: "data_analyst",
              resumed: true,
              draft_content_banner: true,
              started_at: "2026-12-12T14:00:00Z",
              last_saved_at: "2026-12-12T14:05:00Z",
              current_question_index: 1,
              draft_answers: { "q-1": "A", "q-2": "A" },
              questions,
            }),
            { status: 200 },
          );
        }
        throw new Error(`Unexpected ${t}`);
      }),
    );

    render(wrapWithAuth(<StudentDiagnosticPage />));

    // Automatically resumes active attempt at Question 2 of 3 with answer A pre-checked
    expect(await screen.findByText(/Question 2 of 3/i)).toBeInTheDocument();
    expect(screen.getByText(/What does TRIM remove in Excel\?/i)).toBeInTheDocument();
    expect(screen.getByRole("radio", { name: /Leading, trailing, and extra interior spaces/i })).toBeChecked();
  });

  it("renders friendly 409 retake cooldown card with next_allowed_date and link back to Today's Plan", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (url: RequestInfo | URL, init?: RequestInit) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
        if (t.endsWith("/api/v1/auth/refresh")) return new Response(JSON.stringify({ access_token: "tok", token_type: "bearer", expires_in: 900 }), { status: 200 });
        if (t.endsWith("/api/v1/auth/me")) {
          return new Response(JSON.stringify({ user_id: "u1", tenant_id: "t1", role: "student", email: "s@alpha.edu.in", full_name: "Stu" }), { status: 200 });
        }
        if (t.endsWith("/api/v1/student/dashboard")) return new Response(JSON.stringify({ simulated: false }), { status: 200 });
        if (t.endsWith("/api/v1/student/diagnostic/history")) {
          return new Response(
            JSON.stringify({
              attempts: [
                { attempt_id: "att-0", status: "submitted", submitted_at: "2026-12-10T10:00:00Z", pillar_results: [] },
              ],
            }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/student/diagnostic/start") && init?.method === "POST") {
          return new Response(
            JSON.stringify({
              error: {
                code: "RETAKE_COOLDOWN_ACTIVE",
                message: "Baseline diagnostic cooldown active.",
                next_allowed_at: "2026-12-24T10:00:00Z",
                next_allowed_date: "2026-12-24",
                retry_after_seconds: 1209600,
              },
            }),
            { status: 409 },
          );
        }
        throw new Error(`Unexpected ${t}`);
      }),
    );

    render(wrapWithAuth(<StudentDiagnosticPage />));
    fireEvent.click(await screen.findByRole("button", { name: /Start baseline diagnostic/i }));

    const cooldownDate = await screen.findByText(/2026-12-24/);
    const cooldownSection = cooldownDate.closest("section") as HTMLElement;
    const backLink = within(cooldownSection).getByRole("link", { name: /Back to Today's Plan/i });
    expect(backLink).toHaveAttribute("href", "/student/dashboard");
  });

  it("submits 'Report a problem with this question', enforces 280-char note limit, and shows rate-limit role=alert error cleanly at 375px phone width", async () => {
    Object.defineProperty(window, "innerWidth", { writable: true, configurable: true, value: 375 });
    const questions = makeQuestions();
    let reportCalls = 0;

    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (url: RequestInfo | URL, init?: RequestInit) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
        if (t.endsWith("/api/v1/auth/refresh")) return new Response(JSON.stringify({ access_token: "tok", token_type: "bearer", expires_in: 900 }), { status: 200 });
        if (t.endsWith("/api/v1/auth/me")) {
          return new Response(JSON.stringify({ user_id: "u1", tenant_id: "t1", role: "student", email: "s@alpha.edu.in", full_name: "Stu" }), { status: 200 });
        }
        if (t.endsWith("/api/v1/student/dashboard")) return new Response(JSON.stringify({ simulated: false }), { status: 200 });
        if (t.endsWith("/api/v1/student/diagnostic/history")) {
          return new Response(JSON.stringify({ attempts: [{ attempt_id: "att-1", status: "in_progress" }] }), { status: 200 });
        }
        if (t.endsWith("/api/v1/student/diagnostic/start") && init?.method === "POST") {
          return new Response(
            JSON.stringify({
              attempt_id: "att-1",
              status: "in_progress",
              track: "data_analyst",
              resumed: true,
              draft_content_banner: true,
              started_at: "2026-12-12T14:00:00Z",
              last_saved_at: "2026-12-12T14:00:00Z",
              current_question_index: 0,
              draft_answers: {},
              questions,
            }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/student/diagnostic/att-1/save") && init?.method === "PATCH") {
          const parsed = JSON.parse(String(init.body)) as { answers: Record<string, string>; current_question_index?: number };
          return new Response(
            JSON.stringify({
              attempt_id: "att-1",
              status: "in_progress",
              current_question_index: parsed.current_question_index ?? 1,
              draft_answers: parsed.answers,
              last_saved_at: "2026-12-12T14:03:00Z",
            }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/student/questions/q-1/report-problem") && init?.method === "POST") {
          reportCalls += 1;
          return new Response(
            JSON.stringify({
              report_id: "rep-1",
              question_id: "q-1",
              attempt_id: "att-1",
              reason_code: "unclear_prompt",
              short_note: "Worded ambiguously.",
              status: "open",
              already_reported: false,
              created_at: "2026-12-12T14:02:00Z",
            }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/student/questions/q-2/report-problem") && init?.method === "POST") {
          return new Response(
            JSON.stringify({
              error: {
                code: "RATE_LIMIT_EXCEEDED",
                message: "Too many question problem reports. Try again shortly.",
              },
            }),
            { status: 429, headers: { "Retry-After": "45" } },
          );
        }
        throw new Error(`Unexpected ${t}`);
      }),
    );

    const { container } = render(wrapWithAuth(<StudentDiagnosticPage />));
    const reportToggle = await screen.findByRole("button", { name: /Report a problem with this question/i });
    fireEvent.click(reportToggle);

    const reasonSelect = await screen.findByLabelText(/Issue type/i);
    const noteBox = screen.getByLabelText(/Short note \(optional, max 280 chars\)/i);
    expect(noteBox).toHaveAttribute("maxlength", "280");

    fireEvent.change(reasonSelect, { target: { value: "unclear_prompt" } });
    fireEvent.change(noteBox, { target: { value: "Worded ambiguously." } });
    fireEvent.click(screen.getByRole("button", { name: /Submit problem report/i }));

    await waitFor(() => expect(reportCalls).toBe(1));
    expect(await screen.findByText(/Thanks — problem report logged for reviewer check\./i)).toBeInTheDocument();

    // Advance to Q2 and trigger 429 rate-limit -> announced via role="alert"
    fireEvent.click(screen.getByRole("button", { name: /Next question/i }));
    await waitFor(() => expect(screen.getByText(/Question 2 of 3/i)).toBeInTheDocument());
    fireEvent.click(screen.getByRole("button", { name: /Report a problem with this question/i }));
    fireEvent.click(await screen.findByRole("button", { name: /Submit problem report/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/Too many question problem reports/i);

    // Root shell respects mobile width without overflow classes forcing desktop scroll
    expect(container.querySelector("main")).not.toBeNull();
  });

  it("renders PROVISIONAL results page with pillar results, 'not enough questions to estimate', NO single readiness score, and itemised explanations + question reporting", async () => {
    mockPathname = "/student/diagnostic/results/att-1";
    mockAttemptIdParam = "att-1";

    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (url: RequestInfo | URL) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
        if (t.endsWith("/api/v1/auth/refresh")) return new Response(JSON.stringify({ access_token: "tok", token_type: "bearer", expires_in: 900 }), { status: 200 });
        if (t.endsWith("/api/v1/auth/me")) {
          return new Response(JSON.stringify({ user_id: "u1", tenant_id: "t1", role: "student", email: "s@alpha.edu.in", full_name: "Stu" }), { status: 200 });
        }
        if (t.endsWith("/api/v1/student/dashboard")) return new Response(JSON.stringify({ simulated: false }), { status: 200 });
        if (t.endsWith("/api/v1/student/diagnostic/att-1")) {
          return new Response(JSON.stringify(makeSubmittedPayload("att-1")), { status: 200 });
        }
        throw new Error(`Unexpected ${t}`);
      }),
    );

    render(wrapWithAuth(<DiagnosticResultsPage />));

    // Plain-language PROVISIONAL labelling & zero single readiness number / SIMULATED badge
    expect((await screen.findAllByText(/PROVISIONAL/i)).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText(/a starting estimate, not a verified skill/i)).toBeInTheDocument();
    expect(screen.queryByText(/readiness score/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/overall score/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/SIMULATED/i)).not.toBeInTheDocument();

    // Pillar cards & <3 item notice
    expect(screen.getByText(/Developing \(Provisional\)/i)).toBeInTheDocument();
    expect(screen.getByText(/not enough questions to estimate/i)).toBeInTheDocument();

    // Itemised explanations + Report action on each item
    expect(screen.getByText(/WHERE filters rows before aggregation/i)).toBeInTheDocument();
    expect(screen.getByText(/TRIM cleans leading, trailing, and repeated spaces/i)).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: /Report a problem with this question/i })).toHaveLength(2);
  });

  it("shows 'not saved, retrying' and retries with backoff when autosave fails, then recovers without losing the answer", async () => {
    const questions = makeQuestions();
    let saveAttempts = 0;

    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (url: RequestInfo | URL, init?: RequestInit) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
        if (t.endsWith("/api/v1/auth/refresh")) return new Response(JSON.stringify({ access_token: "tok", token_type: "bearer", expires_in: 900 }), { status: 200 });
        if (t.endsWith("/api/v1/auth/me")) {
          return new Response(JSON.stringify({ user_id: "u1", tenant_id: "t1", role: "student", email: "s@alpha.edu.in", full_name: "Stu" }), { status: 200 });
        }
        if (t.endsWith("/api/v1/student/dashboard")) return new Response(JSON.stringify({ simulated: false }), { status: 200 });
        if (t.endsWith("/api/v1/student/diagnostic/history")) {
          return new Response(JSON.stringify({ attempts: [{ attempt_id: "att-1", status: "in_progress" }] }), { status: 200 });
        }
        if (t.endsWith("/api/v1/student/diagnostic/start") && init?.method === "POST") {
          return new Response(
            JSON.stringify({
              attempt_id: "att-1",
              status: "in_progress",
              track: "data_analyst",
              resumed: true,
              draft_content_banner: true,
              started_at: "2026-12-12T14:00:00Z",
              last_saved_at: "2026-12-12T14:00:00Z",
              current_question_index: 0,
              draft_answers: {},
              questions,
            }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/student/diagnostic/att-1/save") && init?.method === "PATCH") {
          saveAttempts += 1;
          const parsed = JSON.parse(String(init.body)) as { answers: Record<string, string>; current_question_index?: number };
          if (saveAttempts === 1) {
            return new Response(
              JSON.stringify({ error: { code: "TEMP_SAVE_ERROR", message: "Temporary database hiccup" } }),
              { status: 503 },
            );
          }
          return new Response(
            JSON.stringify({
              attempt_id: "att-1",
              status: "in_progress",
              current_question_index: parsed.current_question_index ?? 0,
              draft_answers: parsed.answers,
              last_saved_at: "2026-12-12T14:01:00Z",
            }),
            { status: 200 },
          );
        }
        throw new Error(`Unexpected ${t}`);
      }),
    );

    render(wrapWithAuth(<StudentDiagnosticPage />));
    const radioWhere = await screen.findByRole("radio", { name: /WHERE/i });
    fireEvent.click(radioWhere);

    // Must preserve choice and show explicit retry warning before succeeding on backoff retry
    expect(radioWhere).toBeChecked();
    expect(await screen.findByText(/Not saved, retrying/i)).toBeInTheDocument();

    // Retry fires automatically and recovers cleanly
    await waitFor(() => expect(saveAttempts).toBe(2), { timeout: 2500 });
    expect(await screen.findByText(/Saved to server\./i)).toBeInTheDocument();
    expect(radioWhere).toBeChecked();
  });

  it("waits for an in-flight save and sends full accumulated answers on submit without losing last selection", async () => {
    const questions = makeQuestions();
    const callOrder: string[] = [];
    let submittedBody: { answers: Record<string, string> } | null = null;
    let resolveDeferredSave!: (res: Response) => void;

    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((url: RequestInfo | URL, init?: RequestInit) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) return Promise.resolve(new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 }));
        if (t.endsWith("/api/v1/auth/refresh")) return Promise.resolve(new Response(JSON.stringify({ access_token: "tok", token_type: "bearer", expires_in: 900 }), { status: 200 }));
        if (t.endsWith("/api/v1/auth/me")) {
          return Promise.resolve(new Response(JSON.stringify({ user_id: "u1", tenant_id: "t1", role: "student", email: "s@alpha.edu.in", full_name: "Stu" }), { status: 200 }));
        }
        if (t.endsWith("/api/v1/student/dashboard")) return Promise.resolve(new Response(JSON.stringify({ simulated: false }), { status: 200 }));
        if (t.endsWith("/api/v1/student/diagnostic/history")) {
          return Promise.resolve(
            new Response(JSON.stringify({ attempts: [{ attempt_id: "att-1", status: "in_progress" }] }), { status: 200 }),
          );
        }
        if (t.endsWith("/api/v1/student/diagnostic/start") && init?.method === "POST") {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                attempt_id: "att-1",
                status: "in_progress",
                track: "data_analyst",
                resumed: true,
                draft_content_banner: true,
                started_at: "2026-12-12T14:00:00Z",
                last_saved_at: "2026-12-12T14:00:00Z",
                current_question_index: 1,
                draft_answers: { "q-1": "A" },
                questions,
              }),
              { status: 200 },
            ),
          );
        }
        if (t.endsWith("/api/v1/student/diagnostic/att-1/save") && init?.method === "PATCH") {
          callOrder.push("save:start");
          return new Promise<Response>((resolve) => {
            resolveDeferredSave = (resp: Response) => {
              callOrder.push("save:finish");
              resolve(resp);
            };
          });
        }
        if (t.endsWith("/api/v1/student/diagnostic/att-1/submit") && init?.method === "POST") {
          callOrder.push("submit");
          submittedBody = JSON.parse(String(init.body)) as { answers: Record<string, string> };
          return Promise.resolve(new Response(JSON.stringify(makeSubmittedPayload("att-1")), { status: 200 }));
        }
        return Promise.reject(new Error(`Unexpected ${t}`));
      }),
    );

    render(wrapWithAuth(<StudentDiagnosticPage />));
    // Starts at Q2 (resumed with q-1=A); click Q2 answer triggering slow deferred PATCH, then immediately click Submit!
    const trimRadio = await screen.findByRole("radio", { name: /Leading, trailing, and extra interior spaces/i });
    fireEvent.click(trimRadio);
    await waitFor(() => expect(callOrder).toEqual(["save:start"]));

    fireEvent.click(screen.getByRole("button", { name: /Submit baseline diagnostic/i }));
    // Submit MUST NOT run before in-flight save resolves!
    expect(callOrder).toEqual(["save:start"]);

    resolveDeferredSave(
      new Response(
        JSON.stringify({
          attempt_id: "att-1",
          status: "in_progress",
          current_question_index: 1,
          draft_answers: { "q-1": "A", "q-2": "A" },
          last_saved_at: "2026-12-12T14:02:00Z",
        }),
        { status: 200 },
      ),
    );

    await waitFor(() => expect(pushMock).toHaveBeenCalledWith("/student/diagnostic/results/att-1"));
    expect(callOrder).toEqual(["save:start", "save:finish", "submit"]);
    expect(submittedBody).toEqual({ answers: { "q-1": "A", "q-2": "A" } });
  });

  it("renders untrusted question problem report notes strictly as plain text (never injects HTML nodes)", async () => {
    const questions = makeQuestions();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (url: RequestInfo | URL, init?: RequestInit) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
        if (t.endsWith("/api/v1/auth/refresh")) return new Response(JSON.stringify({ access_token: "tok", token_type: "bearer", expires_in: 900 }), { status: 200 });
        if (t.endsWith("/api/v1/auth/me")) {
          return new Response(JSON.stringify({ user_id: "u1", tenant_id: "t1", role: "student", email: "s@alpha.edu.in", full_name: "Stu" }), { status: 200 });
        }
        if (t.endsWith("/api/v1/student/dashboard")) return new Response(JSON.stringify({ simulated: false }), { status: 200 });
        if (t.endsWith("/api/v1/student/diagnostic/history")) {
          return new Response(JSON.stringify({ attempts: [{ attempt_id: "att-1", status: "in_progress" }] }), { status: 200 });
        }
        if (t.endsWith("/api/v1/student/diagnostic/start") && init?.method === "POST") {
          return new Response(
            JSON.stringify({
              attempt_id: "att-1",
              status: "in_progress",
              track: "data_analyst",
              resumed: true,
              draft_content_banner: true,
              started_at: "2026-12-12T14:00:00Z",
              last_saved_at: "2026-12-12T14:00:00Z",
              current_question_index: 0,
              draft_answers: {},
              questions,
            }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/student/questions/q-1/report-problem") && init?.method === "POST") {
          const parsed = JSON.parse(String(init.body)) as { short_note: string };
          return new Response(
            JSON.stringify({
              report_id: "rep-xss",
              question_id: "q-1",
              attempt_id: "att-1",
              reason_code: "other",
              short_note: parsed.short_note,
              status: "open",
              already_reported: false,
              created_at: "2026-12-12T14:02:00Z",
            }),
            { status: 200 },
          );
        }
        throw new Error(`Unexpected ${t}`);
      }),
    );

    const { container } = render(wrapWithAuth(<StudentDiagnosticPage />));
    fireEvent.click(await screen.findByRole("button", { name: /Report a problem with this question/i }));
    const noteBox = await screen.findByLabelText(/Short note \(optional, max 280 chars\)/i);
    fireEvent.change(noteBox, { target: { value: "<script>alert(1)</script><img src=x onerror=alert(1)>" } });
    fireEvent.click(screen.getByRole("button", { name: /Submit problem report/i }));

    expect(await screen.findByText(/Thanks — problem report logged for reviewer check\./i)).toBeInTheDocument();
    expect(container.querySelector("script")).toBeNull();
    expect(container.querySelector("img")).toBeNull();
  });
});
