# PrepAI — Testing, Deployment & Monitoring Operations

> **Merged From (Section 8):** `TESTING_STRATEGY.md`, `DEPLOYMENT_ARCHITECTURE.md`, `MONITORING_AND_MAINTENANCE.md`  
> **Rule:** Keep a runnable, test-verified application after every single phase.

---

## 1. Testing Strategy (Mandatory Phase Gates)

### Tooling (All Zero-Cost OSS — `[VERIFY]` versions at install)
- **Backend Unit & Integration:** `pytest`, `pytest-asyncio`, `httpx` (`TestClient` / `AsyncClient`).
- **Frontend Unit & Component:** `Vitest` + React Testing Library.
- **End-to-End Browser:** `Playwright` (headless Chromium stored on `D:\caches\ms-playwright` via `PLAYWRIGHT_BROWSERS_PATH` running against local FastAPI + Next.js + PostgreSQL 16).
- **CI:** GitHub Actions (free tier for public repos / limited free minutes on private repos `[VERIFY]`).

### Mandatory Test Categories by Phase
| Test Category | What It Proves | Required From |
| :--- | :--- | :---: |
| **Dual DB Role & Fail-Closed RLS Tests** | Tests execute as low-privilege `prepai_app` (non-owner, `NOSUPERUSER NOBYPASSRLS`); prove querying/inserting without `app.current_tenant_id` fails closed and Tenant A cannot read/write Tenant B rows | **Phase 1 (Slice 1.1)** |
| **RBAC, CSRF & Rate-Limit Security Tests** | Student blocked from `/university/*` and `/admin/*`; refresh token reuse revokes family; CSRF/Origin enforced; login rate limits & OTP lockout work | **Phase 1** |
| **Migration Tests** | Alembic `upgrade head` -> `downgrade` -> `upgrade head` succeeds cleanly on empty DB under `prepai_migrator` | **Phase 1 (Slice 1.1)** |
| **Deterministic Planner & Evidence Tests** | Fixed student states produce reproducible 25-min daily plans; Stage 1/2 cannot auto-promote to Stage 3/4 | **Phase 2** |
| **Small-Cohort Privacy Property Tests** | Randomized 150-trial cohort partitioning proves `<5` totals and completions cannot be isolated by subtraction; runs with fixed seed (`20261212`) in normal suite plus one random-seed verification (`PREPAI_COHORT_PROP_SEED=random`) on full verification | **Phase 2** |
| **Mentor Grounding Tests** | Mentor responses include record citations and reject prompt-injected instructions | **Phase 2** |
| **SQL Sandbox Escape & Grader Tests** | Known correct/wrong SQL grading accuracy; timeouts kill slow queries (`SELECT` recursive/cartesian); DDL/file/network blocked | **Phase 3** |
| **Consent & Retention Tests** | Voice consent enforcement; expired OTP/audio retention purge deletes raw files | **Phase 4** |
| **Opportunity Verification & Expiry Tests** | Unverified listings hidden; expired deadlines auto-archived; eligibility gap math exact | **Phase 5** |

> **Full-Suite Test Commands (Deterministic Fixed Seed + Extra Random-Seed Cohort Verification):**
> ```powershell
> Set-Location d:\prepaiMVP\backend
> # 1. Normal full suite (uses deterministic cohort property seed PREPAI_COHORT_PROP_SEED=20261212)
> d:\prepaiMVP\.venv\Scripts\pytest.exe -v
> # 2. Extra random-seed verification run for cohort privacy property test
> $env:PREPAI_COHORT_PROP_SEED = "random"
> d:\prepaiMVP\.venv\Scripts\pytest.exe tests\test_phase2_pre_step_a_properties_and_mark_done.py -k property -v
> Remove-Item Env:PREPAI_COHORT_PROP_SEED -ErrorAction SilentlyContinue
> ```

> **Low-RAM Execution Discipline (~7.42 GB usable RAM):** Never run `next dev`, PostgreSQL, Ollama, and heavy Playwright/Vitest/pytest suites simultaneously. Run backend `pytest`, frontend `Vitest`, `next build`, and standalone `Playwright` E2E (`PLAYWRIGHT_BROWSERS_PATH=D:\caches\ms-playwright`) sequentially, stopping background servers afterward.
>
> **Manual Walkthrough Step 1 & Canonical Local Run Command:**
> Always run migrations first (Step 1 in all manual walkthroughs; `development` startup warns loudly if behind):
> ```powershell
> Set-Location d:\prepaiMVP\backend
> d:\prepaiMVP\.venv\Scripts\alembic.exe upgrade head
> d:\prepaiMVP\.venv\Scripts\uvicorn.exe app.main:create_app --factory --host 127.0.0.1 --port 8000
> ```
> *(`backend/app/main.py` defines `create_app()` and also exports `app = create_app()`, so both `app.main:create_app --factory` and `app.main:app` run the identical FastAPI app; use `app.main:create_app --factory` consistently. Manual walkthroughs: Step 1 `alembic.exe upgrade head`, then `scripts\manual_walkthrough_1_3b.py` or `scripts\manual_walkthrough_phase2.py`.)*

---

## 2. Deployment Architecture (Zero-Cost Demo vs. Real-Student Pilot)

### Stage A: Local Development & Synthetic Demos (`0 INR/month`)
- **Frontend:** Next.js local dev/build (`localhost:3000`) or **Cloudflare Pages** free tier (commercial use permitted `[VERIFY]`; static/client export or compatible edge adapter — **never Vercel Hobby**, which prohibits commercial SaaS `[VERIFY]`).
- **Backend + DB:** Local laptop (FastAPI + Python 3.11.9 `.venv` on `D:`, native PostgreSQL 16 + `pgvector`, Ollama on `D:\Ollama` with `OLLAMA_MODELS=D:\ollama-models`).
- **Free Demo Hosting Option (Synthetic Data Only):** Oracle Cloud Always Free ARM (`2 OCPUs, 12 GB RAM` `[VERIFY]`, requires card verification and risks idle reclamation) or Render + Neon free tiers (sleep/cold starts, no real student data).

### Stage B: Real-Student Pilot Hosting (`~1,500–5,000 INR/month` — Approved Only After Pilot Commitment)
- **Strict Rule:** Do **not** host real student PII on auto-pausing free tiers without automated backups or unclear DPDP terms.
- **Same-Site Cookie Routing Plan:** Serve frontend and `/api/*` backend under the **same parent domain** (e.g., `app.prepai.in` + `api.prepai.in` with matching `COOKIE_DOMAIN` or **reverse-proxy** `/api/*` behind Caddy/Nginx on `app.prepai.in/api/*`) so `SameSite=Lax` `HttpOnly` refresh cookies work without cross-origin/third-party cookie breakage.
- **Target Pilot Stack (`[VERIFY]` exact vendor pricing before purchase):**
  - Small reliable Linux VM (2–4 vCPU, 4–8 GB RAM) running FastAPI + Worker + Caddy/Nginx TLS (`~500–2,000 INR/mo`).
  - Managed PostgreSQL 16 + `pgvector` with automated daily backups & PITR (`~0–2,000 INR/mo`).
  - Cloudflare Pages frontend + custom domain (`~800–1,500 INR/yr`) + Brevo/Resend transactional email OTP (`0 INR` free tier `[VERIFY]`).
  - Non-training commercial LLM API with hard per-tenant caps (`~500–3,000 INR/mo` for 30–100 students with pre-generated cached notes).

---

## 3. Monitoring, Backups & Maintenance (Low-RAM Friendly)

Skip heavy Prometheus + Grafana locally (`7.42 GB` RAM). Use lightweight observability:
1. **Structured JSON Logs:** Request ID, `tenant_id`, `user_id`, route, status, latency, error tracebacks.
2. **Health Endpoint (`/api/v1/health`):** Verifies Postgres connectivity, `pgvector` availability, worker heartbeat (`jobs` table age), and active `LLMProvider`.
3. **Error Tracking & Uptime (Pilot):** **Sentry** free tier (`[VERIFY]`) + **Uptime Kuma** (MIT, lightweight self-hosted) for endpoint alerts.
4. **Backup & Restore Runbook (Pilot):** Daily encrypted `pg_dump` (with checksum verification) stored off-host (e.g., Cloudflare R2 free tier `[VERIFY]` or encrypted object storage) + monthly tested restore drill before onboarding any university cohort.
