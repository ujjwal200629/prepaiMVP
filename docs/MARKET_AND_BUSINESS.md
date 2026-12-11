# PrepAI — Business Model, Personas, Competitors & Commercial Launch Plan

> **Merged From (Section 8):** `BUSINESS_MODEL.md`, `USER_PERSONAS.md`, `COMPETITIVE_ANALYSIS.md`, `COMMERCIAL_LAUNCH_PLAN.md`  
> **Verification Notice:** All pricing, competitor positioning, and external market claims marked `[VERIFY]` must be checked against primary vendor pages and direct customer interviews before commercial commitment.

---

## 1. Unverified Assumptions Register (Founder Decisions & Open Items)

| Assumption ID | Topic | Current State / Working Assumption | Risk if Wrong | Validation Action |
| :---: | :--- | :--- | :--- | :--- |
| **UA-01** | **Pilot Champion** | **[UNVERIFIED — NONE YET]** No confirmed TPO, HoD, or Dean champion yet. | Building without a buyer delays feedback and stalls Phase 3+ adoption. | Identify & secure 1 pilot champion before starting Phase 3. |
| **UA-02** | **University Buyer Priority** | **[UNVERIFIED — UNCONFIRMED]** Unclear whether primary buying trigger is **placement readiness outcomes** or **NAAC/NBA/NIRF accreditation reporting**. | Wrong dashboard emphasis hurts pilot conversion. | Ask first 3 TPOs/Deans; validate before Phase 6 dashboard build. |
| **UA-03** | **Daily Student Engagement** | Designed for **20–30 min/day** realistic commitment (challenging original 120 min/day assumption). | High churn if sessions feel heavy vs. YouTube + ChatGPT. | Measure median weekly active minutes in pilot weeks 1–3. |
| **UA-04** | **Willingness to Pay** | Hypothesis: low hundreds of INR per student/year (`[VERIFY]` via real pilot LOIs). | Pricing mismatch vs. Indian university procurement budgets. | Run pilot free/discounted for outcome data + pricing interviews. |
| **UA-05** | **Legal Entity** | Not yet formed; founder plans to form an **OPC or Pvt Ltd** before signing first pilot agreement / DPA. | Universities cannot sign vendor DPAs or pay an individual easily. | Incorporate before pilot signature (target during Phase 2/3). |

---

## 2. User Personas

### Persona 1: Priya — Pre-Final / Final-Year Student (Data Analyst Track)
- **Context:** B.Tech / B.Sc / BCA student at a Tier-2/3 Indian college; watches scattered YouTube tutorials and uses ChatGPT without knowing whether she is actually interview-ready.
- **Pain Points:** Doesn't know what she actually knows vs. memorized; misses internship deadlines; lacks credible portfolio proof beyond generic certificates.
- **What She Needs:** A clear 25-minute daily plan, trustworthy concise notes, real SQL practice that checks answers immediately, projects she can defend in interviews, and verified opportunities showing exact skill gaps.

### Persona 2: Prof. Sharma — Placement Officer (TPO) / Department HoD (`university_admin` / `university_staff`)
- **Context:** Manages placement readiness for batches of 60–500+ students; pressured by management for placement percentages and accreditation (NAAC/NBA/NIRF) documentation (`[VERIFY]` exact reporting formats per university).
- **Pain Points:** Attendance and video-completion percentages don't predict technical interview success; spreadsheets across Google Forms and third-party test vendors are fragmented.
- **What He Needs:** Cohort-level evidence heatmaps, early identification of at-risk students before recruiter drives arrive, and clean CSV/summary reports.

### Persona 3: Founder / Platform Operator (`super_admin`)
- **Context:** Solo builder operating on **~6 hours/week initially** with strict zero-cost development constraints and pilot hosting budget (`1,500–5,000 INR/month`) approved **only after** pilot commitment.
- **What He Needs:** Low-ops modular monolith, human review queue for notes/questions/opportunities, per-tenant AI cost guardrails, and clear audit logs.

---

## 3. Competitive Landscape (`[VERIFY]` Before Pitching)

| Category | Existing Players (`[VERIFY]`) | What They Do Well | Where PrepAI Differentiates | Risk for PrepAI |
| :--- | :--- | :--- | :--- | :--- |
| **Learning Content** | Coursera, NPTEL, YouTube, Udemy | Huge breadth of video courses | PrepAI links to curated content rather than competing on video production; adds evidence tracking | Looking like a thin link directory if notes/assessments aren't sharper |
| **Practice & Assessment** | HackerRank, LeetCode, Mettl, Wheebox, Kaggle | Large problem libraries, proctored tests | Original parameterized questions + SQL sandbox + project defence + longitudinal evidence graph | Harder to match raw question volume initially (mitigated by 1-track focus) |
| **Opportunity Feeds** | Unstop, Internshala, LinkedIn | Massive listing volume | Human-verified curated feed + **eligibility gap explanation** tied to verified skills | Small catalog size if not updated weekly; stale links kill trust fast |
| **AI Mock Interviews** | Various AI interview startups | Voice/video mock demos | Interview anchored in student's **verified evidence, failed skills, and projects** | Latency/cost on local/low-budget infrastructure |
| **Campus Placement ERP** | Superset, college ERP modules | Drive logistics, recruiter workflow | Student skill-building + competency verification *before* drives | Universities already have Superset; position PrepAI as *readiness engine* feeding placements, not ERP replacement |

**Strategic Summary:** Content curation and generic AI chat are commodities. PrepAI's defensibility order is: **(1)** longitudinal verified evidence graph -> **(2)** calibrated assessment bank -> **(3)** evidence-based university analytics -> **(4)** gap-aware opportunity matching.

---

## 4. Business Model & Unit Economics Hypotheses (`[VERIFY]`)

- **Buyer:** University / College (B2B SaaS annual per-student seat licence + optional institution minimum).
- **End User:** Enrolled students (daily engagement generates longitudinal evidence).
- **Future Option (Post-MVP):** Consent-based Recruiter Portal monetizing verified Career Passports once cohort scale exists.
- **Cost & Pricing Planning Numbers (Rough INR, ~83–90 INR/USD — `[VERIFY]`):**
  - **Build Phase (Current):** `0 INR/month` (local laptop, PostgreSQL 16, local Ollama, OSS stack).
  - **Pilot Stage (~30–100 students, after commitment):** Estimated `1,500–5,000 INR/month` for reliable small VM/managed hosting, automated Postgres backups, domain (`~800–1,500 INR/yr`), transactional email, and non-training LLM API (`~10–50 INR/active student/month` with pre-generated notes & caching).
  - **Pilot Commercial Structure:** Offer first 1–2 cohorts **free or deeply discounted** in exchange for written success metrics, pre/post benchmark data, and a formal testimonial/LOI upon hitting target criteria.

---

## 5. Commercial Launch & Risk Mitigation Plan

### Stage-Gated Go-To-Market (Aligned to 6 hrs/week Capacity)
1. **Before Phase 3 Completion (Outreach Gate):** Do not build Phase 4–6 depth without talking to **5–10 TPOs/HoDs** using Phase 1–2 interactive demos and synthetic cohort dashboards. Secure **1 pilot champion** (UA-01) and clarify **placement vs. accreditation** priority (UA-02).
2. **Pre-Pilot Legal & Compliance Gate:** Incorporate **OPC / Pvt Ltd** (UA-05), obtain legal review on DPDP Act consent & university Data Processing Agreement (DPA), and move from local/free-demo hosting to backed-up pilot hosting (`1,500–5,000 INR/mo` approved budget).
3. **3–6 Week Controlled Pilot:** Run 1 cohort (30–100 students) on Data Analyst track; baseline assessment in Week 1, guided 20–30 min daily plans in Weeks 2–5, independent post-assessment + TPO review in Week 6.
4. **Post-Pilot Conversion:** Present cohort readiness lift report to college leadership; convert LOI into annual per-student agreement before expanding tracks or adding Phase 4B voice/automated discovery.
