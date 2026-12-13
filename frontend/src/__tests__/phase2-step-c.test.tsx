import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { ReactNode } from "react";

const pushMock = vi.fn();
const replaceMock = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: pushMock, replace: replaceMock }),
  usePathname: () => "/student/roadmap",
}));

import { AuthProvider } from "../context/AuthContext";
import { clearMemoryToken } from "../lib/auth-client";
import StudentRoadmapPage from "../app/student/roadmap/page";

function wrapWithAuth(node: ReactNode) {
  return <AuthProvider>{node}</AuthProvider>;
}

function makeRoadmapPayload() {
  return {
    track: "data_analyst",
    draft_content_banner: true,
    pillar_diagnostics: [],
    skills: [
      {
        skill_id: "sk-xl-1",
        slug: "excel_data_types",
        name: "Spreadsheet Data Types & Formatting",
        pillar: "spreadsheets",
        difficulty: 1,
        is_core: true,
        estimated_mins: 15,
        status: "DRAFT",
        stage: 0,
        stage_code: null,
        stage_label: "not_tested",
        stage2_method: null,
        confidence: null,
        diagnostic_estimate: null,
        pillar_provisional: null,
        prerequisite_slugs: [],
        prerequisite_names: [],
        unmet_must_have_prereqs: 0,
        downstream_unlocks: 3,
        topo_rank: 0,
        is_next_up: true,
        check_status: {
          attempts_used: 0,
          max_attempts: 3,
          attempts_remaining: 3,
          in_cooldown: false,
          next_allowed_at: null,
          retry_after_seconds: 0,
        },
        resources: [
          {
            resource_id: "res-xl-1",
            slug: "res_excel_types",
            title: "Microsoft Support: Format Numbers in Excel",
            url: "https://support.microsoft.com/en-us/office/number-format-guidelines",
            source_type: "official_docs",
            duration_mins: 15,
            difficulty: 1,
            metadata_note: "Official guide on preserving numeric IDs and dates.",
            status: "DRAFT",
          },
        ],
      },
      {
        skill_id: "sk-xl-2",
        slug: "excel_pivot_tables",
        name: "PivotTables & Slicers",
        pillar: "spreadsheets",
        difficulty: 2,
        is_core: true,
        estimated_mins: 25,
        status: "DRAFT",
        stage: 0,
        stage_code: null,
        stage_label: "not_tested",
        stage2_method: null,
        confidence: null,
        diagnostic_estimate: { signal: "needs_foundation", score_pct: 40.0, scope: "skill_min3", is_provisional: true },
        pillar_provisional: null,
        prerequisite_slugs: ["excel_data_types"],
        prerequisite_names: ["Spreadsheet Data Types & Formatting"],
        unmet_must_have_prereqs: 1,
        downstream_unlocks: 1,
        topo_rank: 5,
        is_next_up: false,
        check_status: {
          attempts_used: 0,
          max_attempts: 3,
          attempts_remaining: 3,
          in_cooldown: false,
          next_allowed_at: null,
          retry_after_seconds: 0,
        },
        resources: [],
      },
      {
        skill_id: "sk-sql-1",
        slug: "sql_select_where",
        name: "SELECT, Filtering & Logical Predicates",
        pillar: "sql",
        difficulty: 1,
        is_core: true,
        estimated_mins: 20,
        status: "DRAFT",
        stage: 0,
        stage_code: null,
        stage_label: "not_tested",
        stage2_method: null,
        confidence: null,
        diagnostic_estimate: null,
        pillar_provisional: null,
        prerequisite_slugs: [],
        prerequisite_names: [],
        unmet_must_have_prereqs: 0,
        downstream_unlocks: 8,
        topo_rank: 1,
        is_next_up: true,
        check_status: {
          attempts_used: 0,
          max_attempts: 3,
          attempts_remaining: 3,
          in_cooldown: false,
          next_allowed_at: null,
          retry_after_seconds: 0,
        },
        resources: [],
      },
      {
        skill_id: "sk-py-1",
        slug: "py_lists_dicts",
        name: "Lists, Dictionaries & Sets",
        pillar: "python_basics",
        difficulty: 1,
        is_core: true,
        estimated_mins: 20,
        status: "DRAFT",
        stage: 2,
        stage_code: "learning_completed",
        stage_label: "learning_completed",
        stage2_method: "check_passed",
        confidence: 0.5,
        diagnostic_estimate: null,
        pillar_provisional: null,
        prerequisite_slugs: [],
        prerequisite_names: [],
        unmet_must_have_prereqs: 0,
        downstream_unlocks: 4,
        topo_rank: 2,
        is_next_up: false,
        check_status: {
          attempts_used: 0,
          max_attempts: 3,
          attempts_remaining: 3,
          in_cooldown: false,
          next_allowed_at: null,
          retry_after_seconds: 0,
        },
        resources: [],
      },
      {
        skill_id: "sk-bi-1",
        slug: "bi_chart_selection",
        name: "Choosing the Right Visual for the Question",
        pillar: "bi_storytelling",
        difficulty: 1,
        is_core: true,
        estimated_mins: 15,
        status: "DRAFT",
        stage: 0,
        stage_code: null,
        stage_label: "not_tested",
        stage2_method: null,
        confidence: null,
        diagnostic_estimate: null,
        pillar_provisional: null,
        prerequisite_slugs: [],
        prerequisite_names: [],
        unmet_must_have_prereqs: 0,
        downstream_unlocks: 2,
        topo_rank: 3,
        is_next_up: true,
        check_status: {
          attempts_used: 0,
          max_attempts: 3,
          attempts_remaining: 3,
          in_cooldown: false,
          next_allowed_at: null,
          retry_after_seconds: 0,
        },
        resources: [],
      },
    ],
    gaps: [],
  };
}

describe("Phase 2 Step C: Roadmap, Evidence Legend & Stage 2 Skill Check Flow", () => {
  beforeEach(() => {
    clearMemoryToken();
    pushMock.mockReset();
    replaceMock.mockReset();
    document.cookie = "prepai_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/";
    vi.restoreAllMocks();
  });

  it("redirects to /student/consent on 403 CONSENT_REQUIRED", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (url: RequestInfo | URL) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
        if (t.endsWith("/api/v1/auth/refresh")) return new Response(JSON.stringify({ access_token: "tok", token_type: "bearer", expires_in: 900 }), { status: 200 });
        if (t.endsWith("/api/v1/auth/me")) {
          return new Response(JSON.stringify({ user_id: "u1", tenant_id: "t1", role: "student", email: "s@a.edu", full_name: "Stu" }), { status: 200 });
        }
        if (t.endsWith("/api/v1/student/dashboard")) {
          return new Response(JSON.stringify({ error: { code: "CONSENT_REQUIRED", message: "Consent required" } }), { status: 403 });
        }
        throw new Error(`Unexpected ${t}`);
      }),
    );

    render(wrapWithAuth(<StudentRoadmapPage />));
    await waitFor(() => expect(replaceMock).toHaveBeenCalledWith("/student/consent"));
  });

  it("renders plain-language evidence legend with stages 3-4 labeled later phase, groups pillars with 'next up' first and collapsible full lists, external links, and zero readiness %", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (url: RequestInfo | URL) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
        if (t.endsWith("/api/v1/auth/refresh")) return new Response(JSON.stringify({ access_token: "tok", token_type: "bearer", expires_in: 900 }), { status: 200 });
        if (t.endsWith("/api/v1/auth/me")) {
          return new Response(JSON.stringify({ user_id: "u1", tenant_id: "t1", role: "student", email: "s@a.edu", full_name: "Stu" }), { status: 200 });
        }
        if (t.endsWith("/api/v1/student/dashboard")) return new Response(JSON.stringify({ simulated: false }), { status: 200 });
        if (t.endsWith("/api/v1/student/roadmap")) return new Response(JSON.stringify(makeRoadmapPayload()), { status: 200 });
        throw new Error(`Unexpected ${t}`);
      }),
    );

    render(wrapWithAuth(<StudentRoadmapPage />));

    // Plain-language DRAFT banner & zero SIMULATED / readiness %
    expect(await screen.findByTestId("draft-content-banner")).toHaveTextContent(
      /This content is still being reviewed\. Do not rely on it yet\./i,
    );
    expect(screen.queryByText(/SIMULATED/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/readiness score|overall readiness/i)).not.toBeInTheDocument();

    // Explicit Evidence Stages Legend + marking plan done clarification
    const legend = screen.getByRole("region", { name: /Evidence stages legend/i });
    expect(within(legend).getByText(/Not tested/i)).toBeInTheDocument();
    expect(within(legend).getByText(/Diagnostic estimate/i)).toBeInTheDocument();
    expect(within(legend).getByText(/Learning completed/i)).toBeInTheDocument();
    expect(within(legend).getByText(/Assessment verified/i)).toBeInTheDocument();
    expect(within(legend).getByText(/Practically demonstrated/i)).toBeInTheDocument();
    expect(within(legend).getAllByText(/available in a later phase/i).length).toBeGreaterThanOrEqual(2);
    expect(screen.getAllByText(/marking a plan item done does not change a skill's stage/i).length).toBeGreaterThanOrEqual(1);

    // Grouped pillars rendered; PivotTables & Slicers (unmet prereq) is collapsed inside Spreadsheets full list initially!
    expect(screen.getByRole("heading", { name: /^Spreadsheets$/i })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /^SQL$/i })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /^Python basics$/i })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /^BI & Storytelling$/i })).toBeInTheDocument();

    expect(screen.queryByText(/PivotTables & Slicers/i)).not.toBeInTheDocument();

    // Expand full list inside Spreadsheets -> reveals PivotTables & Slicers AND diagnostic estimate badge
    const expandBtn = screen.getByRole("button", { name: /Show full list \(2 skills\).*Spreadsheets/i });
    expect(expandBtn).toHaveAttribute("aria-expanded", "false");
    expandBtn.focus();
    expect(expandBtn).toHaveFocus();
    fireEvent.click(expandBtn);
    expect(expandBtn).toHaveAttribute("aria-expanded", "true");
    expect(await screen.findByText(/PivotTables & Slicers/i)).toBeInTheDocument();

    // Resource links open in a new tab with rel="noopener noreferrer"
    const resLink = screen.getAllByRole("link", { name: /Microsoft Support: Format Numbers in Excel/i })[0];
    expect(resLink).toHaveAttribute("target", "_blank");
    expect(resLink).toHaveAttribute("rel", "noopener noreferrer");
  });

  it("rotates check items across attempts, hides answer key and explanation on early failure, allows check-item problem reporting without HTML injection, and shows 15m cooldown + explanation when attempts exhausted", async () => {
    Object.defineProperty(window, "innerWidth", { writable: true, configurable: true, value: 375 });
    const lsSpy = vi.spyOn(Storage.prototype, "setItem");
    let getCount = 0;
    let completeCount = 0;
    let reportCount = 0;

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
          return new Response(JSON.stringify({ user_id: "u1", tenant_id: "t1", role: "student", email: "s@a.edu", full_name: "Stu" }), { status: 200 });
        }
        if (t.endsWith("/api/v1/student/dashboard")) return new Response(JSON.stringify({ simulated: false }), { status: 200 });
        if (t.endsWith("/api/v1/student/roadmap")) return new Response(JSON.stringify(makeRoadmapPayload()), { status: 200 });

        if (t.endsWith("/api/v1/student/skills/sk-xl-1/check-item")) {
          getCount += 1;
          const idx = getCount;
          return new Response(
            JSON.stringify({
              skill_id: "sk-xl-1",
              draft_content_banner: true,
              attempts_used: idx - 1,
              max_attempts: 3,
              attempts_remaining: 4 - idx,
              check_item: {
                check_item_id: `chk-${idx}`,
                slug: `chk_xl_${idx}`,
                difficulty: 1,
                status: "DRAFT",
                prompt: idx === 1
                  ? "Check Q1: Why does SUM() return 0 on numeric strings?"
                  : idx === 2
                    ? "Check Q2: Why store postal codes as text?"
                    : "Check Q3: Which format preserves leading zeros?",
                options: [
                  { key: "b", text: `Wrong choice ${idx}` },
                  { key: "a", text: `Correct choice ${idx}` },
                ],
              },
            }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/student/skills/sk-xl-1/complete-learning") && init?.method === "POST") {
          completeCount += 1;
          if (completeCount < 3) {
            return new Response(
              JSON.stringify({
                passed: false,
                stage: null,
                stage2_method: null,
                attempts_remaining: 3 - completeCount,
                retry_cooldown_seconds: 0,
                attempts_exhausted: false,
              }),
              { status: 200 },
            );
          }
          return new Response(
            JSON.stringify({
              passed: false,
              stage: null,
              stage2_method: null,
              explanation: "Text formatting preserves leading zeros so Excel never strips them.",
              attempts_remaining: 0,
              retry_cooldown_seconds: 900,
              next_allowed_at: "2026-12-13T12:15:00Z",
              attempts_exhausted: true,
            }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/student/check-items/chk-1/report-problem") && init?.method === "POST") {
          reportCount += 1;
          return new Response(
            JSON.stringify({
              report_id: "rep-chk-1",
              check_item_id: "chk-1",
              reason_code: "typo_or_formatting",
              short_note: "<script>alert(1)</script> typo",
              status: "open",
              already_reported: false,
              created_at: "2026-12-13T12:00:00Z",
            }),
            { status: 200 },
          );
        }
        throw new Error(`Unexpected ${t}`);
      }),
    );

    const { container } = render(wrapWithAuth(<StudentRoadmapPage />));

    // Open Stage 2 check on sk-xl-1
    const verifyBtns = await screen.findAllByRole("button", { name: /Verify learning \(Stage 2 check\)/i });
    fireEvent.click(verifyBtns[0]);

    // Q1 rendered without key or explanation
    const checkDialog = await screen.findByRole("region", { name: /Stage 2 Comprehension Check/i });
    expect(within(checkDialog).getByText(/Check Q1: Why does SUM\(\) return 0/i)).toBeInTheDocument();
    expect(within(checkDialog).getByText(/3 of 3 attempts remaining/i)).toBeInTheDocument();
    expect(screen.queryByText(/Text formatting preserves leading zeros/i)).not.toBeInTheDocument();

    // Report a problem on check item chk-1 with XSS string -> strictly plain text, no <script> tag
    fireEvent.click(within(checkDialog).getByRole("button", { name: /Report a problem with this question/i }));
    const noteInput = within(checkDialog).getByLabelText(/Short note \(optional, max 280 chars\)/i);
    fireEvent.change(noteInput, { target: { value: "<script>alert(1)</script> typo" } });
    fireEvent.click(within(checkDialog).getByRole("button", { name: /Submit problem report/i }));
    await waitFor(() => expect(reportCount).toBe(1));
    expect(container.querySelector("script")).toBeNull();

    // Wrong attempt #1 -> NO explanation revealed yet! Attempts remaining = 2
    fireEvent.click(within(checkDialog).getByRole("radio", { name: /Wrong choice 1/i }));
    fireEvent.click(within(checkDialog).getByRole("button", { name: /Submit check answer/i }));
    await waitFor(() => expect(within(checkDialog).getAllByText(/2 of 3 attempts remaining/i).length).toBeGreaterThanOrEqual(1));
    expect(within(checkDialog).queryByText(/Explanation:/i)).not.toBeInTheDocument();

    // Load rotated Q2 -> fails -> still NO explanation; remaining = 1
    fireEvent.click(within(checkDialog).getByRole("button", { name: /Try next check question/i }));
    expect(await within(checkDialog).findByText(/Check Q2: Why store postal codes/i)).toBeInTheDocument();
    fireEvent.click(within(checkDialog).getByRole("radio", { name: /Wrong choice 2/i }));
    fireEvent.click(within(checkDialog).getByRole("button", { name: /Submit check answer/i }));
    await waitFor(() => expect(within(checkDialog).getAllByText(/1 of 3 attempts remaining/i).length).toBeGreaterThanOrEqual(1));
    expect(within(checkDialog).queryByText(/Explanation:/i)).not.toBeInTheDocument();

    // Load rotated Q3 -> fail 3rd time -> exhausted! Shows 15-minute cooldown countdown/next-allowed time AND NOW shows explanation!
    fireEvent.click(within(checkDialog).getByRole("button", { name: /Try next check question/i }));
    expect(await within(checkDialog).findByText(/Check Q3: Which format preserves leading zeros/i)).toBeInTheDocument();
    fireEvent.click(within(checkDialog).getByRole("radio", { name: /Wrong choice 3/i }));
    fireEvent.click(within(checkDialog).getByRole("button", { name: /Submit check answer/i }));

    expect(await within(checkDialog).findByText(/15-minute cooldown active/i)).toBeInTheDocument();
    expect(within(checkDialog).getByText(/^15:00$/)).toBeInTheDocument();
    expect(within(checkDialog).getByText(/Text formatting preserves leading zeros/i)).toBeInTheDocument();
    expect(lsSpy).not.toHaveBeenCalled();
  });

  it("promotes skill to Learning completed on pass and renders 409 cooldown error cleanly with role=alert", async () => {
    let passed = false;

    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (url: RequestInfo | URL, init?: RequestInit) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
        if (t.endsWith("/api/v1/auth/refresh")) return new Response(JSON.stringify({ access_token: "tok", token_type: "bearer", expires_in: 900 }), { status: 200 });
        if (t.endsWith("/api/v1/auth/me")) {
          return new Response(JSON.stringify({ user_id: "u1", tenant_id: "t1", role: "student", email: "s@a.edu", full_name: "Stu" }), { status: 200 });
        }
        if (t.endsWith("/api/v1/student/dashboard")) return new Response(JSON.stringify({ simulated: false }), { status: 200 });
        if (t.endsWith("/api/v1/student/roadmap")) {
          const payload = makeRoadmapPayload();
          if (passed) {
            payload.skills[0].stage = 2;
            payload.skills[0].stage_code = "learning_completed";
            payload.skills[0].stage_label = "Learning completed";
            payload.skills[0].stage2_method = "check_passed";
            payload.skills[0].is_next_up = false;
          }
          return new Response(JSON.stringify(payload), { status: 200 });
        }
        if (t.endsWith("/api/v1/student/skills/sk-xl-1/check-item")) {
          return new Response(
            JSON.stringify({
              skill_id: "sk-xl-1",
              draft_content_banner: true,
              attempts_used: 0,
              max_attempts: 3,
              attempts_remaining: 3,
              check_item: {
                check_item_id: "chk-ok",
                slug: "chk_ok",
                difficulty: 1,
                status: "DRAFT",
                prompt: "What does SUM() do to text strings?",
                options: [{ key: "a", text: "SUM skips text strings" }],
              },
            }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/student/skills/sk-xl-1/complete-learning") && init?.method === "POST") {
          passed = true;
          return new Response(
            JSON.stringify({
              passed: true,
              stage: "learning_completed",
              stage2_method: "check_passed",
              explanation: "SUM() ignores text values inside cell ranges.",
            }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/student/skills/sk-sql-1/check-item")) {
          return new Response(
            JSON.stringify({
              error: {
                code: "LEARNING_CHECK_COOLDOWN_ACTIVE",
                message: "Retry cooldown active after 3 failed check attempts.",
                next_allowed_at: "2026-12-13T12:20:00Z",
                retry_after_seconds: 612,
                attempts_used: 3,
                max_attempts: 3,
              },
            }),
            { status: 409 },
          );
        }
        throw new Error(`Unexpected ${t}`);
      }),
    );

    render(wrapWithAuth(<StudentRoadmapPage />));
    const verifyBtns = await screen.findAllByRole("button", { name: /Verify learning \(Stage 2 check\)/i });

    // Pass check on sk-xl-1 -> shows pass confirmation, explanation, and refreshes skill badge!
    fireEvent.click(verifyBtns[0]);
    const dialog = await screen.findByRole("region", { name: /Stage 2 Comprehension Check/i });
    const radioOpt = await within(dialog).findByRole("radio", { name: /SUM skips text strings/i });
    fireEvent.click(radioOpt);
    fireEvent.click(within(dialog).getByRole("button", { name: /Submit check answer/i }));
    expect(await within(dialog).findByText(/Stage 2 verified — Learning completed/i)).toBeInTheDocument();
    expect(within(dialog).getByText(/SUM\(\) ignores text values inside cell ranges\./i)).toBeInTheDocument();
    const spreadsheetsSection = screen.getByRole("heading", { name: /^Spreadsheets$/i }).closest("section") as HTMLElement;
    expect(await within(spreadsheetsSection).findByText(/^Stage 2 verified$/i)).toBeInTheDocument();

    // Open check on sk-sql-1 under 409 cooldown -> renders countdown & role=alert message cleanly
    const sqlSection = screen.getByRole("heading", { name: /^SQL$/i }).closest("section") as HTMLElement;
    fireEvent.click(within(sqlSection).getByRole("button", { name: /Verify learning \(Stage 2 check\)/i }));
    const alertBox = await screen.findByRole("alert");
    expect(alertBox).toHaveTextContent(/Retry cooldown active/i);
    expect(screen.getByText(/10:12/)).toBeInTheDocument();
  });
});
