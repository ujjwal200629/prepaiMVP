import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { ReactNode } from "react";

const pushMock = vi.fn();
const replaceMock = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: pushMock, replace: replaceMock }),
  useSearchParams: () => new URLSearchParams(),
  usePathname: () => "/student/dashboard",
}));

import { AuthProvider } from "../context/AuthContext";
import { clearMemoryToken } from "../lib/auth-client";
import LoginPage from "../app/login/page";
import RegisterPage from "../app/register/page";
import VerifyOtpPage from "../app/verify-otp/page";
import ConsentPage from "../app/student/consent/page";
import StudentDashboardPage from "../app/student/dashboard/page";
import UniversityDashboardPage from "../app/university/dashboard/page";
import AdminTenantsPage from "../app/admin/tenants/page";

function wrapWithAuth(node: ReactNode) {
  return <AuthProvider skipInitialRefresh>{node}</AuthProvider>;
}

describe("Slice 1.4 Frontend Auth, Consent & SIMULATED Portal Shells", () => {
  beforeEach(() => {
    clearMemoryToken();
    pushMock.mockReset();
    replaceMock.mockReset();
    document.cookie = "prepai_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/";
    vi.restoreAllMocks();
  });

  it("renders LoginPage and shows generic error without enumeration on 401", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ error: { code: "INVALID_CREDENTIALS", message: "Invalid credentials." } }), {
          status: 401,
        }),
      ),
    );

    render(wrapWithAuth(<LoginPage />));
    fireEvent.change(screen.getByLabelText(/Institution Slug/i), { target: { value: "alpha-uni" } });
    fireEvent.change(screen.getByLabelText(/Email/i), { target: { value: "bad@alpha.edu.in" } });
    fireEvent.change(screen.getByLabelText(/Password/i), { target: { value: "WrongPassword123!" } });
    fireEvent.click(screen.getByRole("button", { name: /Sign in/i }));

    expect(await screen.findByText(/Invalid credentials\./i)).toBeInTheDocument();
  });

  it("wires RegisterPage and VerifyOtpPage cleanly to backend endpoints", async () => {
    const fetchMock = vi.fn().mockImplementation(async (url: RequestInfo | URL) => {
      if (String(url).endsWith("/api/v1/auth/register")) {
        return new Response(JSON.stringify({ message: "If eligible, a verification code has been sent." }), {
          status: 202,
        });
      }
      if (String(url).endsWith("/api/v1/auth/verify-otp")) {
        return new Response(JSON.stringify({ verified: true }), { status: 200 });
      }
      throw new Error(`Unexpected ${url}`);
    });
    vi.stubGlobal("fetch", fetchMock);

    const { unmount } = render(wrapWithAuth(<RegisterPage />));
    fireEvent.change(screen.getByLabelText(/Institution Slug/i), { target: { value: "alpha-uni" } });
    fireEvent.change(screen.getByLabelText(/Full Name/i), { target: { value: "Aarav" } });
    fireEvent.change(screen.getByLabelText(/Email/i), { target: { value: "new@alpha.edu.in" } });
    fireEvent.change(screen.getByLabelText(/Password/i), { target: { value: "StrongStudent123!" } });
    fireEvent.click(screen.getByRole("button", { name: /Create account/i }));
    expect(await screen.findByText(/If eligible, a verification code has been sent\./i)).toBeInTheDocument();
    unmount();

    render(wrapWithAuth(<VerifyOtpPage />));
    fireEvent.change(screen.getByLabelText(/Institution Slug/i), { target: { value: "alpha-uni" } });
    fireEvent.change(screen.getByLabelText(/Email/i), { target: { value: "new@alpha.edu.in" } });
    fireEvent.change(screen.getByLabelText(/Verification Code/i), { target: { value: "123456" } });
    fireEvent.click(screen.getByRole("button", { name: /Verify code/i }));
    expect(await screen.findByText(/Email verified/i)).toBeInTheDocument();
  });

  it("renders ConsentPage with required core_analytics, optional tenant_visibility, and history", async () => {
    const fetchMock = vi.fn().mockImplementation(async (url: RequestInfo | URL, init?: RequestInit) => {
      const target = String(url);
      if (target.endsWith("/api/v1/auth/refresh")) {
        return new Response(JSON.stringify({ access_token: "stu-tok", token_type: "bearer", expires_in: 900 }), {
          status: 200,
        });
      }
      if (target.endsWith("/api/v1/auth/csrf")) {
        document.cookie = "prepai_csrf=c.sig; path=/";
        return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
      }
      if (target.endsWith("/api/v1/auth/me")) {
        return new Response(
          JSON.stringify({ user_id: "u1", tenant_id: "t1", role: "student", email: "s@alpha.edu.in", full_name: "S" }),
          { status: 200 },
        );
      }
      if (target.endsWith("/api/v1/student/consent") && (!init?.method || init.method === "GET")) {
        return new Response(
          JSON.stringify({
            policies: {
              core_analytics: {
                purpose: "core_analytics",
                required: true,
                version: "v1.0",
                text: "Core analytics policy text",
                text_sha256: "abc123",
              },
              tenant_visibility: {
                purpose: "tenant_visibility",
                required: false,
                version: "v1.0",
                text: "Optional visibility policy text",
                text_sha256: "def456",
              },
            },
            current_status: {},
            missing_required: ["core_analytics"],
            history: [],
          }),
          { status: 200 },
        );
      }
      if (target.endsWith("/api/v1/student/consent") && init?.method === "POST") {
        return new Response(
          JSON.stringify({
            record: {
              id: "r1",
              purpose: "core_analytics",
              granted: true,
              policy_version: "v1.0",
              policy_text_sha256: "abc123",
              recorded_at: "2026-12-12T10:00:00Z",
            },
          }),
          { status: 201 },
        );
      }
      throw new Error(`Unexpected ${target}`);
    });
    vi.stubGlobal("fetch", fetchMock);

    render(
      <AuthProvider>
        <ConsentPage />
      </AuthProvider>,
    );

    expect(await screen.findByText(/Core analytics policy text/i)).toBeInTheDocument();
    expect(screen.getAllByText(/^Required$/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/^Optional$/i).length).toBeGreaterThan(0);

    fireEvent.click(screen.getAllByRole("button", { name: /^Accept$/i })[0]);
    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        "/api/v1/student/consent",
        expect.objectContaining({ method: "POST" }),
      );
    });
  });

  it("redirects StudentDashboard to /student/consent on 403 CONSENT_REQUIRED and renders SIMULATED shells", async () => {
    // 1. Student blocked -> redirects to consent
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (url: RequestInfo | URL) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) {
          document.cookie = "prepai_csrf=c.sig; path=/";
          return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
        }
        if (t.endsWith("/api/v1/auth/refresh")) {
          return new Response(JSON.stringify({ access_token: "tok", token_type: "bearer", expires_in: 900 }), {
            status: 200,
          });
        }
        if (t.endsWith("/api/v1/auth/me")) {
          return new Response(
            JSON.stringify({ user_id: "u1", tenant_id: "t1", role: "student", email: "s@alpha.edu.in", full_name: "S" }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/student/dashboard")) {
          return new Response(JSON.stringify({ error: { code: "CONSENT_REQUIRED", message: "Consent needed" } }), {
            status: 403,
          });
        }
        if (t.endsWith("/api/v1/ai/provider-status")) {
          return new Response(
            JSON.stringify({ provider: "mock", simulated: true, ollama_enabled: false, hosted_enabled: false, task_types: [] }),
            { status: 200 },
          );
        }
        throw new Error(`Unexpected ${t}`);
      }),
    );

    const { unmount } = render(
      <AuthProvider>
        <StudentDashboardPage />
      </AuthProvider>,
    );
    await waitFor(() => expect(replaceMock).toHaveBeenCalledWith("/student/consent"));
    unmount();

    // 2. University + Super Admin shells display visible SIMULATED labels
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (url: RequestInfo | URL) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) {
          document.cookie = "prepai_csrf=c.sig; path=/";
          return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
        }
        if (t.endsWith("/api/v1/auth/refresh")) {
          return new Response(JSON.stringify({ access_token: "adm-tok", token_type: "bearer", expires_in: 600 }), {
            status: 200,
          });
        }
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
              tenants: [{ id: "t1", slug: "alpha-uni", name: "Alpha Uni", status: "active", is_platform: false }],
            }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/university/overview")) {
          return new Response(
            JSON.stringify({ simulated: true, tenant_id: "t1", role: "university_admin", readiness_summary: "SIMULATED_SHELL" }),
            { status: 200 },
          );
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

    const adminView = render(
      <AuthProvider>
        <AdminTenantsPage />
      </AuthProvider>,
    );
    expect(await screen.findByText(/alpha-uni/i)).toBeInTheDocument();
    expect(screen.getByText(/prepai_platform/i)).toBeInTheDocument();
    expect(screen.getAllByText(/SIMULATED/i).length).toBeGreaterThan(0);
    adminView.unmount();

    // University dashboard test with university_admin role (Phase 2 real aggregate analytics)
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (url: RequestInfo | URL) => {
        const t = String(url);
        if (t.endsWith("/api/v1/auth/csrf")) return new Response(JSON.stringify({ csrf_token: "c.sig" }), { status: 200 });
        if (t.endsWith("/api/v1/auth/refresh")) return new Response(JSON.stringify({ access_token: "u-tok", token_type: "bearer", expires_in: 900 }), { status: 200 });
        if (t.endsWith("/api/v1/auth/me")) {
          return new Response(
            JSON.stringify({ user_id: "u3", tenant_id: "t1", role: "university_admin", email: "tpo@alpha.edu.in", full_name: "TPO" }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/university/analytics")) {
          return new Response(
            JSON.stringify({
              privacy_policy: { min_cohort_size: 5, complementary_suppression: true, per_student_views_enabled: false },
              overall: {
                key: "overall",
                total_students: 0,
                completed_students: 0,
                completion_rate_pct: 0,
                suppressed: false,
                suppression_reason: null,
                completion_suppressed: false,
                completion_suppression_reason: null,
              },
              by_department: [],
              by_batch: [],
              pillar_distribution: [],
            }),
            { status: 200 },
          );
        }
        if (t.endsWith("/api/v1/university/departments")) return new Response(JSON.stringify({ departments: [] }), { status: 200 });
        if (t.endsWith("/api/v1/university/batches")) return new Response(JSON.stringify({ batches: [] }), { status: 200 });
        throw new Error(`Unexpected ${t}`);
      }),
    );

    render(
      <AuthProvider>
        <UniversityDashboardPage />
      </AuthProvider>,
    );
    expect(await screen.findByText(/University Portal/i)).toBeInTheDocument();
    expect(await screen.findByText(/Group summaries only/i)).toBeInTheDocument();
    expect(screen.queryByText(/SIMULATED/i)).not.toBeInTheDocument();
  });
});
