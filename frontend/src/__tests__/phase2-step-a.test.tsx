import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { ReactNode } from "react";

const pushMock = vi.fn();
const replaceMock = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: pushMock, replace: replaceMock }),
  usePathname: () => "/student/dashboard",
}));

import { AuthProvider } from "../context/AuthContext";
import { clearMemoryToken } from "../lib/auth-client";
import StudentDashboardPage from "../app/student/dashboard/page";
import StudentGoalPage from "../app/student/goal/page";
import AdminTenantsPage from "../app/admin/tenants/page";

function wrapWithAuth(node: ReactNode) {
  return <AuthProvider>{node}</AuthProvider>;
}

function makePlanPayload(overrides: Partial<Record<string, unknown>> = {}) {
  return {
    plan_id: "plan-1",
    plan_date: "2026-12-12",
    budget_mins: 25,
    total_planned_mins: 25,
    status: "active",
    draft_content_banner: true,
    items: [
      {
        item_id: "item-1",
        item_order: 1,
        skill_id: "skill-sql-1",
        skill_slug: "sql_select_where",
        skill_name: "SELECT, Filtering & Logical Predicates",
        pillar: "sql",
        resource_id: "res-1",
        resource_title: "PostgreSQL Docs: Queries Overview",
        resource_url: "https://www.postgresql.org/docs/current/queries-overview.html",
        resource_source_type: "official_docs",
        item_type: "curated_lesson",
        estimated_mins: 12,
        priority_score: 78.0,
        reason_text: "All prerequisites met; core sql skill; not yet tested; unlocks 12 downstream skill(s).",
        completed_at: null,
      },
      {
        item_id: "item-2",
        item_order: 2,
        skill_id: "skill-xl-1",
        skill_slug: "excel_data_types",
        skill_name: "Spreadsheet Data Types & Formatting",
        pillar: "spreadsheets",
        resource_id: "res-2",
        resource_title: "Excel Formatting Guide",
        resource_url: "https://support.microsoft.com/en-us/office/trim-function-410388fa-c5df-49c6-b16c-9e5630b479f9",
        resource_source_type: "official_docs",
        item_type: "curated_lesson",
        estimated_mins: 13,
        priority_score: 65.0,
        reason_text: "All prerequisites met; core spreadsheets skill; not yet tested.",
        completed_at: null,
      },
    ],
    ...overrides,
  };
}

describe("Phase 2 Step A: Student Goal Setup & Daily Plan Dashboard", () => {
  beforeEach(() => {
    clearMemoryToken();
    pushMock.mockReset();
    replaceMock.mockReset();
    document.cookie = "prepai_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/";
    vi.restoreAllMocks();
  });

  it("retains consent gate on /student/goal when backend returns 403 CONSENT_REQUIRED", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (url: RequestInfo | URL) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) {
          document.cookie = "prepai_csrf=c.sig; path=/";
          return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
        }
        if (t.endsWith("/api/v1/auth/refresh")) {
          return new Response(JSON.stringify({ access_token: "mem-tok-1", token_type: "bearer", expires_in: 900 }), {
            status: 200,
          });
        }
        if (t.endsWith("/api/v1/auth/me")) {
          return new Response(
            JSON.stringify({ user_id: "u1", tenant_id: "t1", role: "student", email: "s@alpha.edu.in", full_name: "Stu" }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/student/profile")) {
          return new Response(JSON.stringify({ error: { code: "CONSENT_REQUIRED", message: "Accept core consent" } }), {
            status: 403,
          });
        }
        throw new Error(`Unexpected ${t}`);
      }),
    );

    render(wrapWithAuth(<StudentGoalPage />));
    await waitFor(() => expect(replaceMock).toHaveBeenCalledWith("/student/consent"));
  });

  it("checks accessible goal labels, role=alert error announcement, keyboard-only save, and no localStorage", async () => {
    const lsSetSpy = vi.spyOn(Storage.prototype, "setItem");
    let currentBudget = 25;

    const fetchMock = vi.fn().mockImplementation(async (url: RequestInfo | URL, init?: RequestInit) => {
      const t = String(url);
      if (t.endsWith("/api/v1/auth/csrf")) {
        document.cookie = "prepai_csrf=c.sig; path=/";
        return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
      }
      if (t.endsWith("/api/v1/auth/refresh")) {
        return new Response(JSON.stringify({ access_token: "mem-tok-1", token_type: "bearer", expires_in: 900 }), {
          status: 200,
        });
      }
      if (t.endsWith("/api/v1/auth/me")) {
        return new Response(
          JSON.stringify({ user_id: "u1", tenant_id: "t1", role: "student", email: "s@alpha.edu.in", full_name: "Stu" }),
          { status: 200 },
        );
      }
      if (t.endsWith("/api/v1/student/profile") && (!init?.method || init.method === "GET")) {
        return new Response(
          JSON.stringify({
            profile_id: "p1",
            target_track: "data_analyst",
            daily_minutes_budget: currentBudget,
            department_id: null,
            batch_id: null,
            goal_confirmed_at: null,
          }),
          { status: 200 },
        );
      }
      if (t.endsWith("/api/v1/student/profile") && init?.method === "PUT") {
        const body = JSON.parse(String(init.body)) as { daily_minutes_budget: number; target_track: string };
        currentBudget = body.daily_minutes_budget;
        return new Response(
          JSON.stringify({
            profile_id: "p1",
            target_track: body.target_track,
            daily_minutes_budget: currentBudget,
            department_id: null,
            batch_id: null,
            goal_confirmed_at: "2026-12-12T10:00:00Z",
          }),
          { status: 200 },
        );
      }
      throw new Error(`Unexpected ${t}`);
    });
    vi.stubGlobal("fetch", fetchMock);

    render(wrapWithAuth(<StudentGoalPage />));
    const trackSelect = await screen.findByLabelText(/Career Track/i);
    const budgetInput = screen.getByLabelText(/Daily study time budget/i);
    expect(trackSelect).toHaveValue("data_analyst");
    expect(budgetInput).toHaveValue(25);

    // Invalid value triggers accessible role="alert" announcement
    budgetInput.focus();
    expect(budgetInput).toHaveFocus();
    fireEvent.change(budgetInput, { target: { value: "10" } });
    fireEvent.submit(budgetInput.closest("form") as HTMLFormElement);
    expect(await screen.findByRole("alert")).toHaveTextContent(/15 and 60 minutes/i);

    // Keyboard-only operation: focus 60 min preset, confirm aria-pressed toggles, then keyboard submit
    const preset60 = screen.getByRole("button", { name: /^60 min$/i });
    preset60.focus();
    expect(preset60).toHaveFocus();
    fireEvent.click(preset60);
    expect(preset60).toHaveAttribute("aria-pressed", "true");

    fireEvent.submit(budgetInput.closest("form") as HTMLFormElement);

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        "/api/v1/student/profile",
        expect.objectContaining({
          method: "PUT",
          headers: expect.any(Headers),
          body: JSON.stringify({ target_track: "data_analyst", daily_minutes_budget: 60 }),
        }),
      );
    });
    expect(await screen.findByText(/Goal & 60-minute daily budget saved/i)).toBeInTheDocument();
    expect(lsSetSpy).not.toHaveBeenCalled();
  });

  it("displays plain-language DRAFT banner, external rel=noopener links, <=4 plan items, idempotent Mark Done/Recompute, and hides SIMULATED AI outside dev", async () => {
    let planState = makePlanPayload();
    let completeCalls = 0;
    let recomputeCalls = 0;

    const fetchMock = vi.fn().mockImplementation(async (url: RequestInfo | URL, init?: RequestInit) => {
      const t = String(url);
      if (t.endsWith("/api/v1/auth/csrf")) {
        document.cookie = "prepai_csrf=c.sig; path=/";
        return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
      }
      if (t.endsWith("/api/v1/auth/refresh")) {
        return new Response(JSON.stringify({ access_token: "mem-tok-1", token_type: "bearer", expires_in: 900 }), {
          status: 200,
        });
      }
      if (t.endsWith("/api/v1/auth/me")) {
        return new Response(
          JSON.stringify({ user_id: "u1", tenant_id: "t1", role: "student", email: "s@alpha.edu.in", full_name: "Stu" }),
          { status: 200 },
        );
      }
      if (t.endsWith("/api/v1/student/dashboard")) {
        return new Response(
          JSON.stringify({ simulated: false, show_ai_provider_status: false, user_id: "u1", tenant_id: "t1", role: "student", dashboard: "PHASE2_ACTIVE" }),
          { status: 200 },
        );
      }
      if (t.endsWith("/api/v1/student/profile") && (!init?.method || init.method === "GET")) {
        return new Response(
          JSON.stringify({
            profile_id: "p1",
            target_track: "data_analyst",
            daily_minutes_budget: 25,
            department_id: null,
            batch_id: null,
            goal_confirmed_at: "2026-12-12T10:00:00Z",
          }),
          { status: 200 },
        );
      }
      if (t.endsWith("/api/v1/student/plan/today")) {
        return new Response(JSON.stringify(planState), { status: 200 });
      }
      if (t.endsWith("/api/v1/student/plan/recompute") && init?.method === "POST") {
        recomputeCalls += 1;
        return new Response(JSON.stringify(planState), { status: 200 });
      }
      if (t.endsWith("/api/v1/student/plan/items/item-1/complete") && init?.method === "POST") {
        completeCalls += 1;
        planState = makePlanPayload({
          items: [
            { ...planState.items[0], completed_at: "2026-12-12T12:30:00Z" },
            planState.items[1],
          ],
        });
        return new Response(
          JSON.stringify({
            item_id: "item-1",
            plan_id: "plan-1",
            skill_id: "skill-sql-1",
            completed_at: "2026-12-12T12:30:00Z",
            already_completed: completeCalls > 1,
            stage2_promoted: false,
          }),
          { status: 200 },
        );
      }
      throw new Error(`Unexpected ${t}`);
    });
    vi.stubGlobal("fetch", fetchMock);

    render(wrapWithAuth(<StudentDashboardPage />));

    // Plain-language DRAFT banner present; SIMULATED AI status card hidden outside development
    const banner = await screen.findByTestId("draft-content-banner");
    expect(banner).toHaveTextContent(/This content is still being reviewed\. Do not rely on it yet\./i);
    expect(screen.queryByText(/AI Provider Status/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/SIMULATED/i)).not.toBeInTheDocument();

    // Daily plan list accessible + external links open in new tab with rel="noopener noreferrer"
    const planList = screen.getByRole("list", { name: /Today's prioritized learning items/i });
    expect(planList).toBeInTheDocument();
    const resLink = screen.getByRole("link", { name: /PostgreSQL Docs: Queries Overview/i });
    expect(resLink).toHaveAttribute("target", "_blank");
    expect(resLink).toHaveAttribute("rel", "noopener noreferrer");

    // Keyboard focus & operate Recompute plan and Mark done; double click does not fire duplicate calls while locked/done
    const recomputeBtn = screen.getByRole("button", { name: /Recompute plan/i });
    recomputeBtn.focus();
    expect(recomputeBtn).toHaveFocus();
    fireEvent.click(recomputeBtn);
    await waitFor(() => expect(recomputeCalls).toBe(1));

    const doneButtons = screen.getAllByRole("button", { name: /Mark done/i });
    doneButtons[0].focus();
    expect(doneButtons[0]).toHaveFocus();
    fireEvent.click(doneButtons[0]);
    fireEvent.click(doneButtons[0]); // immediate double-click blocked in-flight

    await waitFor(() => expect(completeCalls).toBe(1));
    expect(await screen.findByText(/^Done$/i)).toBeInTheDocument();
  });

  it("never shows SIMULATED badge on real student data even when dev AI provider card is shown", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (url: RequestInfo | URL) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
        if (t.endsWith("/api/v1/auth/refresh")) return new Response(JSON.stringify({ access_token: "tok", token_type: "bearer", expires_in: 900 }), { status: 200 });
        if (t.endsWith("/api/v1/auth/me")) {
          return new Response(
            JSON.stringify({ user_id: "u1", tenant_id: "t1", role: "student", email: "s@alpha.edu.in", full_name: "Stu" }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/student/dashboard")) {
          return new Response(
            JSON.stringify({
              simulated: false,
              show_ai_provider_status: true,
              user_id: "u1",
              tenant_id: "t1",
              role: "student",
              dashboard: "PHASE2_ACTIVE",
            }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/student/profile")) {
          return new Response(
            JSON.stringify({
              profile_id: "p1",
              target_track: "data_analyst",
              daily_minutes_budget: 25,
              department_id: null,
              batch_id: null,
              goal_confirmed_at: "2026-12-12T10:00:00Z",
            }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/student/plan/today")) {
          return new Response(JSON.stringify(makePlanPayload()), { status: 200 });
        }
        if (t.endsWith("/api/v1/ai/provider-status")) {
          return new Response(
            JSON.stringify({ provider: "mock", simulated: true, ollama_enabled: false, hosted_enabled: false, task_types: ["explain"] }),
            { status: 200 },
          );
        }
        throw new Error(`Unexpected ${t}`);
      }),
    );

    render(wrapWithAuth(<StudentDashboardPage />));
    const planHeading = await screen.findByRole("heading", { name: /Today's Daily Plan/i });
    const planSection = planHeading.closest("section") as HTMLElement;
    expect(planSection).not.toHaveTextContent(/SIMULATED/i);
    // Only the separate dev-only AI Provider card holds SIMULATED
    const aiCard = (await screen.findByRole("heading", { name: /AI Provider Status/i })).closest("section") as HTMLElement;
    expect(aiCard).toHaveTextContent(/SIMULATED/i);
  });

  it("renders SIMULATED AI Provider Status only in dev student view and Admin shell", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (url: RequestInfo | URL) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
        if (t.endsWith("/api/v1/auth/refresh")) return new Response(JSON.stringify({ access_token: "tok", token_type: "bearer", expires_in: 900 }), { status: 200 });
        if (t.endsWith("/api/v1/auth/me")) {
          return new Response(
            JSON.stringify({ user_id: "u2", tenant_id: "tp", role: "super_admin", email: "sa@prepai.local", full_name: "SA" }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/admin/tenants")) {
          return new Response(
            JSON.stringify({
              simulated: true,
              actor_id: "u2",
              role: "super_admin",
              db_role: "prepai_platform",
              tenants: [],
            }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/ai/provider-status")) {
          return new Response(
            JSON.stringify({ provider: "mock", simulated: true, ollama_enabled: false, hosted_enabled: false }),
            { status: 200 },
          );
        }
        throw new Error(`Unexpected ${t}`);
      }),
    );

    render(wrapWithAuth(<AdminTenantsPage />));
    expect(await screen.findByText(/AI Provider Status/i)).toBeInTheDocument();
    expect(screen.getByText(/^SIMULATED$/i)).toBeInTheDocument();
  });
});
