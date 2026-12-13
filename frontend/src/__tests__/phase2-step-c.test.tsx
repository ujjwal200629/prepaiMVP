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
          items_passed_in_round: 0,
          items_required: 2,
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
          items_passed_in_round: 0,
          items_required: 2,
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
          items_passed_in_round: 0,
          items_required: 2,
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
        confidence: 0.35,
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
          items_passed_in_round: 2,
          items_required: 2,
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
          items_passed_in_round: 0,
          items_required: 2,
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

describe("Phase 2 Step C: Roadmap, Evidence Legend & Stage 2 Short-Check (2-of-2) Flow", () => {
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

  it("labels Stage 2 as 'passed a short check' (never verified), preserves later-phase labels on stages 3-4, groups pillars cleanly, and opens resources in new tabs", async () => {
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

    expect(await screen.findByTestId("draft-content-banner")).toHaveTextContent(
      /This content is still being reviewed\. Do not rely on it yet\./i,
    );
    expect(screen.queryByText(/SIMULATED/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/readiness score|overall readiness/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Stage 2 verified/i)).not.toBeInTheDocument();

    const legend = screen.getByRole("region", { name: /Evidence stages legend/i });
    expect(within(legend).getByText(/Not tested/i)).toBeInTheDocument();
    expect(within(legend).getByText(/Diagnostic estimate/i)).toBeInTheDocument();
    expect(within(legend).getByText(/Learning completed \(passed a short check\)/i)).toBeInTheDocument();
    expect(within(legend).getByText(/Assessment verified/i)).toBeInTheDocument();
    expect(within(legend).getByText(/Practically demonstrated/i)).toBeInTheDocument();
    expect(within(legend).getAllByText(/available in a later phase/i).length).toBeGreaterThanOrEqual(2);
    expect(screen.getAllByText(/marking a plan item done does not change a skill's stage/i).length).toBeGreaterThanOrEqual(1);

    // Python Stage 2 skill explicitly labelled passed a short check (not verified)
    const pySection = screen.getByRole("heading", { name: /^Python basics$/i }).closest("section") as HTMLElement;
    expect(within(pySection).getAllByText(/passed a short check/i).length).toBeGreaterThanOrEqual(1);
    expect(within(pySection).queryByText(/verified/i)).not.toBeInTheDocument();

    // Spreadsheets full list starts collapsed
    expect(screen.queryByText(/PivotTables & Slicers/i)).not.toBeInTheDocument();
    const expandBtn = screen.getByRole("button", { name: /Show full list \(2 skills\).*Spreadsheets/i });
    expect(expandBtn).toHaveAttribute("aria-expanded", "false");
    expandBtn.focus();
    expect(expandBtn).toHaveFocus();
    fireEvent.click(expandBtn);
    expect(await screen.findByText(/PivotTables & Slicers/i)).toBeInTheDocument();

    const resLink = screen.getAllByRole("link", { name: /Microsoft Support: Format Numbers in Excel/i })[0];
    expect(resLink).toHaveAttribute("target", "_blank");
    expect(resLink).toHaveAttribute("rel", "noopener noreferrer");
  });

  it("enforces 24h cooldown + review-resources-first cue on 3rd fail, hides early explanations, allows check-item problem report, and keeps attempts unchanged on refresh", async () => {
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
          const idx = Math.min(completeCount + 1, 3);
          return new Response(
            JSON.stringify({
              skill_id: "sk-xl-1",
              draft_content_banner: true,
              attempts_used: completeCount,
              max_attempts: 3,
              attempts_remaining: 3 - completeCount,
              items_passed_in_round: 0,
              items_required: 2,
              resources: [
                {
                  resource_id: "res-xl-1",
                  slug: "res_excel_types",
                  title: "Microsoft Support: Format Numbers in Excel",
                  url: "https://support.microsoft.com/en-us/office/number-format-guidelines",
                  duration_mins: 15,
                  difficulty: 1,
                  status: "DRAFT",
                },
              ],
              check_item: {
                check_item_id: `chk-${getCount}`,
                slug: `chk_xl_${idx}`,
                difficulty: 1,
                status: "DRAFT",
                prompt: `Check Q${idx}: Why preserve numeric types?`,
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
                skill_promoted: false,
                items_passed_in_round: 0,
                items_required: 2,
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
              skill_promoted: false,
              items_passed_in_round: 0,
              items_required: 2,
              stage: null,
              stage2_method: null,
              explanation: "Text formatting preserves leading zeros so Excel never strips them.",
              attempts_remaining: 0,
              retry_cooldown_seconds: 86400,
              next_allowed_at: "2026-12-14T12:15:00Z",
              attempts_exhausted: true,
              review_resources_first: true,
            }),
            { status: 200 },
          );
        }
        if (t.includes("/report-problem") && init?.method === "POST") {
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

    const { container, unmount } = render(wrapWithAuth(<StudentRoadmapPage />));

    fireEvent.click((await screen.findAllByRole("button", { name: /Start short check/i }))[0]);
    const checkDialog = await screen.findByRole("region", { name: /Stage 2 Short Check/i });
    expect(within(checkDialog).getByText(/0 of 2 items passed/i)).toBeInTheDocument();
    expect(within(checkDialog).getByText(/3 of 3 attempts remaining/i)).toBeInTheDocument();

    // Report check item with XSS text
    fireEvent.click(within(checkDialog).getByRole("button", { name: /Report a problem with this question/i }));
    fireEvent.change(within(checkDialog).getByLabelText(/Short note \(optional, max 280 chars\)/i), {
      target: { value: "<script>alert(1)</script> typo" },
    });
    fireEvent.click(within(checkDialog).getByRole("button", { name: /Submit problem report/i }));
    await waitFor(() => expect(reportCount).toBe(1));
    expect(container.querySelector("script")).toBeNull();

    // Fail #1 -> NO explanation revealed; attempts remaining becomes 2
    fireEvent.click(within(checkDialog).getByRole("radio", { name: /Wrong choice 1/i }));
    fireEvent.click(within(checkDialog).getByRole("button", { name: /Submit check answer/i }));
    await waitFor(() => expect(within(checkDialog).getAllByText(/2 of 3 attempts remaining/i).length).toBeGreaterThanOrEqual(1));
    expect(within(checkDialog).queryByText(/Explanation:/i)).not.toBeInTheDocument();

    // Simulate reload/refresh before attempt 2 -> backend returns still 2 of 3 remaining (never resets or consumes!)
    unmount();
    render(wrapWithAuth(<StudentRoadmapPage />));
    fireEvent.click((await screen.findAllByRole("button", { name: /Start short check/i }))[0]);
    const refreshedDialog = await screen.findByRole("region", { name: /Stage 2 Short Check/i });
    expect(await within(refreshedDialog).findByText(/2 of 3 attempts remaining/i)).toBeInTheDocument();

    // Fail #2 -> NO explanation revealed; remaining = 1
    fireEvent.click(within(refreshedDialog).getByRole("radio", { name: /Wrong choice 2/i }));
    fireEvent.click(within(refreshedDialog).getByRole("button", { name: /Submit check answer/i }));
    await waitFor(() => expect(within(refreshedDialog).getAllByText(/1 of 3 attempts remaining/i).length).toBeGreaterThanOrEqual(1));
    expect(within(refreshedDialog).queryByText(/Explanation:/i)).not.toBeInTheDocument();

    // Fail #3 -> 24-hour cooldown active, directs student to skill resources first, AND reveals explanation!
    fireEvent.click(within(refreshedDialog).getByRole("button", { name: /Try next check question/i }));
    fireEvent.click(await within(refreshedDialog).findByRole("radio", { name: /Wrong choice 3/i }));
    fireEvent.click(within(refreshedDialog).getByRole("button", { name: /Submit check answer/i }));

    expect(await within(refreshedDialog).findByText(/24-hour cooldown active/i)).toBeInTheDocument();
    expect(within(refreshedDialog).getByText(/Review this skill's curated resources first/i)).toBeInTheDocument();
    expect(within(refreshedDialog).getByRole("link", { name: /Microsoft Support: Format Numbers in Excel/i })).toHaveAttribute(
      "rel",
      "noopener noreferrer",
    );
    expect(within(refreshedDialog).getByText(/Text formatting preserves leading zeros/i)).toBeInTheDocument();
    expect(lsSpy).not.toHaveBeenCalled();
  });

  it("requires 2 of 2 distinct check items to pass before reaching 'passed a short check' and handles 409 cooldown cleanly", async () => {
    let itemsPassed = 0;
    let promoted = false;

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
          if (promoted) {
            payload.skills[0].stage = 2;
            payload.skills[0].stage_code = "learning_completed";
            payload.skills[0].stage_label = "learning_completed";
            payload.skills[0].stage2_method = "check_passed";
            payload.skills[0].confidence = 0.35;
            payload.skills[0].is_next_up = false;
          }
          return new Response(JSON.stringify(payload), { status: 200 });
        }
        if (t.endsWith("/api/v1/student/skills/sk-xl-1/check-item")) {
          const itemNum = itemsPassed + 1;
          return new Response(
            JSON.stringify({
              skill_id: "sk-xl-1",
              draft_content_banner: true,
              attempts_used: 0,
              max_attempts: 3,
              attempts_remaining: 3,
              items_passed_in_round: itemsPassed,
              items_required: 2,
              resources: [],
              check_item: {
                check_item_id: `chk-${itemNum}`,
                slug: `chk_xl_${itemNum}`,
                difficulty: 1,
                status: "DRAFT",
                prompt: `Item ${itemNum} of 2 prompt`,
                options: [{ key: "a", text: `Correct option ${itemNum}` }],
              },
            }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/student/skills/sk-xl-1/complete-learning") && init?.method === "POST") {
          itemsPassed += 1;
          if (itemsPassed < 2) {
            return new Response(
              JSON.stringify({
                passed: true,
                skill_promoted: false,
                items_passed_in_round: 1,
                items_required: 2,
                stage: null,
                stage2_method: null,
                attempts_remaining: 3,
                explanation: "First check item explanation.",
              }),
              { status: 200 },
            );
          }
          promoted = true;
          return new Response(
            JSON.stringify({
              passed: true,
              skill_promoted: true,
              items_passed_in_round: 2,
              items_required: 2,
              stage: "learning_completed",
              stage2_method: "check_passed",
              confidence: 0.35,
              explanation: "Second check item explanation.",
            }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/student/skills/sk-sql-1/check-item")) {
          return new Response(
            JSON.stringify({
              error: {
                code: "LEARNING_CHECK_COOLDOWN_ACTIVE",
                message: "Review this skill's resources before retrying after 24 hours.",
                next_allowed_at: "2026-12-14T12:20:00Z",
                retry_after_seconds: 86400,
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
    fireEvent.click((await screen.findAllByRole("button", { name: /Start short check/i }))[0]);
    const dialog = await screen.findByRole("region", { name: /Stage 2 Short Check/i });

    // Item 1 of 2 passes -> does NOT mark skill complete yet! Prompts for item 2 of 2!
    fireEvent.click(await within(dialog).findByRole("radio", { name: /Correct option 1/i }));
    fireEvent.click(within(dialog).getByRole("button", { name: /Submit check answer/i }));
    await waitFor(() =>
      expect(within(dialog).getAllByText(/1 of 2 items passed/i).length).toBeGreaterThanOrEqual(1),
    );
    expect(screen.queryByText(/Stage 2 verified/i)).not.toBeInTheDocument();

    // Continue to Item 2 of 2 -> passes -> shows 'passed a short check' (never 'verified')!
    fireEvent.click(within(dialog).getByRole("button", { name: /Continue to check item 2 of 2/i }));
    fireEvent.click(await within(dialog).findByRole("radio", { name: /Correct option 2/i }));
    fireEvent.click(within(dialog).getByRole("button", { name: /Submit check answer/i }));
    expect(await within(dialog).findByText(/Learning completed — passed a short check/i)).toBeInTheDocument();
    expect(within(dialog).queryByText(/verified/i)).not.toBeInTheDocument();

    const spreadsheetsSection = screen.getByRole("heading", { name: /^Spreadsheets$/i }).closest("section") as HTMLElement;
    expect(await within(spreadsheetsSection).findByText(/^Passed a short check$/i)).toBeInTheDocument();

    // Open check on sk-sql-1 under 409 cooldown -> renders 24h cooldown alert + resources notice cleanly
    const sqlSection = screen.getByRole("heading", { name: /^SQL$/i }).closest("section") as HTMLElement;
    fireEvent.click(within(sqlSection).getByRole("button", { name: /Start short check/i }));
    const alertBox = await screen.findByRole("alert");
    expect(alertBox).toHaveTextContent(/24-hour cooldown active/i);
    expect(alertBox).toHaveTextContent(/Review this skill's resources/i);
  });
});
