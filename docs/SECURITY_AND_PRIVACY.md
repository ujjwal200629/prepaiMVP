# PrepAI — Security, Privacy & Authentication Architecture

> **Merged From (Section 8):** `SECURITY_AND_PRIVACY.md`, `AUTHENTICATION_AND_AUTHORIZATION.md`  
> **Confirmed Auth Choice:** Option A — FastAPI JWT + HTTP-only refresh cookies + Argon2id + DB-backed Email OTP

---

## 1. Authentication Architecture (Option A)

### Password & Token Lifecycle
1. **Password Hashing:** **Argon2id ONLY** via `pwdlib[argon2]` (`PasswordHash((Argon2Hasher(),))`, MIT) plus DB `CHECK (password_hash LIKE '$argon2id$%')`. Rejects legacy hashers; minimum password policy (`>= 12` chars) enforced at registration. Never use unmaintained `passlib`.
2. **Email Uniqueness & Generic Auth Errors:** `users` enforces per-tenant, case-insensitive, soft-delete-aware uniqueness `(tenant_id, lower(email)) WHERE deleted_at IS NULL`. Login and OTP verification return generic error payloads; `/register` returns a generic `202` response with upfront Argon2id + HMAC work and background email dispatch, **not** guaranteed constant-time execution — local 50-run/path benchmarking measured a **~20 ms median gap** (`119.04 ms–126.80 ms` on non-creating paths vs `138.52 ms` on `new_user` due to extra DB writes), so `/register` is not claimed to be enumeration-free and **relies on per-IP + per-account rate limiting to mitigate timing-based enumeration**.
3. **Access Token (JWT) — Memory Only:** Short-lived signed JWT (`PyJWT`, **algorithm pinned** to `HS256` in dev/MVP, never `alg=none`, requiring `iss`, `aud`, `sub`, `tenant_id`, `role`, `jti`, `iat`, `exp`) returned in JSON response body, kept **in JavaScript memory only** (`never localStorage`), and sent via `Authorization: Bearer <token>`.
   - Standard roles: **`15 minutes`** TTL.
   - `super_admin` (authenticating via `prepai-platform` tenant): shorter **`10 minutes`** access TTL and **`8 hours`** max refresh TTL. Blocked in `production` by default (`ALLOW_SUPER_ADMIN_LOGIN_WITHOUT_MFA_IN_PROD=false`) until pre-pilot TOTP MFA ships; platform tenant uses stricter rate limiting (`3` attempts / `15 min`) and returns the exact same generic error as unknown tenants.
4. **Refresh Token (`HttpOnly` Cookie) & Grace Window:** Cryptographically random opaque token stored HMAC/SHA-256 hashed in `refresh_sessions`, delivered in an `HttpOnly`, `SameSite=Lax`, `Secure` (forced `True` outside `development`) cookie with narrow `Path="/api/v1/auth"`.
   - **Rotation, 10s Grace Window & Reuse Detection:** Normal refresh rotates `S1 -> S2`. Concurrent-tab reuse of `S1` within a `~10s` grace window is permitted **once** (`rotated -> rotated_grace_used`) without revoking the family; any second replay inside or replay after the grace window (or on a logged-out token) immediately revokes the entire `family_id`, issues no child tokens, and records `refresh_token_reuse_detected` in `audit_logs`.
   - **Active Membership Recheck:** `/refresh` and every sensitive authenticated RBAC dependency re-verify active `users` (`deleted_at IS NULL`) and `memberships` (`is_active IS TRUE`, `deleted_at IS NULL`) rows in PostgreSQL.
5. **Production Cookie Plan:** Frontend and `/api/*` backend MUST share the **same parent site/domain** (e.g., `app.prepai.in` + `api.prepai.in` with matching domain or single-origin reverse proxy `app.prepai.in/api/*`) so `SameSite=Lax` refresh cookies never suffer cross-site/third-party cookie blocking.
6. **CSRF Scope:** Access tokens use `Authorization` headers (not auto-submitted cookies), so CSRF protection (signed double-submit `X-CSRF-Token` + strict `Origin` header check rejecting missing or unlisted `Origin`) applies strictly to **cookie-authenticated endpoints** (`/api/v1/auth/refresh`, `/api/v1/auth/logout`). Header-authenticated routes require no CSRF token.
7. **DB-Backed Email OTP & Non-Durable Delivery Caveat:**
   - 6-digit OTP (`secrets.randbelow`) stored HMAC-SHA256 hashed in `email_otps` using a **separate `OTP_HMAC_KEYS` secret** (never the JWT secret) plus key ID **`kid`** (`key_id`) for rotation, `10-minute` TTL, max `5` verification attempts, single-use.
   - `ConsoleEmailSender` (`SIMULATED`) never logs OTP values outside `app_env == "development"`.
   - **Delivery Caveat:** FastAPI `BackgroundTasks` email dispatch in Phase 1 is **not durable** (tasks are lost on process crash/restart) and will move to the transactional PostgreSQL outbox/worker in Phase 2.
8. **Rate Limiting Interface & Proxy Trust:** Rate limiting sits behind a `RateLimiter` interface (in-memory per-process sliding-window + exponential backoff + bounded `max_keys` LRU eviction now; per-IP and per-account without permanent victim account lockout), covering auth routes, `POST /api/v1/student/plan/recompute`, and `POST /api/v1/student/questions/{id}/report-problem` (`TRUST_PROXY_HEADERS=false` by default so `X-Forwarded-For` cannot be spoofed; shared DB/Redis store required before multi-worker pilot).
9. **Log Redaction & Audit Throttling:** Request logs (`prepai.http`) never record `Cookie` headers, `Authorization` headers, or auth request bodies. Unknown-tenant login failures log to `prepai.security` (never writing tenant `audit_logs` rows); known-tenant failed-login `audit_logs` writes are rate-limited.
10. **Pre-Pilot Mandatory Backlog Items:** **TOTP MFA** for `super_admin` and `university_admin`, **self-service password reset**, and upgrading the in-memory per-process `RateLimiter` (shared across auth routes, `/plan/recompute`, and `/report-problem`) to a shared multi-worker store must ship before any real-student pilot.

### RBAC Roles (Single Source of Truth: `memberships`)
| Role | Scope | Allowed Actions |
| :--- | :--- | :--- |
| `student` | Own records inside own `tenant_id` | Roadmap, daily plan, assessments, projects, mentor, passport sharing, own privacy consent |
| `university_staff` | Read-only within own `tenant_id` | View cohort dashboards, batch skill gaps, student readiness (no tenant billing/admin edits) |
| `university_admin` | Tenant management within own `tenant_id` | Cohort views, CSV exports, batch/invite management (cannot author PrepAI curriculum/assessments; pre-pilot TOTP MFA required) |
| `super_admin` | Platform operations via `prepai-platform` + read-only `prepai_platform` role | Created **only** via `prepai_migrator` bootstrap script; shorter session lifetimes (`10m` access / `8h` refresh); pre-pilot TOTP MFA required |

---

## 2. Multi-Tenant Data Isolation (Defense in Depth)

1. **Application Layer:** FastAPI dependency derives `tenant_id` strictly from the verified JWT/session (`memberships` check), **never** from client request body/query params.
2. **Three-Role Database Separation & Fail-Closed RLS (No `BYPASSRLS`):**
   - **`prepai_migrator`:** Schema owner (`NOSUPERUSER NOBYPASSRLS`) for Alembic migrations and first `super_admin` bootstrap.
   - **`prepai_app`:** Low-privilege tenant runtime role (`NOSUPERUSER NOBYPASSRLS`, not owner). Has zero direct `SELECT` on `tenants` (exact-slug lookup uses `public.lookup_active_tenant_by_slug` only); `users` & `memberships` `WITH CHECK` enforce non-platform tenant + `role <> 'super_admin'`; `consent_records` and `audit_logs` are append-only (`SELECT, INSERT` only).
   - **`prepai_platform`:** Separate read-only connection pool (`NOSUPERUSER NOBYPASSRLS`) with `SELECT`-only policies on domain tables (column-restricted on `users` excluding `password_hash`) and `SELECT, INSERT` on `audit_logs`. Used exclusively by `enter_platform_admin_context`, which enforces `memberships.role == 'super_admin'` in Python before opening the platform pool, scopes the transaction to `target_tenant_id`, and writes an `audit_logs` entry carrying `target_tenant_id`. Future platform writes require separate audited actions.
   - **Reserved Platform Tenant:** `super_admin` principals reside exclusively in the reserved platform tenant (`slug = 'prepai-platform'`, `is_platform = true`), enforced by RLS + DB trigger (`enforce_platform_tenant_membership_rules`) and seeded interactively via `scripts/bootstrap_super_admin.py` (`getpass`, `prepai_migrator` only).
   - All `tenant_id` tables enforce `ENABLE ROW LEVEL SECURITY` + `FORCE ROW LEVEL SECURITY` via shared helper [`backend/app/db/rls.py`](file:///d:/prepaiMVP/backend/app/db/rls.py). When `app.current_tenant_id` is unset or empty, RLS **fails closed**; `prepai_app` ignores any spoofed platform GUCs.
3. **Cache & Pool Hygiene:** Transaction-local `set_config(..., true)` ensures zero tenant or platform context leakage across pooled connections after commit or rollback. Never share cross-tenant prompt caches containing student PII.
4. **Automated Gate:** Tests run directly as `prepai_app` and `prepai_platform` proving non-ownership, fail-closed RLS, GUC spoof resistance, append-only `audit_logs`/`consent_records`, pooled connection isolation, and zero cross-tenant read/write leakage.

---

## 3. Application & Execution Security

- **SQL Sandbox Isolation (Phase 3):** Student SQL runs in a separate OS subprocess (`DuckDB` or `SQLite` ephemeral read-only DB file), never in the FastAPI process and never against PrepAI PostgreSQL. Enforces query timeout (`<= 2s`), memory cap, disabled external file/network extensions, and stripped multi-statement DDL/DCL commands.
- **Python Execution:** Server-side Python grading is **deferred**. Optional Phase 3 Python practice runs in the browser via **Pyodide** (WebAssembly) and never feeds verified Stage 3 evidence.
- **Prompt Injection Defenses:**
  - All external/student content (GitHub READMEs, uploaded files, scraped/imported opportunity text, resume fields) is treated strictly as **UNTRUSTED DATA**.
  - Strip or neutralize system/instruction markers; enforce structured JSON schemas; grant **zero tool-calling capability** to LLM contexts reading untrusted text; require `APPROVAL_REQUIRED` for any external side effect.
- **HTTP Hardening (Phase 1 Mandatory):**
  - **Strict CORS:** Explicit origin allowlist from `.env` (`CORS_ALLOWED_ORIGINS`), never `*` with credentials.
  - **CSRF Protection & SameSite Cookies:** Refresh cookie uses `HttpOnly`, `SameSite=Lax` (configurable `Secure`), plus CSRF token validation (`X-CSRF-Token` double-submit cookie) + `Origin`/`Referer` check on state-changing cookie endpoints (`/auth/refresh`, `/auth/logout`).
  - **Login & Auth Rate Limiting:** Per-IP and per-account sliding-window rate limits on `/auth/login`, `/auth/register`, `/auth/verify-otp`, `/auth/accept-invite`, and `/auth/refresh` (and `/sql-run`, `/mentor` in Phases 2–3).
  - **Security Headers:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and CSP in Next.js.
- **Secrets & Uploads:** Zero secrets in git (`.env` ignored, `.env.example` committed). File uploads validate MIME/extension + strict size caps (`<= 5 MB` documents, `<= 10 MB` short voice turns in Phase 4) with randomized storage filenames outside web root.

---

## 4. Privacy & DPDP Act Alignment (India)

> **Legal Note (`[VERIFY]`):** India's Digital Personal Data Protection (DPDP) Act and rules require formal legal review before a real student pilot. Founder plans to incorporate an **OPC / Pvt Ltd** (UA-05) prior to executing any university Data Processing Agreement (DPA).

### Built-In Technical Controls
1. **Explicit Granular Consent (`consent_records` — Phase 1):** Append-only records storing `purpose`, `granted`, **`policy_version`**, and **`policy_text_sha256`** for (a) `core_analytics` (**required** for student onboarding/dashboard), (b) `tenant_visibility` (**optional** until legal review resolves DPDP institutional-visibility basis), (c) optional voice recording in Phase 4, and (d) Career Passport public sharing.
   > **HIGH-PRIORITY Legal Review (`[VERIFY]`):** Determining the exact **`tenant_visibility`** consent wording and DPDP legal basis (explicit consent vs institutional Data Fiduciary / legitimate-use basis for placement-cell visibility) is **high priority and required before any real student pilot**.
2. **Purpose Limitation & Data Minimization:** Collect only cohort/academic fields required for employability coaching; never send real student PII to free third-party hosted LLMs or public models that retain/train on prompts.
3. **Student Data Export & Erasure (`deleted_at`, `retention_until` columns in Phase 1; API endpoints deferred to Phase 6):**
   - Schema fields (`deleted_at`, `retention_until`) are provisioned from Phase 1.
   - `GET /api/v1/student/export` and `POST /api/v1/student/delete-request` endpoints and scheduled PII purge jobs ship in **Phase 6** before onboarding real students.
   - **Voice Recording Retention (Phase 4):** Raw push-to-talk audio auto-deletes immediately after transcript confirmation or within `<= 7 days` max.
4. **Audit Trail (`audit_logs` — Phase 1):** Immutable logging of auth/admin actions, consent updates, approval resolutions, and evidence overrides.
