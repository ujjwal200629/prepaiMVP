# PrepAI — Product Vision, PRD, Feature Specifications & MVP Scope

> **Status:** Pre-Phase 1 Architecture & Product Baseline  
> **Confirmed MVP Track:** Data Analyst (Excel, SQL, Python basics, BI)  
> **Language Scope:** English only for MVP  
> **Working Capacity Assumption:** ~6 hours/week solo founder + AI coding assistance

---

## 1. Product Vision & Positioning

PrepAI is a **B2B SaaS career development and employability intelligence platform** sold to universities and used daily by students.

**Core Promise:** A student selects a career target; PrepAI measures verified baseline capability, constructs an evidence-backed gap roadmap, delivers reviewed learning resources and concise notes, tests competence with original anti-copy assessments and sandboxed SQL challenges, guides milestone-driven practical projects, matches verified opportunities with eligibility gap explanations, conducts structured interviews, and aggregates longitudinal proof into a student-controlled **Career Passport** while giving universities real-time, evidence-backed employability analytics.

**Core Differentiator:** PrepAI is **NOT** an LMS, generic video course library, competitive-coding clone, placement ERP, or generic AI chatbot. Its defensible moat is:
1. **Four-stage Competency Evidence Model** separating claim (`self_reported`) from proof (`learning_completed`, `assessment_verified`, `practically_demonstrated`).
2. **Original PrepAI assessments** (parameterized/variant questions + deterministic SQL sandbox grading + viva/project defence questions) rather than copyable LeetCode clones.
3. **One deterministic daily plan** orchestrated across learning, practice, projects, opportunities, and interviews.
4. **Institution-level employability analytics** anchored in verified evidence rather than attendance or course-completion checkmarks.

### What PrepAI Does Not Own / Ownership Rule
- **PrepAI owns** curriculum taxonomy, skill prerequisite graphs, original assessments, note banks, and deterministic scoring rules.
- **Universities do not author curriculum or roadmaps.** Universities buy visibility, cohort onboarding, placement readiness reporting, and (subject to pilot discovery) syllabus/calendar alignment.

---

## 2. MVP Thesis & Success Criteria

**MVP Thesis:** For **one career track (Data Analyst)**, **one pilot university**, and **one cohort of 30–100 students**, prove that students using PrepAI achieve measurable pre/post job-readiness improvement backed by verified evidence, and that the university placement team makes real cohort decisions using the PrepAI dashboard.

### Pilot Success Criteria (Written Exit Gate)
1. Students complete the baseline initial assessment and sustain **>= 3 weeks** of tracked platform activity (designed around **20–30 minute daily sessions**, not unrealistic 120-minute targets).
2. Measurable **pre-to-post score improvement** on an independent benchmark assessment.
3. University placement lead confirms the dashboard directly informed at least one placement/intervention decision.
4. At least one institution signs a paid contract or written Letter of Intent (LOI).

---

## 3. MVP Scope Matrix (In-Scope vs. Deferred)

### In-Scope for MVP (Phases 1–6)
| Capability | MVP Implementation | Phase |
| :--- | :--- | :---: |
| Multi-tenant core & RBAC | `tenant_id` + PostgreSQL fail-closed RLS (`prepai_migrator` vs `prepai_app`); roles `student`, `university_admin`, `university_staff`, `super_admin` | 1 |
| Auth & Consent | FastAPI JWT + `HttpOnly`/`SameSite` refresh cookies + CSRF + strict CORS + login rate limiting + Argon2id + DB email OTP + consent records | 1 |
| Skill Graph (Data Analyst) | 40–60 curated skills across Excel, SQL, Python basics, BI with prerequisite DAG | 2 |
| Initial Assessment | Reviewed MCQ + sandboxed SQL baseline seeding initial evidence states | 2 |
| Competency Evidence Model | 4-stage model with confidence, evidence links, recency/decay | 2 |
| Roadmap & Daily Planner | Deterministic rules/priority scoring engine (20–30 min default budget); LLM only explains | 2 |
| Curated Resources & Notes | Human-curated resource links + pre-generated, human-reviewed one-page skill notes | 2 |
| Grounded AI Mentor | Retrieval over student's own DB records (`student_skill_evidence`, attempts, roadmap) with citations | 2 |
| Question Bank & SQL Sandbox | Parameterized/variant MCQs + read-only DuckDB/SQLite worker process SQL result comparison | 3 |
| Practical Monthly Projects | Milestone templates + rubric + read-only GitHub repo link-in + defence questions (LLM feedback advisory) | 3 |
| Career Passport (Basic) | Verified vs. unverified badges, project links, student-controlled consent sharing link | 3 |
| Interview Engine | Text-based structured interview first, then turn-based STT/TTS voice; 6-dimension report (no accent scoring) | 4 |
| Opportunity Intelligence | Curated, human-verified DB (20–50 opportunities) + deterministic eligibility matching + status tracker | 5 |
| University Analytics & SaaS Ops | Cohort/batch/department readiness analytics, at-risk detection, CSV export, AI cost/usage dashboard, DPDP export/delete endpoints | 6 |

### Explicitly Deferred / Out of MVP
- **Recruiter Portal** (deferred until consent-based Career Passport volume exists).
- **Server-side Python code execution grading** (deferred for pilot; SQL + MCQ + structured project review are sufficient; browser Pyodide optional for unverified practice only).
- **Automated global opportunity web scraping** (fragile, ToS-risky; replaced by curated human-verified entries + official RSS/API feeds).
- **Open-source contribution discovery agent** (niche ROI; deferred).
- **Real-time streaming voice interviews** (replaced by turn-based record -> transcribe -> LLM -> TTS).
- **Multi-language UI/voice** (English only for MVP).
- **Interactive concept-map tutor inside notes**, **payment gateway / automated billing**, and **native mobile apps** (responsive web first).

---

## 4. Functional Requirements & Feature Specifications

### FR-1: Multi-Tenancy, Onboarding & Goals (Phase 1)
- Every tenant-owned row carries `tenant_id` enforced at API dependency layer **and** PostgreSQL Row-Level Security (`app.current_tenant_id`).
- Students sign up via institution invite/domain or admin batch upload, accept explicit DPDP-oriented consent notices, verify email via OTP, and select the **Data Analyst** goal.
- Optional **diagnostic vs. guided onboarding** paths clearly explained.

### FR-2: Competency Evidence & Skill Graph (Phase 2)
- Skills organized as a directed acyclic graph (DAG) with prerequisites (`must_have` vs `recommended`).
- Every `(student_id, skill_id)` tracks: `stage` (`self_reported` | `learning_completed` | `assessment_verified` | `practically_demonstrated`), `confidence` (0.00–1.00), `last_assessed_at`, `decay_factor`, and immutable `evidence_records`.
- AI-generated rubric text or raw LLM scores **never** directly promote a skill to `assessment_verified` or `practically_demonstrated` without deterministic check or human/verifier link.

### FR-3: Deterministic Orchestrator & Daily Plan (Phase 2)
- Consumes outbox `events` (`assessment_completed`, `lesson_completed`, `deadline_near`, `inactivity_detected`, `milestone_submitted`).
- Computes daily tasks using deterministic scoring (`gap_severity * prerequisite_unlock_weight * deadline_urgency`, constrained by `daily_minutes_budget` defaulting to **25 mins**).
- Writes `plan_items` and logs decisions into `audit_logs` + `agent_runs`. Optionally calls `LLMProvider.explain()` to render plain-English "Why today?" copy.

### FR-4: Learning Resources, Pre-Generated Notes & Grounded Mentor (Phase 2)
- Store only official resource URLs/YouTube video IDs + PrepAI metadata (`level`, `duration_mins`, `skill_tags`, `verified_by`). Never scrape or copy third-party copyrighted transcripts/videos.
- Pre-generate concise one-page notes per skill offline, human-review once, mark `review_status = 'approved'`, and serve cached to all students at zero marginal LLM cost.
- AI Mentor queries `pgvector` + PostgreSQL FTS over **only that student's records and approved notes**, always returning structured record citations. Includes a student **"Flag inaccurate content"** control.

### FR-5: Anti-Copy Assessments & SQL Sandbox (Phase 3)
- Question bank stores parameterized templates (`question_variants`) so students receive randomized table values, schemas, or distractors.
- Timed assessments execute SQL answers in an isolated read-only DuckDB/SQLite worker subprocess with strict CPU/wall-clock timeout (`<= 2s`), memory limit, and row-count cap, grading deterministically via canonical result-set comparison.
- Student Python practice (if enabled) runs client-side in WebAssembly (**Pyodide**, marked **Practice Only — Not Verified**).

### FR-6: Practical Monthly Projects & Defence (Phase 3)
- Structured Data Analyst project templates (e.g., *E-commerce Cohort & Funnel Analysis in SQL + BI*, *Retail Sales Data Cleaning & KPI Dashboard*) with 3–4 sequential milestones, explicit deliverables, and scoring rubrics.
- Students submit deliverable files/URLs or read-only public GitHub repo links (external README/repo text sanitized as untrusted data).
- Generates 3–5 tailored **viva/defence questions** tied to the student's submitted project; LLM feedback is visibly tagged **ADVISORY**.

### FR-7: Structured Interview & Career Readiness (Phase 4)
- **Phase 4A (Text first):** Structured turn-based interview drawing context from the student's actual skill evidence, project submissions, and target role gaps; outputs a 6-dimension rubric report (SQL/Technical Accuracy, Analytical Framing, Data Interpretation, Problem Structuring, Communication Clarity, Evidence Alignment).
- **Phase 4B (Turn-based Voice):** Push-to-talk audio -> local `faster-whisper` transcription -> student transcript review/edit step -> LLM follow-up -> local TTS (`Kokoro`). **Never scores accent, speech rate, or filler words.** Requires explicit recording consent and auto-deletes raw audio per retention policy.

### FR-8: Curated Opportunity Intelligence (Phase 5)
- Central opportunity catalog (internships, entry-level analyst roles, scholarships, fellowships) verified **only by a human Super Admin** with `verified_at`, `source_url`, and `expires_at`.
- Deterministic eligibility engine matches students based on verified skills, batch/graduation year, CGPA/constraints, and explicitly explains **Eligibility Gaps** (e.g., *"Missing Stage 3 verification in Window Functions"*).
- Application tracker state machine: `Discovered -> Recommended -> Saved -> Preparing -> Applied -> Shortlisted -> Selected | Rejected | Expired`.
- **No auto-submission.** Any external application action remains `APPROVAL_REQUIRED` and student-executed.

### FR-9: University Analytics & Super Admin Operations (Phase 6)
- University Portal displays readiness distribution (`Not Ready`, `Developing`, `Interview Ready`, `Placement Ready`), department/batch heatmaps, at-risk early-warning lists, and CSV exports.
- Super Admin Portal manages tenant onboarding, skill/note/question bank review workflows, opportunity verification queue, AI token/cost caps per tenant, and system health.

---

## 5. Non-Functional Requirements

| Category | Target / Constraint |
| :--- | :--- |
| **Tenant Isolation** | Zero cross-tenant read/write leakage; enforced via JWT claims + PostgreSQL RLS + automated integration tests |
| **Security & Privacy** | DPDP-aligned consent ledger, export & deletion workflows, Argon2id passwords, rate limiting, prompt-injection isolation |
| **Hardware Envelope (Dev)** | Runs locally on 8 GB RAM (7.42 GB usable), Ryzen 5 4600H, GTX 1650 (4 GB VRAM); at most 1 local Ollama model loaded at once |
| **Simulated Feature Labelling** | Any stub/mock feature (e.g., `MockProvider` output, synthetic seed stats) must render a visible **`SIMULATED`** badge in UI and docs |
| **Portability** | Plain PostgreSQL 16 + FastAPI + Next.js with zero proprietary cloud vendor lock-in |
