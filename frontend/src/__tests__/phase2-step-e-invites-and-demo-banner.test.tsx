import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { ReactNode } from "react";

const pushMock = vi.fn();
const replaceMock = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: pushMock, replace: replaceMock }),
  usePathname: () => "/university/invites",
}));

import { AuthProvider } from "../context/AuthContext";
import { clearMemoryToken } from "../lib/auth-client";
import StudentDashboardPage from "../app/student/dashboard/page";
import UniversityInvitesPage from "../app/university/invites/page";

function wrapWithAuth(node: ReactNode) {
  return <AuthProvider>{node}</AuthProvider>;
}

describe("Phase 2 Step E: Admin Invite UI & SYNTHETIC DEMO DATA Banner", () => {
  beforeEach(() => {
    clearMemoryToken();
    pushMock.mockReset();
    replaceMock.mockReset();
    document.cookie = "prepai_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/";
    vi.restoreAllMocks();
  });

  it("blocks university_staff and student from /university/invites with Access Restricted", async () => {
    for (const role of ["university_staff", "student"] as const) {
      clearMemoryToken();
      vi.stubGlobal(
        "fetch",
        vi.fn().mockImplementation(async (url: RequestInfo | URL) => {
          const t = String(url);
          if (t.endsWith("/api/v1/auth/csrf")) return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
          if (t.endsWith("/api/v1/auth/refresh")) return new Response(JSON.stringify({ access_token: "tok", token_type: "bearer", expires_in: 900 }), { status: 200 });
          if (t.endsWith("/api/v1/auth/me")) {
            return new Response(JSON.stringify({ user_id: "u", tenant_id: "t1", role, email: `${role}@a.edu`, full_name: role, is_synthetic_demo: false }), { status: 200 });
          }
          throw new Error(`Unexpected ${t}`);
        }),
      );

      const { unmount } = render(wrapWithAuth(<UniversityInvitesPage />));
      expect(await screen.findByText(/Access Restricted/i)).toBeInTheDocument();
      expect(screen.queryByRole("button", { name: /Send invite/i })).not.toBeInTheDocument();
      unmount();
    }
  });

  it("lets university_admin send an invite with optional dept/batch, see status counts, revoke pending invite, handle 429, and never show user search", async () => {
    const lsSpy = vi.spyOn(Storage.prototype, "setItem");
    const pendingInvites: Array<{
      id: string;
      email: string;
      role: string;
      department_id: string | null;
      batch_id: string | null;
      expires_at: string;
      created_at: string;
    }> = [
      {
        id: "inv-existing",
        email: "old.pending@a.edu",
        role: "student",
        department_id: "d1",
        batch_id: null,
        expires_at: "2026-12-20T00:00:00Z",
        created_at: "2026-12-13T00:00:00Z",
      },
    ];
    let counts = { pending: 1, accepted: 4, revoked: 0, expired: 1 };
    let postAttempt = 0;

    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (url: RequestInfo | URL, init?: RequestInit) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
        if (t.endsWith("/api/v1/auth/refresh")) return new Response(JSON.stringify({ access_token: "tok", token_type: "bearer", expires_in: 900 }), { status: 200 });
        if (t.endsWith("/api/v1/auth/me")) {
          return new Response(
            JSON.stringify({
              user_id: "adm1",
              tenant_id: "t1",
              role: "university_admin",
              email: "admin@a.edu",
              full_name: "Admin",
              is_synthetic_demo: false,
            }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/university/departments")) {
          return new Response(JSON.stringify({ departments: [{ id: "d1", code: "CSE", name: "Computer Science", is_active: true }] }), { status: 200 });
        }
        if (t.endsWith("/api/v1/university/batches")) {
          return new Response(JSON.stringify({ batches: [{ id: "b1", code: "2027", label: "Batch 2027", is_active: true }] }), { status: 200 });
        }
        if (t.endsWith("/api/v1/admin/invites") && (!init?.method || init.method === "GET")) {
          return new Response(JSON.stringify({ counts, invites: [...pendingInvites] }), { status: 200 });
        }
        if (t.endsWith("/api/v1/admin/invites") && init?.method === "POST") {
          postAttempt += 1;
          if (postAttempt === 2) {
            return new Response(
              JSON.stringify({ error: { code: "RATE_LIMIT_EXCEEDED", message: "Too many invite requests." } }),
              { status: 429 },
            );
          }
          const body = JSON.parse(String(init.body)) as { email: string; role: string; department_id?: string | null; batch_id?: string | null };
          const created = {
            id: "inv-new",
            email: body.email,
            role: body.role,
            department_id: body.department_id ?? null,
            batch_id: body.batch_id ?? null,
            expires_at: "2026-12-21T00:00:00Z",
            created_at: "2026-12-14T00:00:00Z",
          };
          pendingInvites.unshift(created);
          counts = { ...counts, pending: counts.pending + 1 };
          return new Response(JSON.stringify(created), { status: 201 });
        }
        if (t.endsWith("/api/v1/admin/invites/inv-new/revoke") && init?.method === "POST") {
          const idx = pendingInvites.findIndex((i) => i.id === "inv-new");
          if (idx >= 0) pendingInvites.splice(idx, 1);
          counts = { ...counts, pending: counts.pending - 1, revoked: counts.revoked + 1 };
          return new Response(JSON.stringify({ revoked: true, invite_id: "inv-new" }), { status: 200 });
        }
        throw new Error(`Unexpected ${t}`);
      }),
    );

    render(wrapWithAuth(<UniversityInvitesPage />));

    expect(await screen.findByText("old.pending@a.edu")).toBeInTheDocument();
    expect(screen.getByTestId("invite-count-accepted")).toHaveTextContent("4");
    expect(screen.getByTestId("invite-count-pending")).toHaveTextContent("1");
    expect(screen.queryByPlaceholderText(/search/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/SYNTHETIC DEMO DATA/i)).not.toBeInTheDocument();

    fireEvent.change(screen.getByLabelText(/Recipient email/i), { target: { value: "fresh.stu@a.edu" } });
    fireEvent.change(screen.getByLabelText(/Department \(optional\)/i), { target: { value: "d1" } });
    fireEvent.change(screen.getByLabelText(/Batch \(optional\)/i), { target: { value: "b1" } });
    fireEvent.submit(screen.getByLabelText(/Recipient email/i).closest("form") as HTMLFormElement);

    expect(await screen.findByText(/Invite created for fresh\.stu@a\.edu/i)).toBeInTheDocument();
    expect(screen.getByTestId("invite-count-pending")).toHaveTextContent("2");

    // Revoke fresh.stu@a.edu
    const revokeBtns = screen.getAllByRole("button", { name: /Revoke invite/i });
    fireEvent.click(revokeBtns[0]);
    await waitFor(() => expect(screen.getByTestId("invite-count-revoked")).toHaveTextContent("1"));
    expect(screen.queryByText("fresh.stu@a.edu")).not.toBeInTheDocument();

    // 429 rate-limit error announced via role=alert
    fireEvent.change(screen.getByLabelText(/Recipient email/i), { target: { value: "throttled@a.edu" } });
    fireEvent.submit(screen.getByLabelText(/Recipient email/i).closest("form") as HTMLFormElement);
    expect(await screen.findByRole("alert")).toHaveTextContent(/Too many invite requests\./i);
    expect(lsSpy).not.toHaveBeenCalled();
  });

  it("displays visible SYNTHETIC DEMO DATA banner across screens when authenticated in synthetic demo tenant", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (url: RequestInfo | URL) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
        if (t.endsWith("/api/v1/auth/refresh")) return new Response(JSON.stringify({ access_token: "tok", token_type: "bearer", expires_in: 900 }), { status: 200 });
        if (t.endsWith("/api/v1/auth/me")) {
          return new Response(
            JSON.stringify({
              user_id: "s1",
              tenant_id: "tdemo",
              role: "student",
              email: "student.01@cohort-demo.example.test",
              full_name: "Synthetic Student 01",
              is_synthetic_demo: true,
            }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/student/dashboard")) return new Response(JSON.stringify({ simulated: false, show_ai_provider_status: false }), { status: 200 });
        if (t.endsWith("/api/v1/student/profile")) return new Response(JSON.stringify({ target_track: "data_analyst", daily_minutes_budget: 25, goal_confirmed_at: "2026-12-13T00:00:00Z" }), { status: 200 });
        if (t.endsWith("/api/v1/student/plan/today")) return new Response(JSON.stringify({ plan_date: "2026-12-14", budget_mins: 25, total_planned_mins: 0, draft_content_banner: true, items: [] }), { status: 200 });
        throw new Error(`Unexpected ${t}`);
      }),
    );

    render(wrapWithAuth(<StudentDashboardPage />));
    expect((await screen.findAllByText(/SYNTHETIC DEMO DATA/i)).length).toBeGreaterThanOrEqual(1);
  });
});
