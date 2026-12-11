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
| `POST /api/v1/auth/register` | Public | Invite/domain-gated registration + Argon2id hash + sends email OTP (rate-limited) |
| `POST /api/v1/auth/verify-otp` | Public | Verifies 6-digit DB-backed OTP (max attempts + expiry + rate-limited) |
| `POST /api/v1/auth/login` | Public | Rate-limited login; issues access JWT + sets `HttpOnly`, `SameSite=Lax` refresh cookie + CSRF cookie |
| `POST /api/v1/auth/refresh` | Auth | CSRF + Origin-checked refresh token rotation; rejects reused revoked tokens |
| `POST /api/v1/auth/logout` | Auth | CSRF-checked refresh token revocation |
| `GET/POST /api/v1/student/consent` | `student` | View & record DPDP purpose-specific consents |
| `GET/PUT /api/v1/student/profile` | `student` | Onboarding profile, Data Analyst goal, daily time budget |
| `GET /api/v1/university/overview` | `university_*` | Minimal `SIMULATED`-labelled University Portal shell overview (expanded in Phase 6) |
| `POST/GET /api/v1/admin/tenants` | `super_admin` | Create & inspect tenants + seat limits (with `SIMULATED` shell KPIs) |

*(Note: `GET /api/v1/student/export` and `POST /api/v1/student/delete-request` are deferred to Phase 6; schema columns `deleted_at` and `retention_until` are created in Phase 1.)*

### Phase 2: Skill Graph, Evidence, Roadmap, Notes, Grounded Mentor
| Method & Path | Role | Purpose |
| :--- | :--- | :--- |
| `GET /api/v1/student/roadmap` | `student` | Data Analyst skill DAG + student 4-stage evidence state per skill |
| `GET /api/v1/student/plan/today` | `student` | Deterministic daily plan (`plan_items`) + optional plain-language explanation |
| `POST /api/v1/student/plan/recompute` | `student` | Triggers orchestrator priority recalculation (`CONTROLLED`) |
| `GET /api/v1/student/skills/{skill_id}/note` | `student` | Fetches human-approved 1-page note + curated resources |
| `POST /api/v1/student/resources/{id}/complete` | `student` | Records learning completion (updates Stage 2 evidence) |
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
