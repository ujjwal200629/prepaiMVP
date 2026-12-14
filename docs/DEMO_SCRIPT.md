# PrepAI — 10-Minute University Demo Script (`APP_ENV=development`)

> **Scope Rule:** Every claim in this script reflects **only** what exists and runs in PrepAI today (Phase 1 Slices 1.1–1.4 + Thin Phase 2 Steps A–E). Every catalog item is currently **`DRAFT`**. Student data in this demo is **100% synthetic (`@cohort-demo.example.test`)**.

---

## 0. Before a Live Demo

Follow this checklist in order (tested on `~7.4 GB` RAM laptop):

- [ ] **Close all other apps** (browsers/tabs, heavy IDEs, Docker, Ollama) so memory stays clear for PostgreSQL + FastAPI + Next.js.
- [ ] **Run database migrations:**
  ```powershell
  Set-Location d:\prepaiMVP\backend
  d:\prepaiMVP\.venv\Scripts\alembic.exe upgrade head
  ```
- [ ] **Seed the isolated synthetic cohort (`67` students across `CSE=28`, `DSAI=24`, `ECE=12`, `MECH=3` and `2` batches):**
  ```powershell
  d:\prepaiMVP\.venv\Scripts\python.exe scripts\seed_synthetic_cohort.py --seed
  ```
  *(Enter a fresh interactive demo password when prompted via `getpass`. Never use a real password.)*
- [ ] **Use the Next.js production build (`npm run start`)** instead of `npm run dev` (ensure `npm run build` already succeeded beforehand):
  ```powershell
  # Terminal 1 (Backend)
  Set-Location d:\prepaiMVP\backend
  d:\prepaiMVP\.venv\Scripts\uvicorn.exe app.main:create_app --factory --host 127.0.0.1 --port 8000

  # Terminal 2 (Frontend — production build only)
  Set-Location d:\prepaiMVP\frontend
  npm run start
  ```
- [ ] **Have a screen recording ready as backup** in case laptop RAM, local services, or screen-sharing lags during the call.
- [ ] **Delete the synthetic cohort afterwards** once the demo ends (`scripts\seed_synthetic_cohort.py --delete`).

---

## 1. Minute-by-Minute Walkthrough (10 Minutes)

### Minute 0:00–1:30 — Login & Consent-First Privacy Architecture (`/login`)
- **Open:** `http://localhost:3000/login`
- **Accounts (slug `demo-cohort-uni`):**
  - Sample student: `student.01@cohort-demo.example.test` (or walk straight through consent if showing a fresh student)
  - University Admin: `admin@cohort-demo.example.test`
  - University Staff (read-only): `staff@cohort-demo.example.test`
- **Say:**
  - *"PrepAI is not an LMS, generic chatbot, or course marketplace. It separates **what a student covered** from **what is provisionally estimated** and **what is verified** — and gives your placement cell group-level visibility without exposing individual student practice struggles."*
  - *"Access tokens stay in memory only (zero `localStorage` or `sessionStorage`), refresh sessions use `HttpOnly` `SameSite=Lax` cookies with CSRF checks, and students must grant required analytics consent (`core_analytics`) before accessing any learning route."*

---

### Minute 1:30–4:30 — Student Portal Preview (`/student/dashboard` -> `/student/diagnostic` -> `/student/roadmap`)
> Sign in briefly as `student.01@cohort-demo.example.test` (or use one synthetic student whose diagnostic is submitted/ready).

1. **`/student/dashboard` & `/student/goal`:**
   - **Point to:** The **`SYNTHETIC DEMO DATA`** header badge/banner and the **`DRAFT CONTENT`** banner (*"This content is still being reviewed. Do not rely on it yet."*).
   - **Point to:** Daily time budget (`15–60 min`), deterministic Daily Plan (**max 4 items/day** with a plain-language reason for each recommendation), and the idempotent **`Mark done`** button.
   - **Say:** *"Daily scheduling runs deterministically on prerequisites, diagnostic gaps, and the student's time budget — no black-box LLM choosing tasks. Notice that clicking 'Mark done' updates the daily checklist only; it does NOT promote a skill's evidence stage."*

2. **`/student/diagnostic` & `/student/diagnostic/results/[attempt_id]`:**
   - **Point to:** Upfront privacy notice (*"Your university sees only group summaries..."*), randomized option order, automatic server-side save/resume across page reloads, no countdown timer, 14-day retake cooldown (`409` with next allowed date), and **"Report a problem with this question"**.
   - **Point to (Results):** Clear **`PROVISIONAL`** label (*"a starting estimate, not a verified skill"*), **pillar-level** summaries (`Spreadsheets`, `SQL`, `Python basics`, `BI & Storytelling` — showing *"not enough questions to estimate"* when items `< 3`), and post-submit itemised explanations (never sent over the network before submit).
   - **Say:** *"There is no single 'employability percentage' score from an unproctored baseline quiz. A baseline cannot inflate a student into 'verified'."*

3. **`/student/roadmap`:**
   - **Point to:** `48` curated Data Analyst skills grouped by pillar with prerequisite-ordered **"next up"** skills, the 5-row plain-language **Evidence Stages** legend (`Not tested` -> `Diagnostic estimate (Provisional)` -> `Learning completed (passed a short check)` -> `Assessment verified — Available in a later phase` -> `Practically demonstrated — Available in a later phase`), curated official resource links (`rel="noopener noreferrer"`), and a **Stage 2 short check** (`2-of-2` items required, `3` max failed attempts, `24h` retry cooldown).
   - **Say:** *"Even passing the Stage 2 check only records 'passed a short check' with low confidence (`0.35`). Passing Stage 2 still never counts as 'verified' in university analytics."*

4. Click **`Sign out`**.

---

### Minute 4:30–7:30 — University Portal: Group Analytics & Privacy Suppression (`/university/dashboard`)
> Sign in with Slug `demo-cohort-uni`, Email `admin@cohort-demo.example.test`.

- **Point to:**
  1. **`SYNTHETIC DEMO DATA`** badge & banner (proving clearly synthetic isolation).
  2. **"Group summaries only"** header and the **Completion denominator note** (*all active, email-verified students registered in the institution, not just those who started; students without a department/batch appear only in Overall totals*).
  3. **Department Completion (`CSE`, `DSAI`, `ECE`, `MECH`) & Batch Completion (`2026`, `2027`):**
     - Highlight **`Mechanical Engineering` (`MECH`, `n = 3 < 5`) showing `"hidden to protect privacy"`**.
     - Highlight **`Electronics Engineering` (`ECE`, `n = 12`) also showing `"hidden to protect privacy"`** because PrepAI applies complementary/differencing suppression so nobody can subtract `Overall - (CSE + DSAI + ECE)` to deduce `MECH`'s small group!
  4. **Pillar-level Diagnostic Distribution:** Group-level provisional performance only (`Below baseline` / `Developing` / `Strong` / `Not enough data`), with privacy suppression on small cells.
  5. **Controlled Departments, Batches & Exact-Email Cohort Assignment (Admin-only):**
     - Show `Create department` / `Create batch` and `Assign to cohort` by exact institutional email (returns only `{"assignments_applied": N}` — never lists, searches, or confirms individual user accounts).

- **Say:** *"Your TPO gets clean cohort visibility across batches and departments without building a surveillance tool against individual students."*

---

### Minute 7:30–9:00 — Invitations & Staff Read-Only Separation (`/university/invites` + `university_staff`)
1. Click **`Manage Invites →`** on `/university/dashboard` (`/university/invites`).
   - Show the aggregate **Invite Status Counts** (`Pending`, `Accepted`, `Revoked`, `Expired`) — again without exposing a browsable user table.
   - Send one test invite (`e2e.guest@cohort-demo.example.test`, Role `Student`, Department `CSE`, Batch `2027`) -> watch **`Pending`** increment, then click **`Revoke invite`** -> watch **`Revoked`** increment cleanly.
2. Click **`Sign out`**, then sign in as **`staff@cohort-demo.example.test`** (`university_staff`).
   - **Show:** Read-only University Dashboard (*"Read-only access: only a University Admin can create departments or batches."*), no invite link, no cohort creation forms, and server-side `403` enforcement behind the scenes.

---

### Minute 9:00–10:00 — Pilot Readiness Gate & Feedback Wrap-Up
- **Say:** *"Before onboarding any real students, every `DRAFT` skill, diagnostic question, check item, and resource goes through human expert review (`approve_content.py` SHA-256 lock), Stage 2 check banks expand from `2` to `6–8` items per skill, and we complete pilot hosting + admin MFA + DPDP legal sign-off (`docs/PILOT_READINESS_CHECKLIST.md`). Today I'd love your blunt reaction on whether this cohort view fits how your placement team works."*

- **Teardown after the demo (single command):**
  ```powershell
  Set-Location d:\prepaiMVP\backend
  d:\prepaiMVP\.venv\Scripts\python.exe scripts\seed_synthetic_cohort.py --delete
  ```

---

## 2. What NOT to Claim (Strict Honesty Checklist)

- Do **not** claim Stage 3 (sandboxed SQL / Python assessment grading) or Stage 4 (project workspace, GitHub review, Career Passport) work yet — UI labels them *"Available in a later phase"*.
- Do **not** claim an AI mentor, Ollama notes generator, voice mock interview, or automated opportunity matcher is live.
- Do **not** claim NAAC / NBA / NIRF export bundles or CSV downloads exist today (`no student export / CSV in Phase 2 Step D`).
- Do **not** claim content is expert-verified or production-ready (all `48` skills, `24` diagnostic questions, `96` check items, and `28` resources are **`DRAFT`**).
- Do **not** claim current localhost deployment has durable email delivery, multi-worker rate limiting, or MFA enabled yet.

---

## 3. Where Would Our Data Live?

If a university contact asks directly where student data resides:

- **Today (Demo & Development):** Everything runs locally on this laptop inside local PostgreSQL 16 (`127.0.0.1:5433`) using **100% synthetic data** (`@cohort-demo.example.test`). No real student data is stored anywhere.
- **For a Pilot:** Before onboarding any real students, data would move to a **managed or self-hosted database in an India region with encrypted backups**, only after signing a formal **Data Processing Agreement (DPA)**.
- **Vendor Status:** **No hosting or database vendor has been chosen yet.** Do not name a cloud/hosting vendor or claim regulatory compliance, certifications, or completed external security audits.

---

## 4. Grounded Answers to Likely Questions

| Likely Question | Honest, Code-Verified Answer Today |
| :--- | :--- |
| **Where would our data live?** | See Section 3 above: today only locally on this laptop with synthetic data; for a pilot, a managed or self-hosted database in an India region with encrypted backups after signing a DPA (no vendor chosen yet). |
| **Who sees individual student data?** | **Not the university.** University Admin and Staff portals query **aggregate-only** endpoints protected by minimum cohort size (`n >= 5`) + complementary cell suppression, and no university endpoint returns student names, emails, or individual scores. Inside the database, tenant isolation uses `tenant_id` + PostgreSQL `FORCE ROW LEVEL SECURITY` via low-privilege `prepai_app` (and a separate read-only `prepai_platform` role without `password_hash` for audited `super_admin` directory views). |
| **What does the `DRAFT CONTENT` banner mean?** | All `48` skills, `24` diagnostic questions, `96` Stage 2 check items (`2`/skill), and `28` curated resource links currently carry status `DRAFT`. Production (`APP_ENV=production`) refuses to serve `DRAFT` content. Only `prepai_migrator` can promote items to `APPROVED` with a named reviewer, date, and SHA-256 hash — and any content change auto-reverts status back to `DRAFT`. Before pilot, check banks also expand from `2` to `6–8` items/skill. |
| **What is `SIMULATED` right now?** | Three specific components: **(1) Email delivery** (`ConsoleEmailSender` logs OTPs/invite tokens to console in `development` via `BackgroundTasks`, no live external email sender wired yet); **(2) LLM Provider** (`MockProvider` returns deterministic `[SIMULATED]` stubs; no local Ollama or hosted API runs during student flows); **(3) Ops/Home shells** (`/` landing page and `/admin/tenants` ops directory are marked `SIMULATED`, whereas Student & University Phase 2 screens serve real PostgreSQL-backed data). |
| **What is NOT built yet?** | Stage 3 verified SQL sandbox & timed assessments; Stage 4 monthly projects, GitHub link-in, viva defence & Career Passport; Ollama-generated notes & grounded AI mentor; text/voice mock interviews; curated opportunity verification & tracker; TOTP MFA for admins; self-service password reset; durable email outbox; shared rate limiter; DPDP export/delete endpoints; and recruiter portal. Full tracker: [PILOT_READINESS_CHECKLIST.md](./PILOT_READINESS_CHECKLIST.md). |
