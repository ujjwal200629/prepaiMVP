# PrepAI — Execution Roadmap & Phase 1 Backlog

> **Merged From (Section 8):** `DEVELOPMENT_ROADMAP.md`, `IMPLEMENTATION_BACKLOG.md`  
> **Founder Capacity Calibration:** **~6 hours/week** initially with AI coding assistance (~25 hours/month).  
> **Discipline Rule:** Do not start Phase $N+1$ until Phase $N$ runs locally, passes all automated tests, and passes manual/Playwright walkthroughs.

---

## 1. Realistic Timeline Calibration (6 Hours/Week)

Original baseline assumed general part-time (~15–20 hrs/wk = 30–45 weeks). At **6 hours/week**, realistic ranges are:

| Phase | Scope Summary | Est. Effort (hrs) | Calendar Duration (@ 6 hrs/wk) | Key Exit Deliverable |
| :---: | :--- | :---: | :---: | :--- |
| **1** | Foundation: Dual DB roles (`prepai_migrator` vs `prepai_app`), fail-closed RLS, Auth (Option A + CSRF/CORS/SameSite/rate-limit), RBAC, Consent, Audit, `LLMProvider` (`MockProvider`), minimal `SIMULATED` portal shells (no `pgvector`, outbox/worker & DPDP export/delete endpoints deferred) | 30–45 hrs | **5–8 weeks** | Working login for 3 roles, passing fail-closed RLS tests as `prepai_app`, synthetic seeded demo |
| **2** | Learning Intelligence: Data Analyst Skill Graph (40–60 skills), Initial Diagnostic, 4-Stage Evidence, Deterministic Daily Planner (25m), Notes & Grounded Mentor, Ollama | 48–72 hrs | **8–12 weeks** | Student takes baseline, gets roadmap + 25-min daily plan, reads approved notes, queries grounded mentor |
| **3** | Assessment & Projects: Variant Bank, Timed Tests, Sandboxed SQL Grader, Monthly Project Milestones, Read-Only GitHub Link, Career Passport v1 | 60–84 hrs | **10–14 weeks** | **PILOT-CREDIBLE MILESTONE:** Stage 3 & Stage 4 evidence live in Career Passport |
| **4** | Career Intelligence & Interviews: 4A Text Interview + 6-Dim Report, Curated Skill-Gap Table -> 4B Turn-Based Voice (`faster-whisper` + `Kokoro`) | 48–72 hrs | **8–12 weeks** | End-to-end interview anchored in student records with retention-safe audio controls |
| **5** | Opportunity Intelligence: Curated Verified DB (20–50 entries), Admin Verification Gate, Deterministic Eligibility Gaps, Application Tracker & Deadlines | 36–54 hrs | **6–9 weeks** | Verified opportunities with gap explanations and reminders |
| **6** | University Analytics & Pilot Hardening: Dept/Batch Heatmaps, At-Risk List, CSV Exports, AI Budgets, Backups, Monitoring, DPDP Legal Readiness | 48–72 hrs | **8–12 weeks** | Pilot-ready hosted deployment on 1,500–5,000 INR/mo infrastructure |

- **Time to Pilot-Credible Product (Phases 1–3):** **~24–35 weeks (~5.5–8 months)** at 6 hrs/week. *(Can be compressed to ~12–16 weeks if weekly commitment increases to 12–15 hrs/wk or Phase 3 launches with SQL + MCQ first before full GitHub/defence UI).*
- **Time to Full MVP (Phases 1–6):** **~46–68 weeks (~11–16 months)** at 6 hrs/week.

---

## 2. Phase-by-Phase Risks & Mitigations

| Phase | Primary Risk | Mitigation |
| :---: | :--- | :--- |
| **1** | Tenant leak or RLS bypass via ORM connection pooling | `FORCE ROW LEVEL SECURITY`, non-superuser DB role, automated cross-tenant tests in CI |
| **2** | Weak 3B–4B local model output in live mentor/notes | Offline batch note generation + human approval gate; short, cited retrieval prompts |
| **3** | Unsafe SQL execution or over-complex project grading | Separate read-only DuckDB/SQLite subprocess with 2s timeout; LLM feedback strictly advisory |
| **4** | High voice latency on 7.42 GB RAM / accent bias | Ship text interview first (4A); push-to-talk + transcript edit; never score accent/speed |
| **5** | Expired or unverified opportunity listings eroding trust | Human `super_admin` verification gate + auto-expiry cron |
| **6** | DPDP non-compliance / slow college sales | Secure pilot champion before Phase 3; incorporate OPC/Pvt Ltd + legal DPA review before real students |

---

## 3. Phase 1 Implementation Backlog (Approved Trim — Tests First Per Slice)

*Goal: Build and verify Phase 1 in small, independently testable slices (~5–8 weeks at 6 hrs/wk). Write tests before implementation for every slice, commit after each slice, and keep memory usage sequential on ~7.42 GB RAM. Note: With AI coding assistance, code-generation build speed is no longer the bottleneck; human-paced estimates reflect founder architecture review, security/legal verification, manual QA, and pilot coordination rather than raw AI typing time.*

1. **Slice 1.1 — Project Bootstrap, Dual DB Roles & Fail-Closed RLS Proof**
   - Reuse root Python 3.11.9 `.venv` (`d:\prepaiMVP\.venv`) + FastAPI skeleton + Next.js App Router + Tailwind minimal shell in `frontend/`.
   - Configure `.env.example`, structured JSON logging, Pydantic settings (strict CORS + SameSite/CSRF settings), Alembic setup on PostgreSQL 16 (port `5433`, **no `pgvector`**).
   - Provision two roles: `prepai_migrator` (schema owner, `NOSUPERUSER NOBYPASSRLS`) and `prepai_app` (low-privilege DML-only, **not** table owner, `NOSUPERUSER NOBYPASSRLS`).
   - First Alembic migration + `pytest` suite running as `prepai_app` proving non-ownership, cross-tenant RLS isolation, and **fail-closed RLS** when `app.current_tenant_id` is unset/empty; `Vitest` smoke test on frontend.
2. **Slice 1.2 — Core Auth Schema, 3-Role RLS & Append-Only Audit/Consent**
   - Add `prepai_platform` (`NOSUPERUSER NOBYPASSRLS`, read-only `SELECT` policies on tenant tables + `INSERT` on `audit_logs`) alongside `prepai_migrator` and `prepai_app`.
   - Alembic migration `0002_slice_1_2_core_auth_audit`: `users` (`$argon2id$` DB check + per-tenant `lower(email)` soft-delete unique index), `memberships` (single source of truth for roles; `prepai_app` blocked from `role='super_admin'`), append-only `consent_records` (`SELECT, INSERT`), append-only `audit_logs` (`SELECT, INSERT`; platform reads carry `target_tenant_id`).
   - Migrator-only `scripts/bootstrap_super_admin.py`, `pwdlib[argon2]` Argon2id-only helper, pooled context-isolation tests, and generic login error stubs.
3. **Slice 1.3a — Core HTTP Auth, Sessions, OTP, JWT & RBAC (*Completed*; est. ~10–14 hrs human-paced @ 6 hrs/wk)**
   - Migration `0004`: `tenants.allowed_domains`, `refresh_sessions`, `email_otps`, `SECURITY DEFINER` meta-test across all `public` functions.
   - `POST /api/v1/auth/register` (allowlisted-domain self-signup, best-effort equalized timing + non-durable `BackgroundTasks` `ConsoleEmailSender` flagged `SIMULATED`, moving to outbox/worker in Phase 2), `/verify-otp`, `/login` (with `iss`/`aud`/`jti` JWT claims, production `super_admin` MFA gate flag, stricter platform rate limit), `/refresh` (single-use 10s grace window + family reuse revocation), `/logout`, RBAC dependencies, HTTP log redaction, and rate-limited `audit_logs` + `prepai.security`.
4. **Slice 1.3b — CSRF, Rate Limiting, Invites & Consent API (*Completed*; est. ~8–12 hrs human-paced @ 6 hrs/wk)**
   - Cookie-endpoint CSRF protection (`/auth/refresh`, `/auth/logout` requiring strict `Origin` + signed double-submit `X-CSRF-Token`), `RateLimiter` interface (`InMemoryRateLimiter` w/ backoff, `TRUST_PROXY_HEADERS=false`), hashed `>=128-bit` email-bound `invites` (never `super_admin`), append-only `consent_records` API (storing `policy_version` + `policy_text_sha256`), and onboarding consent gate (`403 CONSENT_REQUIRED`). *(DPDP export/delete endpoints deferred to Phase 6; API bound to `127.0.0.1`.)*
5. **Slice 1.4 — `LLMProvider` (`MockProvider`) & Minimal `SIMULATED` Portal Shells (*Completed*; est. ~6–10 hrs human-paced @ 6 hrs/wk)**
   - Implement `LLMProvider` interface + `MockProvider` + disabled `HostedProvider` stub + bounded `InMemoryUsageRecorder` (no Ollama, background worker/outbox, pgvector, or mentor yet).
   - Seed script for 2 synthetic universities (`alpha-uni`, `beta-uni`) and wired UI screens for `/login`, `/register`, `/verify-otp`, `/student/consent` (memory-only JWT, CSRF token flow, silent refresh) plus minimal `SIMULATED` shells for `/student/dashboard`, `/university/dashboard`, and `/admin/tenants`.
6. **Slice 1.5 — Phase 1 Verification Gate**
   - Run full `pytest` (auth rotation, grace window, CSRF, rate-limit, OTP lockout, RBAC matrix, **cross-tenant & fail-closed RLS as `prepai_app`**, migration up/down), `Vitest`, and sequential `Playwright` walkthrough across all 3 portals (run alone when RAM allows after founder confirmation).
7. **Pre-Pilot Mandatory Backlog (Before Real Student / University Pilot):**
   - **TOTP MFA** mandatory for `super_admin` and `university_admin`.
   - **Self-service password reset** flow (hashed single-use token + OTP + session family revocation).
   - **Shared distributed rate limiter** (replacing the in-memory per-process `InMemoryRateLimiter` for both auth endpoints and Step A/B `POST /api/v1/student/plan/recompute` + `POST /api/v1/student/questions/{id}/report-problem` before running multiple API workers).
   - **Legal review (HIGH PRIORITY)** of `tenant_visibility` consent wording and DPDP legal basis.

---

## 4. Phase 2 Backlog (Split Into Thin Phase 2 Core + Phase 2B AI/Notes)

1. **Thin Phase 2A Backend — Deterministic Learning Core (*Completed*; no LLM, no `pgvector`, no outbox/worker):**
   - Migrations `0006_phase2_learning_core` & `0007_phase2_checks_approvals` (`skills`, `skill_prerequisites` w/ DB DAG trigger, `questions`, `question_skills`, separate Stage 2 `skill_check_items`, `curated_resources`, `content_approval_events` read-only for `prepai_app`/`prepai_platform`; hash-locked reviewer+date approval via migrator-only `scripts/approve_content.py` + automatic revert triggers on content changes; tenant-scoped `tenant_departments`, `tenant_batches`, `student_profiles` w/ composite tenant FKs, `diagnostic_attempts`, `attempt_answers`, `skill_check_attempts`, `student_pillar_diagnostics`, `student_skill_evidence`, `evidence_records`, `daily_plans`, `daily_plan_items`).
   - PR-reviewable `DRAFT` seeds (`48` Data Analyst skills across 4 pillars, `24` diagnostic MCQs w/ `8` SQLite+PG verified queries, `96` Stage 2 comprehension checks, `28` verified-reachable official links) + exportable review pack (`review/DATA_ANALYST_CONTENT_REVIEW_PACK.md`), gated strictly to `app_env=development` or `demo_mode=True` (never production).
   - Pillar-level / `>= 3`-item diagnostic scoring (`in_progress` save/resume, `409 Conflict` 14-day retake limit with `next_allowed_date`), Stage `0` (`not_tested`), separate check-bank Stage `2` (`2-of-2` distinct items required within a `3`-fail round, `24h` configurable `409` cooldown resetting partial round & directing student to curated resources, low confidence `0.35`, labelled `passed a short check`, `stage2_method` recorded), and topological `<= 4`-item daily plan (`reason_text` per step).
   - Controlled admin-managed department/batch assignment + aggregate-only university analytics enforcing `n < 5` suppression and complementary/differencing suppression across counts and completions (zero per-student endpoints).
2. **Thin Phase 2A Frontend (*Steps A–D Complete*):**
   - Step A: Student Goal Selection & Daily Budget + `<= 4`-item Daily Plan UI.
   - Step B: Diagnostic Runner (server autosave/resume cursor, idempotent submit, `409` cooldown) + `PROVISIONAL` results + anonymized problem reporting.
   - Step C: Pillar-Grouped Roadmap, plain-language Evidence Legend (`"passed a short check"` with low confidence `0.35`, Stages 3–4 labelled `Available in a later phase`), rotating `2-of-2` Stage 2 short check flow & `24h` resource-guided cooldown + check-item problem reporting.
   - Step D: Aggregate-only University Dashboard (`"hidden to protect privacy"`, `university_staff` read-only vs `university_admin` department/batch management; zero student search, zero readiness scores/CSV).
3. **Content & Cohort Assignment Backlog (Pre-Pilot & Post-Pilot):**
   - **Expand Stage 2 Check Bank (Pre-Pilot):** Grow `skill_check_items` from 2 items/skill to **6–8 reviewed check items per skill** (reducing guessing and memorisation across rounds) before real student use.
   - **Student Assignment Implemented (Option A & Narrow Option B):** Invites carry optional same-tenant `department_id`/`batch_id`, and `POST /api/v1/university/assignments/by-email` enables exact-email admin assignment (`<= 200` emails/req, `20/hr` rate limit, `allowed_domains` filter, uniform `{"assignments_applied": N}` response, count-only audit log).
   - **Pending-Roster Auto-Assignment & DPDP Retention Policy (Post-Pilot):** Design a pre-registration `pending_cohort_rosters` flow that binds `department_id`/`batch_id` automatically when listed institutional emails later register and verify OTP, paired with an explicit short retention TTL (e.g. `30–90 days` expiry) and hard-deletion purge job for emails of individuals who never register.
4. **Phase 2B (Post-Review): Notes, Grounded Mentor, Outbox Worker & `pgvector`:**
   - Official `pgvector` upstream build, pre-generated human-approved skill notes, `OllamaProvider` integration (`llama3.2:3b` / `qwen2.5:3b` one at a time on 7.42 GB RAM), cited student mentor, content flags, and durable Postgres outbox worker.
