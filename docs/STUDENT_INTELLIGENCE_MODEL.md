# PrepAI — Student Intelligence Model

> **Covers (Section 8):** `STUDENT_INTELLIGENCE_MODEL.md`  
> **Core Principle:** Separate **claim** from **verified proof**. AI scores never promote a skill on their own.

---

## 1. The Four-Stage Competency Evidence Model

Every `(student_id, skill_id)` pair maintains an explicit competency stage:

| Stage | Code Value | Meaning | Valid Triggers / Evidence Required |
| :---: | :--- | :--- | :--- |
| **1** | `self_reported` | Student claims familiarity or selected skill during onboarding | Onboarding self-rating (`verifier_type = 'self'`) |
| **2** | `learning_completed` | Student engaged with curated resource and approved skill note | Resource completion + comprehension check (`verifier_type = 'system_rule'`) |
| **3** | `assessment_verified` | Student passed original anti-copy MCQ and/or deterministic SQL sandbox check | `attempt_answers` with deterministic pass threshold (`>= 70%` on calibrated variants) |
| **4** | `practically_demonstrated` | Student applied the skill in a milestone-verified project + passed defence review | Approved `student_projects` milestone + defence verification (`verifier_type = 'human' | 'rubric_verified'`) |

### Non-Negotiable Invariants
1. **No Stage Inflation:** Stage 1 (`self_reported`) and Stage 2 (`learning_completed`) never count toward "Interview Ready" / "Verified Eligible" opportunity gates.
2. **Evidence Chain Required:** Every row in `student_skill_evidence` must point to one or more immutable `evidence_records(source_type, source_id, verifier_type, captured_at)`.
3. **LLM Isolation Rule:** An LLM advisory project review or mentor score **cannot** directly set Stage 3 or Stage 4; it can only inform a rubric/human review or produce an **`ADVISORY`** note.

---

## 2. Confidence, Recency & Decay

- **`confidence` (`0.00` to `1.00`):** Derived deterministically from assessment accuracy, variant difficulty, attempt recency, and repeated verification.
- **Decay Rule:** Verified skills decay slowly if untested over long horizons (e.g., after `45 days` without practice or assessment, `decay_factor` reduces effective confidence slightly and queues a lightweight `5-minute` spaced-recall refresher in the Orchestrator — it does **not** erase historical `evidence_records`).

---

## 3. Data Analyst MVP Skill Graph (40–60 Skills)

Organized as a prerequisite DAG across 4 pillars (`Data Analyst` track):

1. **Spreadsheet & Analytical Foundations (~10 skills):** Data types & cleaning, formulas (`XLOOKUP`/`INDEX-MATCH`), PivotTables, data validation, descriptive statistics, KPI framing.
2. **SQL Mastery (~18 skills — Core Verified Backbone):** `SELECT`/`WHERE`/`ORDER BY`, `GROUP BY`/`HAVING`, `INNER`/`LEFT` joins, multi-table joins, `CASE` expressions, subqueries, CTEs (`WITH`), window functions (`ROW_NUMBER`, `RANK`, `LAG`/`LEAD`, running totals), date/string functions, NULL edge cases, query debugging.
3. **Python Basics for Analysis (~10 skills — Practice & Conceptual in MVP):** Python syntax & data structures, pandas DataFrames loading/filtering, groupby aggregations, missing-value handling, exploratory summaries *(verified via conceptual/output MCQs + project artefacts in MVP; server-side Python sandbox deferred)*.
4. **BI, Visualization & Business Storytelling (~10 skills):** Chart selection, dashboard layout & KPI hierarchy, funnel/cohort metrics, root-cause diagnosis, presenting insights to stakeholders.

---

## 4. Deterministic Readiness Score & Bands

Computed nightly and after every Stage 3/4 promotion, saved to `competency_snapshots`:

- **Weighted Track Score (`0–100`):**
  - Core must-have skills carry `2x` weight vs. supporting skills.
  - Stage multiplier per skill: Stage 1 = `0.10`, Stage 2 = `0.30`, Stage 3 = `0.80 * confidence`, Stage 4 = `1.00 * confidence`.
- **Readiness Bands:**
  - `0–34`: **Not Ready** (Building Foundations)
  - `35–59`: **Developing** (Partial SQL/Excel Proof)
  - `60–79`: **Interview Ready** (Strong Stage 3 Core Coverage)
  - `80–100`: **Placement Ready** (Stage 3 + Stage 4 Practical Proof)

---

## 5. Career Passport Rules

- Groups verified skills (`Stage 3` & `Stage 4`) separately from in-progress skills (`Stage 1` & `Stage 2`).
- Each verified badge renders: verification date, assessment/project type, and anonymized proof summary (never exposing sensitive quiz prompts).
- Sharing externally creates a revocable `share_token` gated behind `APPROVAL_REQUIRED` student confirmation.
