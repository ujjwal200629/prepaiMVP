# PrepAI — Portal Specifications (Student, University, Super Admin)

> **Merged From (Section 8):** `STUDENT_PORTAL_SPECIFICATION.md`, `UNIVERSITY_PORTAL_SPECIFICATION.md`, `SUPER_ADMIN_PORTAL_SPECIFICATION.md`  
> **Scope Rule:** All three portals are role-scoped views over the unified Student Intelligence Layer. **Recruiter Portal** is explicitly post-MVP.

---

## 1. Student Portal (`/student/*`) — `role: student`

Primary goal: drive 20–30 minute daily evidence-building loops and maintain a truthful Career Passport.

### Core Modules & Behavior
1. **Dashboard (`/student/dashboard`)**
   - Displays **Today's Prioritized Plan** (default 25-min budget), readiness band (`Not Ready` -> `Placement Ready`), active streak/weekly minutes, upcoming verified deadlines, and **"Why today?"** deterministic explanation.
   - Visibly flags any simulated/mock blocks with `SIMULATED`.
2. **Goal Selection & Onboarding (`/student/onboarding`)**
   - Locks MVP track to **Data Analyst** (future tracks disabled/labelled coming soon), configures daily time budget (15–60 mins, default 25) and graduation batch/department metadata.
3. **Roadmap & Skill Graph (`/student/roadmap`)**
   - Visualizes the 40–60 Data Analyst skills grouped by domain (Excel, SQL, Python Basics, BI/Storytelling) with prerequisite links and distinct Stage 1–4 badges (`self_reported`, `learning_completed`, `assessment_verified`, `practically_demonstrated`).
4. **Resources & Notes (`/student/learn`, `/student/notes/[skillId]`)**
   - Curated external links (official docs, verified YouTube video IDs, datasets) with duration and skill tags.
   - Pre-generated, human-reviewed 1-page skill notes + prerequisite cheat-sheet + **"Flag inaccurate content"** feedback button.
5. **Grounded AI Mentor (`/student/mentor`)**
   - Conversational tutor scoped strictly to the logged-in student's DB profile, skill evidence, attempts, and approved notes. Every response renders clickable **Record Citations** (e.g., *Attempt #42: SQL Joins 45%*).
6. **Practice & Assessments (`/student/practice`, `/student/assessments`)**
   - **SQL Practice & Verified Assessments:** Interactive SQL editor backed by sandboxed DuckDB/SQLite worker; displays schema, sample rows, and canonical result diff.
   - **Python Practice (Optional Phase 3):** Browser Pyodide runner explicitly labelled **`PRACTICE ONLY — DOES NOT VERIFY STAGE 3`**.
   - **Timed Assessments:** Parameterized MCQ + SQL sets with anti-copy variants; updates Stage 3 evidence deterministically.
7. **Monthly Projects (`/student/projects`)**
   - Milestone-based Data Analyst projects, rubric preview, file/URL submission, read-only public GitHub link verification, and tailored project defence questions. LLM review comments are visibly tagged **`ADVISORY`**.
8. **Interviews (`/student/interviews`) — Phase 4**
   - Turn-based text interview (Phase 4A) and push-to-talk voice interview with editable transcript (Phase 4B); outputs 6-dimension diagnostic report without penalizing accent or speed.
9. **Opportunities & Application Tracker (`/student/opportunities`, `/student/tracker`) — Phase 5**
   - Human-verified opportunities ranked by match score, showing exact met vs. missing skills; calendar view; manual status tracker (`Discovered` -> `Recommended` -> `Saved` -> `Preparing` -> `Applied` -> `Shortlisted` -> `Selected`/`Rejected`/`Expired`).
10. **Career Passport (`/student/passport` & `/passport/[shareToken]`)**
    - Displays verified skills (Stage 3/4 separated cleanly from Stage 1/2), project links, and readiness summary. Student generates/revokes public share tokens (`APPROVAL_REQUIRED`).
11. **Agent Activity Centre & Privacy (`/student/activity`, `/student/privacy`)**
    - Plain-language timeline of orchestrator plan changes and agent runs; DPDP consent toggles (Phase 1); JSON data export & account deletion request endpoints deferred to Phase 6.

---

## 2. University Portal (`/university/*`) — `roles: university_admin, university_staff`

Strictly tenant-scoped via JWT `tenant_id` + PostgreSQL RLS (`app.current_tenant_id`). Universities **cannot** edit PrepAI curriculum or author assessments.

### Core Modules & Behavior
1. **Cohort Dashboard (`/university/dashboard` — Phase 1 basic, Phase 6 full)**
   - Readiness Band breakdown across enrolled cohort (`Not Ready`, `Developing`, `Interview Ready`, `Placement Ready`), 7-day / 30-day active engagement, and verification funnel (`Stage 1 -> Stage 4`).
2. **Departments & Batches (`/university/departments`, `/university/batches`)**
   - Filter metrics by department (e.g., CSE, IT, B.Sc Data Science) and graduation year (`2027`, `2028`); optional read-only mapping tags to university syllabus/placement calendar dates.
3. **Student Directory & At-Risk Radar (`/university/students`)**
   - Searchable student table showing verified skill count, last active date, assessment pass rate, and deterministic **At-Risk Flags** (e.g., *Inactive >= 10 days*, *Failed core SQL diagnostic twice*).
4. **Skill Distribution Analytics (`/university/skills`)**
   - Cohort heatmap identifying systemic bottlenecks (e.g., *68% of Batch 2027 stuck below Stage 3 in SQL Aggregations*), informing faculty lab interventions.
5. **Placement & Accreditation Reports (`/university/reports`)**
   - Clean CSV / print-friendly cohort summaries structured for Placement Cell review and accreditation documentation (`[VERIFY]` exact NAAC/NBA/NIRF table needs during pilot discovery).

---

## 3. Super Admin Portal (`/admin/*`) — `role: super_admin`

Cross-tenant platform operations restricted to verified PrepAI operator accounts. Every write action logs an immutable `audit_logs` record.

### Core Modules & Behavior
1. **Tenant & Licence Management (`/admin/tenants`)**
   - Onboard universities, configure domains/invite codes, manage seat caps, view trial/pilot status, and suspend tenants.
2. **Skill Graph, Notes & Resource QA (`/admin/content`)**
   - Create/edit Data Analyst skills & prerequisites; trigger offline note generation drafts; **human-approve** notes and curated resource metadata (`draft -> reviewed -> approved`).
3. **Question Bank & Variant Calibration (`/admin/questions`)**
   - Manage parameterized MCQ/SQL question templates, test SQL reference solutions in sandbox, review student content flags, and inspect item pass-rate drift.
4. **Opportunity Verification Queue (`/admin/opportunities` — Phase 5)**
   - Inspect candidate opportunities (manually entered or official RSS/API sourced), verify official `source_url` and deadline, set `verified_by` + `verified_at`, and auto-expire past deadlines.
5. **Agent Config, Approvals & AI Cost Control (`/admin/agents`, `/admin/costs`)**
   - Toggle active `LLMProvider` (`mock` / `ollama` / disabled `hosted`), configure per-tenant daily/monthly token & call caps, inspect pending/completed approvals, and review `agent_runs` logs.
6. **Audit & System Health (`/admin/health`)**
   - Queue backlog depth, APScheduler job statuses, DB/disk/RAM health summary, error rate logs, and cross-tenant audit log viewer.
