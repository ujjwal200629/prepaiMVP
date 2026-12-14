/**
 * PrepAI browser auth client:
 * - Access JWT held strictly in JS module memory (NEVER localStorage or sessionStorage).
 * - Double-submit CSRF cookie (prepai_csrf -> X-CSRF-Token) for cookie endpoints (/refresh, /logout).
 * - Single-flight silent refresh on reload or 401 expiry.
 */

export interface AuthUser {
  user_id: string;
  tenant_id: string;
  role: "student" | "university_staff" | "university_admin" | "super_admin";
  email: string;
  full_name: string;
  is_synthetic_demo?: boolean;
}

export interface ApiErrorDetails {
  next_allowed_at?: string;
  next_allowed_date?: string;
  retry_after_seconds?: number;
  [key: string]: unknown;
}

export class ApiError extends Error {
  status: number;
  code: string;
  details?: ApiErrorDetails;

  constructor(status: number, code: string, message: string, details?: ApiErrorDetails) {
    super(message);
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

let memoryAccessToken: string | null = null;
let refreshInFlight: Promise<string | null> | null = null;

export function getApiBaseUrl(): string {
  const configured = process.env.NEXT_PUBLIC_API_BASE_URL ?? "";
  return configured.replace(/\/+$/, "");
}

export function getMemoryToken(): string | null {
  return memoryAccessToken;
}

export function setMemoryToken(token: string | null): void {
  memoryAccessToken = token;
}

export function clearMemoryToken(): void {
  memoryAccessToken = null;
}

export function readCsrfCookie(cookieName = "prepai_csrf"): string {
  if (typeof document === "undefined" || !document.cookie) return "";
  const prefix = `${encodeURIComponent(cookieName)}=`;
  for (const part of document.cookie.split(";")) {
    const trimmed = part.trim();
    if (trimmed.startsWith(prefix)) {
      return decodeURIComponent(trimmed.slice(prefix.length));
    }
  }
  return "";
}

async function ensureCsrfToken(): Promise<string> {
  const existing = readCsrfCookie();
  if (existing) return existing;

  const res = await fetch(`${getApiBaseUrl()}/api/v1/auth/csrf`, {
    method: "GET",
    credentials: "include",
  });
  if (!res.ok) return "";
  const data = (await res.json()) as { csrf_token?: string };
  return data.csrf_token ?? readCsrfCookie();
}

export async function parseApiError(res: Response): Promise<ApiError> {
  try {
    const data = (await res.json()) as {
      error?: ({ code?: string; message?: string } & ApiErrorDetails);
      detail?: string | { error?: ({ code?: string; message?: string } & ApiErrorDetails) };
    };
    const err = data.error ?? (typeof data.detail === "object" ? data.detail?.error : undefined);
    if (err?.message) {
      return new ApiError(res.status, err.code ?? `HTTP_${res.status}`, err.message, err);
    }
  } catch {
    // Fallback below on non-JSON response
  }
  return new ApiError(res.status, `HTTP_${res.status}`, `Request failed (${res.status}).`);
}

export async function refreshAccessToken(): Promise<string | null> {
  if (refreshInFlight) return refreshInFlight;

  refreshInFlight = (async () => {
    try {
      const csrfToken = await ensureCsrfToken();
      const headers = new Headers();
      if (csrfToken) headers.set("X-CSRF-Token", csrfToken);

      const res = await fetch(`${getApiBaseUrl()}/api/v1/auth/refresh`, {
        method: "POST",
        credentials: "include",
        headers,
      });
      if (!res.ok) {
        clearMemoryToken();
        return null;
      }
      const data = (await res.json()) as { access_token?: string };
      if (!data.access_token) {
        clearMemoryToken();
        return null;
      }
      setMemoryToken(data.access_token);
      return data.access_token;
    } catch {
      clearMemoryToken();
      return null;
    } finally {
      refreshInFlight = null;
    }
  })();

  return refreshInFlight;
}

export async function apiFetch(
  path: string,
  init: RequestInit & { skipAuthRefresh?: boolean } = {},
): Promise<Response> {
  const { skipAuthRefresh = false, ...fetchInit } = init;
  const buildHeaders = (token: string | null) => {
    const h = new Headers(fetchInit.headers);
    if (token) h.set("Authorization", `Bearer ${token}`);
    if (fetchInit.body && !h.has("Content-Type")) {
      h.set("Content-Type", "application/json");
    }
    return h;
  };

  let res = await fetch(`${getApiBaseUrl()}${path}`, {
    ...fetchInit,
    credentials: "include",
    headers: buildHeaders(memoryAccessToken),
  });

  if (res.status === 401 && !skipAuthRefresh) {
    const renewed = await refreshAccessToken();
    if (renewed) {
      res = await fetch(`${getApiBaseUrl()}${path}`, {
        ...fetchInit,
        credentials: "include",
        headers: buildHeaders(renewed),
      });
    }
  }
  return res;
}

export async function fetchCurrentUser(): Promise<AuthUser> {
  const res = await apiFetch("/api/v1/auth/me", { method: "GET" });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as AuthUser;
}

export async function loginWithCredentials(input: {
  tenantSlug: string;
  email: string;
  password: string;
}): Promise<AuthUser> {
  const res = await fetch(`${getApiBaseUrl()}/api/v1/auth/login`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      tenant_slug: input.tenantSlug,
      email: input.email,
      password: input.password,
    }),
  });
  if (!res.ok) throw await parseApiError(res);

  const data = (await res.json()) as { access_token: string };
  setMemoryToken(data.access_token);
  return fetchCurrentUser();
}

export async function registerStudent(input: {
  tenantSlug: string;
  email: string;
  fullName: string;
  password: string;
}): Promise<{ message: string }> {
  const res = await fetch(`${getApiBaseUrl()}/api/v1/auth/register`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      tenant_slug: input.tenantSlug,
      email: input.email,
      full_name: input.fullName,
      password: input.password,
    }),
  });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as { message: string };
}

export async function verifyOtpCode(input: {
  tenantSlug: string;
  email: string;
  otpCode: string;
}): Promise<{ verified: boolean }> {
  const res = await fetch(`${getApiBaseUrl()}/api/v1/auth/verify-otp`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      tenant_slug: input.tenantSlug,
      email: input.email,
      otp_code: input.otpCode,
    }),
  });
  if (!res.ok) throw await parseApiError(res);
  return (await res.json()) as { verified: boolean };
}

export async function logoutSession(): Promise<void> {
  try {
    const csrfToken = await ensureCsrfToken();
    const headers = new Headers();
    if (csrfToken) headers.set("X-CSRF-Token", csrfToken);
    await fetch(`${getApiBaseUrl()}/api/v1/auth/logout`, {
      method: "POST",
      credentials: "include",
      headers,
    });
  } finally {
    clearMemoryToken();
  }
}

export function defaultRouteForRole(role: AuthUser["role"]): string {
  if (role === "student") return "/student/dashboard";
  if (role === "university_staff" || role === "university_admin") {
    return "/university/dashboard";
  }
  return "/admin/tenants";
}
