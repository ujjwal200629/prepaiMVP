# PrepAI — UI/UX, Design System, Information Architecture & Responsive Design

> **Merged From (Section 8):** `DESIGN_SYSTEM.md`, `INFORMATION_ARCHITECTURE.md`, `USER_FLOWS.md`, `SCREEN_INVENTORY.md`, `RESPONSIVE_DESIGN.md`  
> **UI Stack:** Next.js (App Router), React, TypeScript, Tailwind CSS, `shadcn/ui` (all MIT — `[VERIFY]` versions at install)

---

## 1. Design System Principles

1. **Students First, Evidence Visible:** Every screen clearly distinguishes **Self-Reported**, **Learning Completed**, **Assessment Verified**, and **Practically Demonstrated** stages using consistent badges and color + icon + text (never color alone, for color-blind accessibility).
2. **Low-Friction 25-Minute Daily Loop:** The landing student experience centers on *"What should I do in my 25 minutes today?"* rather than overwhelming menus.
3. **Calm, High-Clarity Typography & Surfaces:** High-contrast light-first academic/professional palette (optional dark mode later), clean tabular numbers for readiness scores/deadlines, generous spacing.
4. **Explicit Simulation & Advisory Labelling:** Any mocked LLM output, synthetic cohort data, or advisory project review must show a visible **`SIMULATED`** or **`ADVISORY — NOT VERIFIED`** pill.
5. **WCAG 2.1 AA Minded:** Keyboard-navigable controls, visible focus rings, `>= 4.5:1` text contrast, semantic headings, ARIA labels on charts/progress indicators, and accessible form validation.

### Design Tokens (Tailwind / CSS Variables Baseline)
| Token | Role | Value / Guidance |
| :--- | :--- | :--- |
| `--bg-canvas` | App background | `#F8FAFC` (Slate 50) |
| `--bg-surface` | Cards / panels | `#FFFFFF` with `1px solid #E2E8F0` |
| `--text-primary` | Body & headings | `#0F172A` (Slate 900) |
| `--text-muted` | Secondary metadata | `#475569` (Slate 600) |
| `--brand-primary` | Primary CTA / active nav | `#1D4ED8` (Blue 700) |
| `--stage-1` | Self-reported | `#64748B` (Neutral Slate badge + outline circle) |
| `--stage-2` | Learning completed | `#0284C7` (Sky 600 + book icon) |
| `--stage-3` | Assessment verified | `#059669` (Emerald 600 + check-shield icon) |
| `--stage-4` | Practically demonstrated | `#7C3AED` (Violet 600 + award/code icon) |
| `--warn` / `--risk` | Expiry / at-risk / flag | `#D97706` (Amber 600) / `#DC2626` (Red 600) |
| Typography | UI & Data / Code | `Inter` (sans) + `JetBrains Mono` (SQL, code, IDs) |

---

## 2. Information Architecture (IA)

Three distinct route groups under one Next.js App Router application, strictly gated by authenticated RBAC role:
- **Public / Auth (`/`, `/login`, `/verify-otp`, `/consent`, `/passport/[shareToken]`):** Login, email OTP verification, DPDP consent acceptance, public student-shared Career Passport view.
- **Student Workspace (`/student/*`):** Home (Today's Plan), Goal & Skill Graph, Assessments & SQL Practice, Resources & Notes, AI Mentor, Monthly Projects, Interviews, Opportunities & Tracker, Career Passport, Analytics, Agent Activity, Privacy & Settings.
- **University Workspace (`/university/*`):** Executive Readiness Overview, Departments & Batches, Student Roster & At-Risk Drilldown, Skill Distribution Heatmap, Placement Readiness & Exports.
- **Super Admin Workspace (`/admin/*`):** Tenants & Licences, Curriculum & Notes QA, Question Bank & Variants, Opportunity Verification Queue, Agent Config & Approvals, AI Usage & Cost Budgets, Audit Logs & System Health.

---

## 3. Core User Flows

### Flow A: Student Onboarding -> Baseline -> First Daily Plan
1. Student logs in -> verifies email via OTP -> reviews & accepts DPDP consent checkboxes (analytics, AI processing, optional audio later).
2. Confirms target track (**Data Analyst**) & daily time budget (default **25 mins**).
3. Takes initial diagnostic (short MCQs + foundational SQL problems).
4. System computes initial 4-stage competency profile -> Orchestrator generates **Today's Plan** -> Student sees gaps + first 25-minute tasks.

### Flow B: Daily Learning -> SQL Verification -> Evidence Promotion
1. Student opens Today's Plan -> reads pre-generated, reviewed 1-page Note -> marks resource/lesson complete (`learning_completed`, Stage 2).
2. Opens SQL Practice / Timed Assessment -> runs SQL in sandboxed DuckDB/SQLite worker -> deterministic grader passes -> skill upgrades to `assessment_verified` (Stage 3).
3. Completes Monthly Project milestone + submits GitHub link -> answers defence questions -> review confirmed -> skill upgrades to `practically_demonstrated` (Stage 4).

### Flow C: Opportunity Discovery -> Gap Check -> Application Tracking
1. Student opens Verified Opportunities -> views ranked matches with explicit eligibility breakdown (`Qualified` vs `1 Missing Skill`).
2. Approves saving/tracking -> manually applies on official external URL -> updates Tracker status (`Saved -> Preparing -> Applied -> Shortlisted -> Selected/Rejected/Expired`).

### Flow D: University Admin Cohort Triage
1. TPO/HoD logs into `/university/dashboard` -> filters by Batch/Department -> inspects Readiness Band counts & top missing skills (e.g., *SQL Window Functions* at 62% Stage 1/2).
2. Opens At-Risk list -> exports CSV of students needing targeted SQL lab intervention.

---

## 4. Complete Screen Inventory (Mapped by Phase)

| Portal | Screen / Route | Primary Purpose | Phase |
| :--- | :--- | :--- | :---: |
| **Auth/Public** | `/login`, `/register`, `/verify-otp` | Password + Argon2 login, OTP verification | 1 |
| **Auth/Public** | `/student/onboarding`, `/student/privacy` | Goal selection, DPDP consent, export/delete controls | 1 |
| **Auth/Public** | `/passport/[shareToken]` | Read-only consent-shared Career Passport | 3 |
| **Student** | `/student/dashboard` | Today's 25-min plan, readiness summary, alerts | 1–2 |
| **Student** | `/student/roadmap` | Data Analyst skill graph + 4-stage status + gaps | 2 |
| **Student** | `/student/learn` & `/student/notes/[skillId]` | Curated resource links + reviewed 1-page notes + flag button | 2 |
| **Student** | `/student/mentor` | Grounded AI mentor with DB record citations | 2 |
| **Student** | `/student/practice` & `/student/assessments` | SQL sandbox practice, Pyodide practice (unverified), timed tests | 3 |
| **Student** | `/student/projects` | Monthly project milestones, GitHub link-in, defence Qs | 3 |
| **Student** | `/student/interviews` | Text (4A) & turn-based voice (4B) interview + 6-dim report | 4 |
| **Student** | `/student/opportunities` & `/student/tracker` | Verified opportunities, gap explanations, calendar, status tracker | 5 |
| **Student** | `/student/passport` & `/student/activity` | Career Passport sharing control + Agent Activity Centre | 3 / 2 |
| **University** | `/university/dashboard` | Readiness bands, cohort engagement, summary KPIs | 1 / 6 |
| **University** | `/university/departments`, `/university/batches` | Department/batch breakdowns & syllabus alignment views | 6 |
| **University** | `/university/students` & `/university/skills` | Student drilldown, at-risk filter, skill-stage distribution | 6 |
| **University** | `/university/reports` | Accreditation/placement summary & CSV exports | 6 |
| **Super Admin** | `/admin/tenants` | Create/manage university tenants, seat limits, statuses | 1 / 6 |
| **Super Admin** | `/admin/content` & `/admin/questions` | Review/approve skill notes, resources, MCQ/SQL variants | 2–3 |
| **Super Admin** | `/admin/opportunities` | Human verification queue (`source_url`, `expires_at`) | 5 |
| **Super Admin** | `/admin/agents`, `/admin/costs`, `/admin/health` | Orchestrator rules, approvals, AI budget caps, audit logs, health | 1–6 |

---

## 5. Responsive Design Strategy

- **Mobile-First Breakpoints (Tailwind standard):** `360px` (`base`), `640px` (`sm`), `768px` (`md`), `1024px` (`lg`), `1280px` (`xl`).
- **Student Portal on Mobile (`< 768px`):** Bottom navigation bar (`Plan`, `Roadmap`, `Practice`, `Opps`, `More`) so students on phones can read notes, review flashcards/MCQs, check opportunities, and chat with the mentor seamlessly.
- **SQL & Project Workspaces (`>= 768px` recommended):** Split-pane SQL editor + schema browser + result table on desktop/tablet; stacked tabbed layout (`Prompt` / `Schema` / `SQL Editor` / `Results`) on mobile with subtle notice recommending desktop for heavy SQL/BI work.
- **University & Admin Dashboards:** Desktop-optimized tables (`>= 1024px`) with horizontal scroll wrappers and collapsible summary cards on smaller viewports.
