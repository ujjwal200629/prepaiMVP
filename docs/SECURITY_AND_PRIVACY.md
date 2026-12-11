# PrepAI — Security, Privacy & Authentication Architecture

> **Merged From (Section 8):** `SECURITY_AND_PRIVACY.md`, `AUTHENTICATION_AND_AUTHORIZATION.md`  
> **Confirmed Auth Choice:** Option A — FastAPI JWT + HTTP-only refresh cookies + Argon2id + DB-backed Email OTP

---

## 1. Authentication Architecture (Option A)

### Password & Token Lifecycle
1. **Password Hashing:** **Argon2id** via `pwdlib[argon2]` (`argon2-cffi`, MIT). Minimum password policy (`>= 10` chars, breached-password/basic entropy checks). Never use unmaintained `passlib`.
2. **Access Token (JWT):** Short-lived (`15 minutes`) signed JWT (`PyJWT` / HS256 dev or RS256/EdDSA prod, secret from `.env`) containing `sub`, `tenant_id`, `role`, `jti`, `iat`, `exp`.
3. **Refresh Token:** Cryptographically random opaque token stored hashed (`SHA-256`) in `refresh_sessions`, delivered in an `HttpOnly`, `SameSite=Lax`, `Secure` (prod) cookie scoped to `/api/v1/auth`.
   - **Rotation & Reuse Detection:** Every refresh rotates the token and revokes the old record; reusing a revoked refresh token invalidates the entire session family.
4. **DB-Backed Email OTP:**
   - 6-digit OTP stored hashed (`SHA-256` with server secret/salt) in `email_otps`, `10-minute` TTL, max `5` verification attempts, per-email & per-IP rate limiting.

### RBAC Roles
| Role | Scope | Allowed Actions |
| :--- | :--- | :--- |
| `student` | Own records inside own `tenant_id` | Roadmap, daily plan, assessments, projects, mentor, passport sharing, own privacy export/delete |
| `university_staff` | Read-only within own `tenant_id` | View cohort dashboards, batch skill gaps, student readiness (no tenant billing/admin edits) |
| `university_admin` | Tenant management within own `tenant_id` | Cohort views, CSV exports, batch/invite management (cannot author PrepAI curriculum/assessments) |
| `super_admin` | Cross-tenant platform operations | Tenant onboarding, note/question/opportunity QA verification, AI budgets, audit logs (all writes logged) |

---

## 2. Multi-Tenant Data Isolation (Defense in Depth)

1. **Application Layer:** FastAPI dependency derives `tenant_id` strictly from the verified JWT/session (`membership` check), **never** from client request body/query params (except `super_admin` explicitly scoped endpoints).
2. **Dual Database Roles & Fail-Closed RLS:**
   - Migrations run under **`prepai_migrator`** (schema owner, `NOSUPERUSER NOBYPASSRLS`).
   - FastAPI runtime runs under **`prepai_app`** (low-privilege DML-only role, **not** table owner, `NOSUPERUSER NOBYPASSRLS`).
   - Every tenant-owned table enforces `ENABLE ROW LEVEL SECURITY` + `FORCE ROW LEVEL SECURITY` matching `NULLIF(current_setting('app.current_tenant_id', true), '')::uuid`. If `app.current_tenant_id` is unset or empty, RLS **fails closed** (returns 0 rows / rejects writes).
3. **Cache Keys:** Any in-process or future cache keys must include `tenant_id` prefix; never share cross-tenant prompt caches containing student PII.
4. **Automated Gate:** Starting in Slice 1.1, tests execute directly as `prepai_app` proving non-ownership, fail-closed RLS when `app.current_tenant_id` is absent, and zero cross-tenant read/write leakage.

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
  - **Login & Auth Rate Limiting:** Per-IP and per-account sliding-window rate limits on `/auth/login`, `/auth/register`, and `/auth/verify-otp` (and `/sql-run`, `/mentor` in Phases 2–3).
  - **Security Headers:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and CSP in Next.js.
- **Secrets & Uploads:** Zero secrets in git (`.env` ignored, `.env.example` committed). File uploads validate MIME/extension + strict size caps (`<= 5 MB` documents, `<= 10 MB` short voice turns in Phase 4) with randomized storage filenames outside web root.

---

## 4. Privacy & DPDP Act Alignment (India)

> **Legal Note (`[VERIFY]`):** India's Digital Personal Data Protection (DPDP) Act and rules require formal legal review before a real student pilot. Founder plans to incorporate an **OPC / Pvt Ltd** (UA-05) prior to executing any university Data Processing Agreement (DPA).

### Built-In Technical Controls
1. **Explicit Granular Consent (`consent_records` — Phase 1):** Separate consent records for (a) core learning & analytics processing, (b) university placement-cell visibility within tenant, (c) optional voice recording in Phase 4, and (d) Career Passport public sharing.
2. **Purpose Limitation & Data Minimization:** Collect only cohort/academic fields required for employability coaching; never send real student PII to free third-party hosted LLMs or public models that retain/train on prompts.
3. **Student Data Export & Erasure (`deleted_at`, `retention_until` columns in Phase 1; API endpoints deferred to Phase 6):**
   - Schema fields (`deleted_at`, `retention_until`) are provisioned from Phase 1.
   - `GET /api/v1/student/export` and `POST /api/v1/student/delete-request` endpoints and scheduled PII purge jobs ship in **Phase 6** before onboarding real students.
   - **Voice Recording Retention (Phase 4):** Raw push-to-talk audio auto-deletes immediately after transcript confirmation or within `<= 7 days` max.
4. **Audit Trail (`audit_logs` — Phase 1):** Immutable logging of auth/admin actions, consent updates, approval resolutions, and evidence overrides.
