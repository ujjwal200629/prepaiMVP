import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { ReactNode } from "react";

const pushMock = vi.fn();
const replaceMock = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: pushMock, replace: replaceMock }),
  usePathname: () => "/university/dashboard",
}));

import { AuthProvider } from "../context/AuthContext";
import { clearMemoryToken } from "../lib/auth-client";
import UniversityDashboardPage from "../app/university/dashboard/page";

function wrapWithAuth(node: ReactNode) {
  return <AuthProvider>{node}</AuthProvider>;
}

function makeAnalyticsPayload(overrides: Partial<Record<string, unknown>> = {}) {
  return {
    privacy_policy: {
      min_cohort_size: 5,
      complementary_suppression: true,
      per_student_views_enabled: false,
    },
    overall: {
      key: "overall",
      total_students: 12,
      completed_students: 8,
      completion_rate_pct: 66.7,
      suppressed: false,
      suppression_reason: null,
      completion_suppressed: false,
      completion_suppression_reason: null,
    },
    by_department: [
      {
        key: "CSE",
        department_id: "dept-cse",
        code: "CSE",
        name: "Computer Science",
        total_students: 8,
        completed_students: 6,
        completion_rate_pct: 75.0,
        suppressed: false,
        suppression_reason: null,
        completion_suppressed: false,
        completion_suppression_reason: null,
      },
      {
        key: "ECE",
        department_id: "dept-ece",
        code: "ECE",
        name: "Electronics",
        total_students: null,
        completed_students: null,
        completion_rate_pct: null,
        suppressed: true,
        suppression_reason: "cohort_below_threshold_5",
        completion_suppressed: true,
        completion_suppression_reason: "cohort_below_threshold_5",
      },
    ],
    by_batch: [
      {
        key: "2027",
        batch_id: "batch-2027",
        code: "2027",
        label: "Batch 2027",
        total_students: 12,
        completed_students: 8,
        completion_rate_pct: 66.7,
        suppressed: false,
        suppression_reason: null,
        completion_suppressed: false,
        completion_suppression_reason: null,
      },
    ],
    pillar_distribution: [
      {
        pillar: "sql",
        is_provisional: true,
        band_counts: {
          needs_foundation: null,
          developing: 6,
          strong_baseline: null,
          insufficient_items: 0,
        },
      },
    ],
    ...overrides,
  };
}

describe("Phase 2 Step D: University Aggregate Analytics & Admin/Staff Views", () => {
  beforeEach(() => {
    clearMemoryToken();
    pushMock.mockReset();
    replaceMock.mockReset();
    document.cookie = "prepai_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/";
    vi.restoreAllMocks();
  });

  it("blocks student role cleanly via Access Restricted", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (url: RequestInfo | URL) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
        if (t.endsWith("/api/v1/auth/refresh")) return new Response(JSON.stringify({ access_token: "tok", token_type: "bearer", expires_in: 900 }), { status: 200 });
        if (t.endsWith("/api/v1/auth/me")) {
          return new Response(JSON.stringify({ user_id: "u1", tenant_id: "t1", role: "student", email: "s@a.edu", full_name: "Stu" }), { status: 200 });
        }
        throw new Error(`Unexpected ${t}`);
      }),
    );

    render(wrapWithAuth(<UniversityDashboardPage />));
    expect(await screen.findByText(/Access Restricted/i)).toBeInTheDocument();
  });

  it("renders aggregate-only read-only dashboard for university_staff with 'hidden to protect privacy' labels, no SIMULATED badge, and zero write forms", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (url: RequestInfo | URL) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
        if (t.endsWith("/api/v1/auth/refresh")) return new Response(JSON.stringify({ access_token: "tok", token_type: "bearer", expires_in: 900 }), { status: 200 });
        if (t.endsWith("/api/v1/auth/me")) {
          return new Response(JSON.stringify({ user_id: "u2", tenant_id: "t1", role: "university_staff", email: "staff@a.edu", full_name: "Staff" }), { status: 200 });
        }
        if (t.endsWith("/api/v1/university/analytics")) return new Response(JSON.stringify(makeAnalyticsPayload()), { status: 200 });
        if (t.endsWith("/api/v1/university/departments")) {
          return new Response(JSON.stringify({ departments: [{ id: "d1", code: "CSE", name: "Computer Science", is_active: true }] }), { status: 200 });
        }
        if (t.endsWith("/api/v1/university/batches")) {
          return new Response(JSON.stringify({ batches: [{ id: "b1", code: "2027", label: "Batch 2027", is_active: true }] }), { status: 200 });
        }
        throw new Error(`Unexpected ${t}`);
      }),
    );

    render(wrapWithAuth(<UniversityDashboardPage />));

    const completionCells = await screen.findAllByText(/8 of 12/i);
    expect(completionCells.length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText(/Group summaries only/i)).toBeInTheDocument();
    expect(screen.queryByText(/SIMULATED/i)).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /export|download|csv/i })).not.toBeInTheDocument();
    expect(screen.queryByPlaceholderText(/search student/i)).not.toBeInTheDocument();

    // Completion metrics, denominator & unassigned explanation, suppressed cell labels
    expect(screen.getAllByText(/hidden to protect privacy/i).length).toBeGreaterThanOrEqual(3);
    expect(screen.getByText(/Why numbers may be missing: cohorts with fewer than 5 students/i)).toBeInTheDocument();
    expect(
      screen.getByText(/all active, email-verified students registered in your institution.*appear only in Overall Institution totals/i),
    ).toBeInTheDocument();

    // Read-only view for university_staff: NO Create department, Create batch, or Exact-Email assignment controls
    expect(screen.getByText(/Read-only access: only a University Admin/i)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Create department/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Create batch/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Assign to cohort/i })).not.toBeInTheDocument();
  });

  it("allows university_admin to create departments/batches and run narrow exact-email assignment (max 200, uniform count, no user search)", async () => {
    const lsSpy = vi.spyOn(Storage.prototype, "setItem");
    const departments = [{ id: "d1", code: "CSE", name: "Computer Science", is_active: true }];
    const batches = [{ id: "b1", code: "2027", label: "Batch 2027", is_active: true }];
    let deptPosts = 0;

    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (url: RequestInfo | URL, init?: RequestInit) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
        if (t.endsWith("/api/v1/auth/refresh")) return new Response(JSON.stringify({ access_token: "tok", token_type: "bearer", expires_in: 900 }), { status: 200 });
        if (t.endsWith("/api/v1/auth/me")) {
          return new Response(JSON.stringify({ user_id: "u3", tenant_id: "t1", role: "university_admin", email: "adm@a.edu", full_name: "Admin" }), { status: 200 });
        }
        if (t.endsWith("/api/v1/university/analytics")) return new Response(JSON.stringify(makeAnalyticsPayload()), { status: 200 });
        if (t.endsWith("/api/v1/university/departments") && (!init?.method || init.method === "GET")) {
          return new Response(JSON.stringify({ departments }), { status: 200 });
        }
        if (t.endsWith("/api/v1/university/departments") && init?.method === "POST") {
          deptPosts += 1;
          const body = JSON.parse(String(init.body)) as { code: string; name: string };
          if (body.code === "DUP") {
            return new Response(JSON.stringify({ error: { code: "CONFLICT", message: "Department code already exists." } }), { status: 409 });
          }
          const created = { id: "d2", code: body.code, name: body.name, is_active: true };
          departments.push(created);
          return new Response(JSON.stringify(created), { status: 201 });
        }
        if (t.endsWith("/api/v1/university/batches") && (!init?.method || init.method === "GET")) {
          return new Response(JSON.stringify({ batches }), { status: 200 });
        }
        if (t.endsWith("/api/v1/university/batches") && init?.method === "POST") {
          const body = JSON.parse(String(init.body)) as { code: string; label: string };
          const created = { id: "b2", code: body.code, label: body.label, is_active: true };
          batches.push(created);
          return new Response(JSON.stringify(created), { status: 201 });
        }
        if (t.endsWith("/api/v1/university/assignments/by-email") && init?.method === "POST") {
          return new Response(JSON.stringify({ assignments_applied: 1 }), { status: 200 });
        }
        throw new Error(`Unexpected ${t}`);
      }),
    );

    render(wrapWithAuth(<UniversityDashboardPage />));

    const deptCodeInput = await screen.findByLabelText(/Department code/i);
    const deptNameInput = screen.getByLabelText(/Department name/i);
    const createDeptBtn = screen.getByRole("button", { name: /Create department/i });

    // Error triggers role=alert cleanly
    fireEvent.change(deptCodeInput, { target: { value: "DUP" } });
    fireEvent.change(deptNameInput, { target: { value: "Duplicate" } });
    fireEvent.submit(deptCodeInput.closest("form") as HTMLFormElement);
    expect(await screen.findByRole("alert")).toHaveTextContent(/Department code already exists\./i);

    // Valid creation updates department list & batch creation works via keyboard/form submit
    fireEvent.change(deptCodeInput, { target: { value: "IT" } });
    fireEvent.change(deptNameInput, { target: { value: "Information Technology" } });
    createDeptBtn.focus();
    expect(createDeptBtn).toHaveFocus();
    fireEvent.submit(deptCodeInput.closest("form") as HTMLFormElement);

    await waitFor(() => expect(deptPosts).toBe(2));
    expect((await screen.findAllByText(/Information Technology/i)).length).toBeGreaterThanOrEqual(1);

    fireEvent.change(screen.getByLabelText(/Batch code/i), { target: { value: "2028" } });
    fireEvent.change(screen.getByLabelText(/Batch label/i), { target: { value: "Class of 2028" } });
    fireEvent.submit(screen.getByLabelText(/Batch code/i).closest("form") as HTMLFormElement);
    expect((await screen.findAllByText(/Class of 2028/i)).length).toBeGreaterThanOrEqual(1);

    // Narrow Option B exact-email cohort assignment: enforces 200 cap client-side + displays uniform count only
    const emailBox = screen.getByLabelText(/Registered student emails/i);
    const tooMany = Array.from({ length: 201 }, (_, i) => `s${i}@a.edu`).join("\n");
    fireEvent.change(emailBox, { target: { value: tooMany } });
    fireEvent.submit(emailBox.closest("form") as HTMLFormElement);
    expect(await screen.findByRole("alert")).toHaveTextContent(/Maximum 200 emails per request/i);

    fireEvent.change(screen.getByLabelText(/Target department/i), { target: { value: "d1" } });
    fireEvent.change(emailBox, { target: { value: "stu1@a.edu\nmissing@a.edu" } });
    fireEvent.submit(emailBox.closest("form") as HTMLFormElement);
    expect(await screen.findByText(/1 assignment\(s\) applied\./i)).toBeInTheDocument();
    expect(lsSpy).not.toHaveBeenCalled();
  });

  it("renders honest empty states for a brand-new tenant with 0 students at 375px phone width", async () => {
    Object.defineProperty(window, "innerWidth", { writable: true, configurable: true, value: 375 });
    const emptyAnalytics = makeAnalyticsPayload({
      overall: {
        key: "overall",
        total_students: 0,
        completed_students: 0,
        completion_rate_pct: 0.0,
        suppressed: false,
        suppression_reason: null,
        completion_suppressed: false,
        completion_suppression_reason: null,
      },
      by_department: [],
      by_batch: [],
      pillar_distribution: [],
    });

    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (url: RequestInfo | URL) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
        if (t.endsWith("/api/v1/auth/refresh")) return new Response(JSON.stringify({ access_token: "tok", token_type: "bearer", expires_in: 900 }), { status: 200 });
        if (t.endsWith("/api/v1/auth/me")) {
          return new Response(JSON.stringify({ user_id: "u2", tenant_id: "t1", role: "university_staff", email: "staff@new.edu", full_name: "Staff" }), { status: 200 });
        }
        if (t.endsWith("/api/v1/university/analytics")) return new Response(JSON.stringify(emptyAnalytics), { status: 200 });
        if (t.endsWith("/api/v1/university/departments")) return new Response(JSON.stringify({ departments: [] }), { status: 200 });
        if (t.endsWith("/api/v1/university/batches")) return new Response(JSON.stringify({ batches: [] }), { status: 200 });
        throw new Error(`Unexpected ${t}`);
      }),
    );

    render(wrapWithAuth(<UniversityDashboardPage />));
    expect(await screen.findByText(/No student diagnostic activity recorded yet/i)).toBeInTheDocument();
    expect(screen.getByText(/No departments configured yet\./i)).toBeInTheDocument();
    expect(screen.getByText(/No batches configured yet\./i)).toBeInTheDocument();
    expect(screen.getByText(/No pillar estimates available yet\./i)).toBeInTheDocument();
  });
});
