# PrepAI — API Specification

> **Covers (Section 8):** `API_SPECIFICATION.md`  
> **Conventions:** FastAPI REST JSON under `/api/v1`, Pydantic v2 strict validation, snake_case JSON fields, cursor/offset pagination, structured error envelopes, rate-limited endpoints.

---

## 1. Authentication, Headers & Error Format

- **Access Token:** Short-lived JWT (`15m` standard; `10m` for `super_admin`, `PyJWT` `HS256`-pinned) returned in JSON response body, kept **in memory only** (`never localStorage`), and sent via `Authorization: Bearer <token>`.
- **Refresh Token:** `HttpOnly`, `SameSite=Lax`, `Secure` (forced outside `development`) cookie scoped strictly to `Path="/api/v1/auth"` with DB token rotation, `10s` concurrent-tab grace window, and family reuse revocation. Production deployment places frontend and `/api/*` under the same parent domain or reverse proxy so `SameSite=Lax` works reliably.
- **CSRF Scope:** Applies strictly to cookie-authenticated endpoints (`/api/v1/auth/refresh`, `/api/v1/auth/logout`); `Authorization`-bearer JSON endpoints do not rely on cookies.
- **Tenant Context Middleware:** Every tenant-scoped request validates JWT `tenant_id` against active `users` + `memberships` rows and executes `set_config('app.current_tenant_id', ..., true)` inside the DB transaction so PostgreSQL RLS enforces isolation.

### Standard Error Envelope
```json
{
  "error": {
    "code": "TENANT_ACCESS_DENIED",
    "message": "Human-readable error description",
    "request_id": "req_01J..."
  }
}
```

---

## 2. Core Endpoints by Phase

### Phase 1: Auth, Tenants, Onboarding, Consent & Health
| Method & Path | Role | Purpose |
| :--- | :--- | :--- |
| `GET /api/v1/health` | Public | Minimal `{"status": "ok"}` outside `development`; diagnostics (`db_role`, deferred flags) in `development` only |
| `GET /api/v1/auth/csrf` | Public | Issues signed `prepai_csrf` double-submit token cookie & JSON value |
| `POST /api/v1/auth/register` | Public | Allowlist-gated signup + Argon2id hash + console OTP (rate-limited; ~20ms timing gap mitigated by rate limiter) |
| `POST /api/v1/auth/verify-otp` | Public | Verifies 6-digit DB-backed OTP (max attempts + expiry + rate-limited) |
| `POST /api/v1/auth/accept-invite` | Public | Redeems email-bound single-use invite token + dispatches email OTP |
| `POST /api/v1/auth/login` | Public | Rate-limited login; issues memory-only access JWT (`iss`/`aud`/`jti`) + `HttpOnly`, `SameSite=Lax` refresh + CSRF cookies |
| `POST /api/v1/auth/refresh` | Auth | Strict `Origin` + CSRF-checked refresh token rotation (10s single-use grace + reuse revocation) |
| `POST /api/v1/auth/logout` | Auth | Strict `Origin` + CSRF-checked refresh token revocation |
| `GET /api/v1/auth/me` | Auth | Returns active verified principal metadata (`user_id`, `tenant_id`, `role`, `email`, `full_name`, `is_synthetic_demo`) |
| `GET/POST /api/v1/student/consent` | `student` | View & record append-only DPDP consents (`core_analytics` required; `tenant_visibility` optional) |
| `GET /api/v1/student/dashboard` | `student` | Consent-gated (`403 CONSENT_REQUIRED`) Student Portal status entrypoint |
| `GET/POST /api/v1/admin/invites` & `POST .../invites/{id}/revoke` | `university_admin` | Send student/staff invites (`20/hr` rate-limited; Option A supports same-tenant active `department_id` & `batch_id`), view `{pending, accepted, revoked, expired}` status counts + pending-only revocable rows (never accepted user lists/search), and revoke pending invites (audit-logged) |
| `GET /api/v1/university/overview` | `university_*` | Minimal `SIMULATED`-labelled University Portal shell overview (expanded in Phase 6) |
| `GET /api/v1/admin/tenants` | `super_admin` | Audited `prepai_platform` tenant listing + `SIMULATED` ops shell summary |
| `GET /api/v1/ai/provider-status` | Auth | Reports active `LLMProvider` (`mock`, `simulated=true`) and tenant usage stub summary |

*(Note: `GET /api/v1/student/export` and `POST /api/v1/student/delete-request` are deferred to Phase 6; schema columns `deleted_at` and `retention_until` are created in Phase 1.)*

### Thin Phase 2 (Implemented Backend — Deterministic Core, No LLM)
| Method & Path | Role | Purpose |
| :--- | :--- | :--- |
| `GET/PUT /api/v1/student/profile` | `student` | Consent-gated track goal (`data_analyst`) & `daily_minutes_budget` (`15..60`, no free-text cohort) |
| `POST /api/v1/student/diagnostic/start` | `student` | Starts or resumes `in_progress` diagnostic (14-day retake limit returns HTTP `409 Conflict` with `code="RETAKE_COOLDOWN_ACTIVE"`, `next_allowed_at`, `next_allowed_date`, `retry_after_seconds`; omits `correct_option_key`/`explanation`; randomized options; sets `draft_content_banner`; includes `current_question_index` and `draft_answers`) |
| `GET /api/v1/student/diagnostic/history` | `student` | Returns full baseline diagnostic attempt history |
| `GET /api/v1/student/diagnostic/{attempt_id}` | `student` | Loads attempt questions + saved draft answers and `current_question_index` (post-submit returns `PROVISIONAL` pillar results and explanations only after submission) |
| `PATCH /api/v1/student/diagnostic/{attempt_id}/save` | `student` | Saves partial answers and active `current_question_index` in-progress without grading |
| `POST /api/v1/student/diagnostic/{attempt_id}/submit` | `student` | Idempotent deterministic grader -> stores provisional pillar bands & qualifying `>=3`-item skill signals (`already_submitted=true` on repeat submit without duplicate rows; `DRAFT` gated in prod) |
| `POST /api/v1/student/questions/{question_id}/report-problem` | `student` | Logs a structured question problem report (`reason_code`, `short_note` `<= 280` chars, idempotent per `(student_id, attempt_id, question_id)`; in-memory per-process rate limit `10 / 60s` -> `429 Retry-After`) |
| `GET /api/v1/student/roadmap` | `student` | Topological Data Analyst skill DAG (`48` skills in dev/demo; `APPROVED` only in prod) with Stage `0..4` (`not_tested` = Stage 0, `confidence=null`) and `stage2_method` |
| `GET/POST /api/v1/student/plan/today` & `/plan/recompute` | `student` | Deterministic `<= 4`-item daily plan fitting budget with human-readable `reason_text` (auto-recomputes on budget change & supersedes cached `DRAFT` plans in production) |
| `POST /api/v1/student/plan/items/{item_id}/complete` | `student` | Marks daily plan task `completed_at` without promoting skill evidence stage (Stage 2 requires check item pass) |
| `GET /api/v1/student/skills/{skill_id}/check-item` | `student` | Serves one rotated unpassed item from `skill_check_items` plus skill `resources` (never consumes attempts on GET; hides key & explanation; returns `items_passed_in_round`, `items_required`, `attempts_remaining`; returns HTTP `409 LEARNING_CHECK_COOLDOWN_ACTIVE` during 24h cooldown) |
| `POST /api/v1/student/skills/{skill_id}/complete-learning` | `student` | Grades one Stage 2 check submission; requires **2 of 2** distinct items passed in the active 3-fail round to set `learning_completed` (`confidence=0.35`, label `passed a short check`); rejects diagnostic questions (`400 INVALID_LEARNING_CHECK`); omits `explanation` on early fail and reveals it on pass or `3`-fail exhaustion (`24h` cooldown + `review_resources_first=true` resetting partial progress on expiry) |
| `POST /api/v1/student/check-items/{check_item_id}/report-problem` | `student` | Logs a bounded question problem report on a Stage 2 check item (`reason_code`, `short_note` `<= 280` chars, reuses `question_problem_reports`, rate limit `10 / 60s` -> `429 Retry-After`) |
| `POST/GET /api/v1/university/departments` | `university_admin` (write) / `university_*` (read) | Admin-controlled department list inside tenant |
| `POST/GET /api/v1/university/batches` | `university_admin` (write) / `university_*` (read) | Admin-controlled batch list inside tenant |
| `PATCH /api/v1/university/assignments` | `university_admin` | Assigns verified student to controlled `department_id` / `batch_id` (audit-logged; returns `{assigned, department_id, batch_id}` without echoing student IDs) |
| `POST /api/v1/university/assignments/by-email` | `university_admin` | Option B exact-email cohort assignment (max `200` emails/request; `20/hr` per-admin rate limit `429 Retry-After`; restricts to `tenants.allowed_domains`; equal lookup work; HTTP `200 {"assignments_applied": N}` with non-existing/other-tenant/disallowed indistinguishable as `0`; audit logs counts only without email strings) |
| `GET /api/v1/university/analytics` | `university_admin`, `university_staff` | Aggregate-only cohort analytics using server clock; denominator = all active email-verified registered students in tenant; unassigned students appear only in Overall Institution totals; Stage 2 checks excluded (`n < 5` + complementary differencing suppression; **all `/api/v1/university/*` schemas forbid per-student fields**) |

### Phase 2B (Deferred): Notes, Grounded Mentor, Outbox & Content Flags
| Method & Path | Role | Purpose |
| :--- | :--- | :--- |
| `GET /api/v1/student/skills/{skill_id}/note` | `student` | Fetches human-approved 1-page note + curated resources |
| `POST /api/v1/student/content-flags` | `student` | Flags note/question inaccuracies for Super Admin QA |
| `POST /api/v1/student/mentor/ask` | `student` | Grounded Q&A over student DB records + approved notes (returns citations) |
| `GET /api/v1/student/activity` | `student` | Readable feed from `agent_runs` + `audit_logs` |
| `POST /api/v1/admin/notes/generate` | `super_admin` | Queues offline note draft via active `LLMProvider` |
| `PATCH /api/v1/admin/notes/{id}/review` | `super_admin` | Approves or rejects note before student visibility |

### Phase 3: Assessments, SQL Sandbox, Projects, Career Passport
| Method & Path | Role | Purpose |
| :--- | :--- | :--- |
| `POST /api/v1/assessments/start` | `student` | Instantiates baseline or skill assessment with randomized variants |
| `POST /api/v1/assessments/{attempt_id}/sql-run` | `student` | Runs SQL in read-only sandboxed DuckDB/SQLite worker (rate-limited) |
| `POST /api/v1/assessments/{attempt_id}/submit` | `student` | Deterministic grading -> updates Stage 3 `student_skill_evidence` |
| `GET /api/v1/student/projects` | `student` | Lists available/assigned Data Analyst project templates |
| `POST /api/v1/student/projects/{id}/milestones/{m_id}/submit` | `student` | Submits milestone deliverable / read-only public GitHub URL |
| `POST /api/v1/student/projects/{id}/defence` | `student` | Generates/answers project defence questions (advisory feedback) |
| `POST /api/v1/student/passport/share` | `student` | Requests/approves public share token (`APPROVAL_REQUIRED`) |
| `GET /api/v1/public/passport/{share_token}` | Public | Read-only Career Passport limited to consented verified fields |

### Phase 4: Interviews (Text -> Turn-Based Voice)
| Method & Path | Role | Purpose |
| :--- | :--- | :--- |
| `POST /api/v1/interviews/sessions` | `student` | Starts text or voice (requires audio consent) interview session |
| `POST /api/v1/interviews/{id}/turns` | `student` | Submits text answer or audio upload -> STT -> editable transcript -> next turn |
| `POST /api/v1/interviews/{id}/complete` | `student` | Produces 6-dimension diagnostic report |

### Phase 5: Curated Opportunities & Application Tracker
| Method & Path | Role | Purpose |
| :--- | :--- | :--- |
| `GET /api/v1/student/opportunities` | `student` | Human-verified opportunities ranked with deterministic eligibility gap details |
| `POST/PATCH /api/v1/student/applications` | `student` | Updates manual application tracker state (`Saved -> Applied -> ...`) |
| `POST /api/v1/admin/opportunities` | `super_admin` | Creates/imports candidate opportunity (`pending` status) |
| `POST /api/v1/admin/opportunities/{id}/verify` | `super_admin` | Marks opportunity verified after human source & deadline check |

### Phase 6: University Analytics & Platform Ops
| Method & Path | Role | Purpose |
| :--- | :--- | :--- |
| `GET /api/v1/university/analytics/readiness` | `university_*` | Batch/department readiness bands & skill-stage distributions |
| `GET /api/v1/university/analytics/at-risk` | `university_*` | Paginated at-risk student list with deterministic reasons |
| `GET /api/v1/university/reports/export.csv` | `university_*` | Tenant-scoped CSV export (audit-logged) |
| `GET /api/v1/admin/ai-usage` | `super_admin` | Per-tenant token/call consumption vs. configured limits |
| `GET/PATCH /api/v1/admin/approvals` | `super_admin`/`student` | Inspect & resolve `APPROVAL_REQUIRED` workflow requests |
