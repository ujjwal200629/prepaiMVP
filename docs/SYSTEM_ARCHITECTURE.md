# PrepAI — System & Opportunity Discovery Architecture

> **Merged From (Section 8):** `SYSTEM_ARCHITECTURE.md`, `OPPORTUNITY_DISCOVERY_ARCHITECTURE.md`  
> **Architectural Style:** Modular Monolith (No Microservices)

---

## 1. High-Level Architecture

PrepAI runs as **one modular monolith** optimized for low RAM (`7.42 GB` usable on dev laptop), low operational complexity, and clean cloud portability:

```text
+-------------------------------------------------------------------+
|  Browser (Next.js App Router + React + Tailwind + shadcn/ui)      |
|  - Student / University / Super Admin UI                          |
|  - Optional Pyodide WebAssembly (unverified Python practice)      |
+---------------------------------+---------------------------------+
                                  | HTTPS / JSON + HTTP-only Cookie
                                  v
+-------------------------------------------------------------------+
|  FastAPI Backend (Python 3.11.9, SQLAlchemy 2, Pydantic v2)       |
|  Modules: auth, tenants, intelligence, planner, assessments,      |
|           projects, mentor, interviews, opportunities, analytics  |
+--------+-------------------+-------------------+------------------+
         |                   |                   |
         | SQL + RLS         | Subprocess        | HTTP / Local RPC
         v                   v                   v
+----------------+  +------------------+  +-------------------------+
| PostgreSQL 16  |  | SQL Sandbox      |  | Local Inference (dev)   |
| + pgvector     |  | Worker Process   |  | - Ollama (1 model max)  |
| - App Tables   |  | (Read-only       |  | - bge-small / MiniLM    |
| - Outbox Events|  |  DuckDB/SQLite,  |  | - faster-whisper (Ph 4) |
| - SKIP LOCKED  |  |  timeout + RAM   |  | - Kokoro TTS (Ph 4)     |
|   Job Queue    |  |  limits)         |  | [HostedProvider: OFF]   |
+--------+-------+  +------------------+  +-------------------------+
         ^
         | Polls & Schedules
+--------+----------------------------------------------------------+
|  Single Background Worker Process                                 |
|  - Postgres SKIP LOCKED job runner + APScheduler                  |
|  - Deterministic Orchestrator consuming outbox `events`           |
|  - Batch note/variant generation, decay, expiry, reminders        |
+-------------------------------------------------------------------+
```

### Key Architectural Decisions
1. **No Microservices, No Redis/Celery Initially:** PostgreSQL `jobs` table (`SELECT ... FOR UPDATE SKIP LOCKED`) + `APScheduler` handles async jobs and cron schedules cleanly inside one worker process, saving RAM and deployment complexity.
2. **Modular Domain Boundaries:** FastAPI code is organized by domain modules (`src/domains/<module>/`) communicating via internal service interfaces and the `events` outbox table.
3. **Strict Process Isolation for Student SQL:** Student SQL queries **never** execute inside the FastAPI web worker or against the application PostgreSQL database. They run inside a separate subprocess against an ephemeral read-only DuckDB/SQLite dataset with strict timeouts and row caps.
4. **Stateless API Tier:** Web sessions use short-lived JWTs + DB-backed HTTP-only refresh tokens so the backend scales horizontally without sticky sessions when deployed.

---

## 2. Backend Module Layout (Target Structure — No Code Written Yet)

```text
backend/
  app/
    core/          # config, logging, security, RLS session helper, rate limiting
    db/            # SQLAlchemy 2 base, Alembic migrations, outbox & job queue
    llm/           # LLMProvider interface, MockProvider, OllamaProvider, disabled HostedProvider
    orchestrator/  # Deterministic rules engine, priority scorer, approval gate
    workflows/     # Shared agent execution framework + 6 workflow definitions
    domains/
      auth/
      tenants/
      intelligence/  # Skill graph, 4-stage evidence model, Career Passport
      learning/      # Curated resources, pre-generated notes, grounded mentor
      assessments/   # Question bank, variant engine, SQL sandbox runner
      projects/      # Monthly project templates, GitHub read-only check, defence Qs
      interviews/    # Phase 4 text/voice interview engine
      opportunities/ # Phase 5 opportunity DB, verification, matching, tracker
      analytics/     # Phase 6 university & super-admin aggregations
  tests/             # Unit, integration, RLS isolation, sandbox escape tests
frontend/
  src/app/           # Next.js App Router ((auth), student, university, admin, passport)
  src/components/    # shadcn/ui + domain components
```

---

## 3. Event-Driven Outbox & Background Execution

1. Domain mutations (e.g., `submit_assessment`, `complete_resource`, `submit_milestone`) write domain state **and** an `events` row in the **same PostgreSQL transaction**.
2. *(Phase 1 Caveat)* Email OTP/invite dispatch in Phase 1 uses FastAPI `BackgroundTasks` (in-process, **not durable** across restarts) and will move to the transactional `events` outbox/worker in Phase 2.
3. The worker polls unprocessed `events` -> routes to the **Deterministic Orchestrator** -> updates `plan_items` / `student_skill_evidence` / `notifications` -> logs `agent_runs` and `audit_logs`.
4. Scheduled tasks (APScheduler): nightly evidence recency decay check, daily plan refresh, opportunity auto-expiry (`expires_at < now()`), deadline reminders, and retention cleanup (audio/OTP purge).

---

## 4. Opportunity Discovery & Matching Architecture (Phase 5)

To avoid brittle scraping and broken/fake links that destroy student trust:

1. **MVP Source Strategy (Curated + Official Feeds Only):**
   - **Primary:** Manually curated database of 20–50 verified India-relevant Data Analyst internships, entry-level roles, fellowships, and scholarships.
   - **Official Feeds (Optional Phase 5B):** Official GitHub/Adzuna API (`[VERIFY]` free tier limits) or official government/scholarship RSS feeds that enqueue **unverified candidate drafts** into `opportunity_sources`.
   - **Prohibited:** Scraping LinkedIn, Unstop, Internshala, LeetCode, or HackerRank in violation of Terms of Service.
2. **Mandatory Human Verification Gate:**
   - Every opportunity starts as `verification_status = 'pending'`.
   - Only a `super_admin` verifying the official `source_url` and deadline can transition it to `verified` (`verified_by`, `verified_at`).
   - Unverified opportunities are **never shown to students** and **never labelled verified**.
   - Auto-expiry job marks `status = 'expired'` as soon as `deadline_at` passes.
3. **Deterministic Eligibility & Gap Matching:**
   - Rules engine evaluates student's **Stage 3+ verified skills**, graduation year, degree/branch, and location constraints against `opportunity_eligibility`.
   - Computes structured match categories: `Eligible Now`, `1–2 Missing Verified Skills` (with exact skill links to Today's Plan), or `Ineligible (Hard Constraint)`.
4. **Application Flow (`APPROVAL_REQUIRED` Boundary):**
   - PrepAI **never** auto-submits applications externally.
   - Students save opportunities, track preparation milestones, click the official `source_url` to apply themselves, and maintain status transitions (`Discovered -> Recommended -> Saved -> Preparing -> Applied -> Shortlisted -> Selected | Rejected | Expired`).
