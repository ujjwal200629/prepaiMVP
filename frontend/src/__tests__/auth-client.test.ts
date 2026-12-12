import { beforeEach, describe, expect, it, vi } from "vitest";
import {
  apiFetch,
  clearMemoryToken,
  getMemoryToken,
  loginWithCredentials,
  logoutSession,
  refreshAccessToken,
} from "../lib/auth-client";

describe("auth-client (memory-only JWT, CSRF double-submit, silent refresh)", () => {
  beforeEach(() => {
    clearMemoryToken();
    document.cookie = "prepai_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/";
    vi.restoreAllMocks();
  });

  it("keeps access token strictly in memory and never touches localStorage or sessionStorage", async () => {
    const lsSpy = vi.spyOn(Storage.prototype, "setItem");
    const fetchMock = vi.fn().mockImplementation(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith("/api/v1/auth/login")) {
        document.cookie = "prepai_csrf=signed.csrf123; path=/";
        return new Response(
          JSON.stringify({ access_token: "jwt-mem-token", token_type: "bearer", expires_in: 900 }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }
      if (url.endsWith("/api/v1/auth/me")) {
        return new Response(
          JSON.stringify({
            user_id: "u1",
            tenant_id: "t1",
            role: "student",
            email: "stu@alpha.edu.in",
            full_name: "Student",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }
      throw new Error(`Unexpected fetch: ${url}`);
    });
    vi.stubGlobal("fetch", fetchMock);

    const user = await loginWithCredentials({
      tenantSlug: "alpha-uni",
      email: "stu@alpha.edu.in",
      password: "StrongPassword123!",
    });

    expect(user.role).toBe("student");
    expect(getMemoryToken()).toBe("jwt-mem-token");
    expect(lsSpy).not.toHaveBeenCalled();
  });

  it("sends X-CSRF-Token + credentials on /refresh and /logout, fetching /csrf if cookie absent", async () => {
    const calls: Array<{ url: string; headers: Headers; credentials?: RequestCredentials }> = [];
    const fetchMock = vi.fn().mockImplementation(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      const headers = new Headers(init?.headers);
      calls.push({ url, headers, credentials: init?.credentials });

      if (url.endsWith("/api/v1/auth/csrf")) {
        document.cookie = "prepai_csrf=nonce1.sig1; path=/";
        return new Response(JSON.stringify({ csrf_token: "nonce1.sig1" }), { status: 200 });
      }
      if (url.endsWith("/api/v1/auth/refresh")) {
        return new Response(
          JSON.stringify({ access_token: "refreshed-jwt", token_type: "bearer", expires_in: 900 }),
          { status: 200 },
        );
      }
      if (url.endsWith("/api/v1/auth/logout")) {
        return new Response(JSON.stringify({ logged_out: true }), { status: 200 });
      }
      throw new Error(`Unexpected url ${url}`);
    });
    vi.stubGlobal("fetch", fetchMock);

    const tok = await refreshAccessToken();
    expect(tok).toBe("refreshed-jwt");
    expect(calls.find((c) => c.url.endsWith("/api/v1/auth/csrf"))?.credentials).toBe("include");
    const refreshCall = calls.find((c) => c.url.endsWith("/api/v1/auth/refresh"));
    expect(refreshCall?.headers.get("X-CSRF-Token")).toBe("nonce1.sig1");
    expect(refreshCall?.credentials).toBe("include");

    await logoutSession();
    const logoutCall = calls.find((c) => c.url.endsWith("/api/v1/auth/logout"));
    expect(logoutCall?.headers.get("X-CSRF-Token")).toBe("nonce1.sig1");
    expect(logoutCall?.credentials).toBe("include");
    expect(getMemoryToken()).toBeNull();
  });

  it("silently refreshes once on 401 and retries protected bearer endpoint without CSRF header", async () => {
    document.cookie = "prepai_csrf=nonce2.sig2; path=/";
    let protectedAttempts = 0;

    const fetchMock = vi.fn().mockImplementation(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      const headers = new Headers(init?.headers);
      if (url.endsWith("/api/v1/student/dashboard")) {
        protectedAttempts += 1;
        expect(headers.get("X-CSRF-Token")).toBeNull();
        if (protectedAttempts === 1) {
          return new Response(JSON.stringify({ error: { code: "UNAUTHORIZED", message: "Expired" } }), {
            status: 401,
          });
        }
        expect(headers.get("Authorization")).toBe("Bearer new-silent-jwt");
        return new Response(JSON.stringify({ simulated: true, dashboard: "SIMULATED_SHELL" }), { status: 200 });
      }
      if (url.endsWith("/api/v1/auth/refresh")) {
        return new Response(
          JSON.stringify({ access_token: "new-silent-jwt", token_type: "bearer", expires_in: 900 }),
          { status: 200 },
        );
      }
      throw new Error(`Unexpected url ${url}`);
    });
    vi.stubGlobal("fetch", fetchMock);

    const res = await apiFetch("/api/v1/student/dashboard");
    expect(res.status).toBe(200);
    expect(protectedAttempts).toBe(2);
    expect(getMemoryToken()).toBe("new-silent-jwt");
  });
});
