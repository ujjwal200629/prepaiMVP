# PrepAI — Student Intelligence Model

> **Covers (Section 8):** `STUDENT_INTELLIGENCE_MODEL.md`  
> **Core Principle:** Separate **claim** from **verified proof**. AI scores never promote a skill on their own.

---

## 1. The Four-Stage Competency Evidence Model

Every `(student_id, skill_id)` pair begins unassessed (**Stage `0` / `not_tested`**) and maintains an explicit competency stage once verified:

| Stage | Code Value | Meaning | Valid Triggers / Evidence Required |
| :---: | :--- | :--- | :--- |
| **0** | `NULL` (`not_tested`) | Skill has no verified evidence yet (**no row** or `stage IS NULL`; `confidence IS NULL`) | Default state before diagnostic or when fewer than 3 directly tested items exist; never backfilled as `self_reported` |
| **1** | `self_reported` | Optional explicit student self-rating during onboarding | Explicit onboarding self-rating (`verifier_type = 'self'`) |
| **2** | `learning_completed` | Student engaged with curated resource and passed a short 2-item comprehension check (**low confidence `0.35`; NOT verified**) | Passing **both (`2 of 2`)** distinct items for the skill from `skill_check_items` via `GET .../check-item` + `POST .../complete-learning` within the active `3`-fail window (single session or across refreshes; loading never consumes attempts; `3` failed attempts trigger a configurable `24h` cooldown resetting partial progress and directing the student to curated skill resources; diagnostic questions strictly rejected; UI label **`passed a short check`**; `stage2_method` recorded as `'check_passed'` vs `'other'`). *Content backlog requires expanding each skill's bank to 6–8 check items before real student use.* |
| **3** | `assessment_verified` | Student passed original anti-copy MCQ and/or deterministic SQL sandbox check | `attempt_answers` in Phase 3 calibrated assessment (`verifier_type = 'system_rule'`) |
| **4** | `practically_demonstrated` | Student applied the skill in a milestone-verified project + passed defence review | Approved `student_projects` milestone + defence verification (`verifier_type = 'human' | 'rubric_verified'`) |

### Separate Provisional Diagnostic Signals (Unproctored Baseline)
- **Diagnostic vs. Evidence Separation:** Unproctored baseline diagnostics never set `stage` to Stages 2–4 (enforced by PostgreSQL constraint `ck_sse_baseline_never_stages_2_to_4`) and never fabricate a `confidence` value or `'self_reported'` fallback.
- **Scoring Granularity Threshold (`>= 3` Items):**
  - Diagnostics score and band each **pillar** (`student_pillar_diagnostics`: `needs_foundation` `< 40%`, `developing` `40–74.99%`, `strong_baseline` `>= 75%` when `items_tested >= 3`, else `insufficient_items`).
  - Individual skills receive a provisional `diagnostic_signal` (`needs_foundation`, `developing`, `strong`, `diagnostic_scope = 'skill_min3'`) **only** when `>= 3` diagnostic items directly test that skill; otherwise `student_skill_evidence` records `stage IS NULL` / `'not_tested'` (or leaves higher existing stages intact).
  - Retakes are limited to **1 submitted baseline per 14 days**, preserve attempt history, support in-progress save/resume, and **never downgrade** an already higher competency stage.

### Non-Negotiable Invariants
1. **No Stage Inflation:** Stage 0 (`not_tested`), Stage 1 (`self_reported`), and Stage 2 (`learning_completed`) never count toward "Interview Ready" / "Verified Eligible" opportunity gates.
2. **Evidence Chain Required:** Every `student_skill_evidence` update appends an immutable `evidence_records(source_type, source_id, verifier_type, captured_at)` record; `ck_sse_no_empty_untested_row` forbids storing empty untested rows (`stage IS NULL AND diagnostic_signal IS NULL`).
3. **LLM Isolation Rule:** An LLM advisory project review or mentor score **cannot** directly set Stage 3 or Stage 4; it can only inform a rubric/human review or produce an **`ADVISORY`** note.

---

## 2. Confidence, Recency & Decay

- **`confidence` (`NULL` until earned, else `0.00` to `1.00`):** `NULL` for untested skills (`not_tested`); derived deterministically from comprehension check / calibrated assessment accuracy, variant difficulty, and attempt recency once Stage `>= 2`.
- **Decay Rule:** Verified skills decay slowly if untested over long horizons (planned Phase 3+: after `45 days` without practice or assessment, `decay_factor` reduces effective confidence slightly and queues a spaced-recall refresher in the Orchestrator — it does **not** erase historical `evidence_records`).

---

## 3. Data Analyst MVP Skill Graph (48 Seeded `DRAFT` Skills)

Organized as a PostgreSQL + Python-validated prerequisite DAG across 4 pillars (`Data Analyst` track, all seeded `DRAFT` pending founder PR review):

1. **Spreadsheets (`spreadsheets`, 10 skills):** Data types, `TRIM`/text cleaning, `COUNTIFS`/`SUMIFS`, `IF`/`IFS`, `XLOOKUP`, data validation, PivotTables, descriptive stats, KPI framing, workbook QA.
2. **SQL Mastery (`sql`, 18 skills):** `SELECT`/`WHERE`, `ORDER BY`/`LIMIT`, `NULL`/`COALESCE`, aggregates, `GROUP BY`/`HAVING`, `CASE WHEN`, `INNER JOIN`, `LEFT JOIN` & anti-joins, multi-table joins, date/string functions, subqueries, CTEs (`WITH`), window functions (`ROW_NUMBER`, `RANK`/`DENSE_RANK`, `LAG`/`LEAD`, running totals), query debugging, schema grain checks.
3. **Python & pandas Basics (`python_basics`, 10 skills):** Python variables & control flow, core collections (`list`/`dict`), functions, pandas DataFrame inspection, `loc`/`iloc`/boolean filtering, missing-value handling, `groupby` aggregations, `merge`/joins, date/string cleaning, tidy CSV export *(conceptual & output verification in MVP; server-side Python sandbox deferred)*.
4. **BI & Storytelling (`bi_storytelling`, 10 skills):** Chart selection, distribution/outlier inspection, KPI hierarchy, dashboard clarity, funnel/cohort metrics, variance analysis, root-cause diagnosis, executive narrative, metric definitions, dashboard QA.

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
