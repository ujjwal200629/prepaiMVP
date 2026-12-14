# PrepAI — Database Schema Architecture

> **Covers (Section 8):** `DATABASE_SCHEMA.md`  
> **Engine:** PostgreSQL 16 (Phase 1 runs **without** `pgvector`; `pgvector` official upstream build deferred to Phase 2)  
> **ORM & Migrations:** SQLAlchemy 2 + Alembic (all schema changes via versioned migrations; zero manual DDL edits)

---

## 1. Three-Role Database Separation, Multi-Tenancy & Fail-Closed RLS

1. **Separate Migration, Runtime, and Read-Only Platform Roles (All `NOSUPERUSER NOBYPASSRLS`):**
   - **`prepai_migrator` (Migration / Schema Owner Role):** `NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS`. Owns schema objects, runs Alembic migrations (`MIGRATION_DATABASE_URL`), and runs the initial `super_admin` bootstrap script (`scripts/bootstrap_super_admin.py`).
   - **`prepai_app` (Tenant Runtime Role):** `NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS`, **not** table owner. Used for all standard student/university API requests.
     - `tenants`: zero direct `SELECT` (no tenant enumeration); exact-slug active login lookup runs via narrow `SECURITY DEFINER` function `public.lookup_active_tenant_by_slug(p_slug)` returning `(id, is_platform)`.
     - `users` & `memberships`: RLS `WITH CHECK` enforces `public.is_university_tenant(tenant_id)` and `role <> 'super_admin'`, blocking normal users from the reserved platform tenant (`slug = 'prepai-platform'`, `is_platform = true`) and blocking `super_admin` escalation. Trigger `enforce_platform_tenant_membership_rules` also enforces `is_platform=true <-> role='super_admin'` across all roles.
     - `audit_logs` & `consent_records`: append-only (`SELECT, INSERT` only — no `UPDATE` or `DELETE`).
   - **`prepai_platform` (Read-Only Cross-Tenant Platform Role):** `NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS`, **not** table owner, separate connection pool (`PLATFORM_DATABASE_URL`).
     - Granted `SELECT` only on `tenants`, `memberships`, `consent_records`, column-level `SELECT` on `users` (**excluding `password_hash`**), and `SELECT, INSERT` only on `audit_logs`.
     - Used exclusively inside `enter_platform_admin_context`, which validates active `super_admin` membership in Python, sets transaction-local `app.current_tenant_id = target_tenant_id`, and atomically writes an `audit_logs` entry carrying that **target `tenant_id`**.
2. **Tenant Scoping:** Every tenant-owned table includes `tenant_id UUID NOT NULL REFERENCES tenants(id)` with a composite leading index `(tenant_id, ...)` for query speed and isolation.
3. **Fail-Closed Row-Level Security (RLS):**
   - Enabled and forced on all tenant-owned tables (`ENABLE ROW LEVEL SECURITY; ALTER TABLE ... FORCE ROW LEVEL SECURITY;`).
   - Scoped policies for `prepai_app`, `prepai_platform` (read-only `SELECT` + `audit_logs` `INSERT`), and `prepai_migrator` all evaluate `tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid`. When `app.current_tenant_id` is unset or empty, RLS **fails closed** (returns 0 rows / rejects writes).
   - **No GUC bypass for `prepai_app`:** `TO prepai_app` policies never inspect platform admin GUCs; forging `app.platform_admin_*` GUCs on a `prepai_app` connection is physically ignored by PostgreSQL.
4. **Soft Delete & Retention:** User/student-owned tables carry `deleted_at TIMESTAMPTZ NULL` and `retention_until TIMESTAMPTZ NULL` ready for Phase 6 DPDP export/deletion workflows.

---

## 2. Core Tables by Phase

### Phase 1: Foundation, Tenancy, Auth, Consent & Audit
- **Slice 1.1 (Bootstrap & RLS Proof):** `tenants` (`prepai_app` restricted to read-only `SELECT (id, slug, name, status)`), `rls_foundation_checks` (uses shared `app.db.rls` helpers + meta-test asserting every `tenant_id` table enables and forces RLS).
- **Slice 1.2 (Core Auth Schema, Roles & Append-Only Audit/Consent):**
  - `users` (`id`, `tenant_id`, `email`, `full_name`, `password_hash` checked `LIKE '$argon2id$%'`, `is_email_verified`, `deleted_at`, `retention_until`, `created_at`; per-tenant case-insensitive unique index `(tenant_id, lower(email)) WHERE deleted_at IS NULL`).
  - `memberships` (single source of truth for RBAC: `id`, `tenant_id`, `user_id`, `role`, `is_active`, `deleted_at`, `created_at`; `prepai_app` blocked from `role = 'super_admin'`).
  - `consent_records` (append-only `SELECT, INSERT` for `prepai_app`; withdrawals recorded as new rows with `granted = false`).
  - `audit_logs` (append-only `SELECT, INSERT` for `prepai_app` and `prepai_platform`; platform reads log `tenant_id = target_tenant_id` so tenants can view platform access).
- **Slice 1.3a (Sessions, OTPs & Domain Policy):**
  - `tenants.allowed_domains` (`TEXT[]`, verified via narrow `SECURITY DEFINER` `public.check_tenant_signup_domain(p_slug, p_domain)`).
  - `refresh_sessions` (`id`, `tenant_id`, `user_id`, `family_id`, `parent_session_id`, `replaced_by_session_id`, `token_hash`, `expires_at`, `revoked_at`, `revoked_reason`; refresh cookie carries `{tenant_id_hex}.{opaque_secret}` so `/refresh` resolves `tenant_id` directly under normal `prepai_app` RLS).
  - `email_otps` (`id`, `tenant_id`, `user_id`, `purpose`, `key_id`, `otp_hash`, `attempts`, `max_attempts`, `expires_at`, `consumed_at`).
- **Slice 1.3b+:** `invites` (`department_id`, `batch_id` nullable with composite same-tenant FKs `fk_invites_tenant_dept`/`fk_invites_tenant_batch`, `ck_invites_cohort_student_only`, `revoked_at`; `0010` + `0011` add `SECURITY DEFINER` `public.get_tenant_allowed_domains(uuid)` and `public.is_synthetic_demo_tenant(uuid)` owned by `prepai_migrator` with `REVOKE PUBLIC` / `GRANT prepai_app`), `tenants.is_synthetic_demo`, `consent_records.policy_text_sha256`, `student_profiles`.

### Phase 2 (Thin Slice — Implemented via `0006_phase2_learning_core` & `0007_phase2_checks_approvals`): Skill Graph, Diagnostic, Separate Stage 2 Check Bank, Approvals, Planner & Controlled Taxonomy
- **Global Curated Catalog (`SELECT`-only for `prepai_app` & `prepai_platform`, writable only by `prepai_migrator`; hash-locked approval & auto-revert):**
  - `skills`, `questions`, `skill_check_items` (`96` separate Stage 2 comprehension checks, `2` per skill — never shared with `questions`), and `curated_resources` (`28` links) all start as `DRAFT` and carry `content_sha256`, `approved_by`, `approved_at`, `approved_content_sha256`.
  - PostgreSQL `CHECK` constraints forbid `status = 'APPROVED'` unless reviewer name, approval date, and matching 64-char SHA-256 hash exist (`prepai_migrator`-only CLI `scripts/approve_content.py`). `BEFORE INSERT OR UPDATE` triggers + `AFTER` edge/tag triggers automatically revert any modified `APPROVED` item back to `DRAFT` and log to `content_approval_events`.
  - `skill_prerequisites` (`ck_skill_prereq_not_self` + `prevent_skill_prerequisite_cycle` DAG trigger) & `question_skills`.
- **Tenant-Scoped Learning & Controlled Analytics (all carry `tenant_id` with `enable_scoped_tenant_rls`):**
  - `tenant_departments` & `tenant_batches` (admin-controlled taxonomy replacing free-text cohort labels; composite unique keys `(tenant_id, id)` prevent cross-tenant FK assignment).
  - `student_profiles` (`id`, `tenant_id`, `user_id`, `target_track`, `daily_minutes_budget` `15..60`, `department_id`, `batch_id` via composite tenant FKs, `goal_confirmed_at`, `deleted_at`).
  - `diagnostic_attempts` (`id`, `tenant_id`, `student_id`, `track`, `status` [`in_progress` | `submitted`], `question_order_json` [persisted shuffled options], `draft_answers_json`, `current_question_index`, `overall_score_pct`, `pillar_scores_json`, `content_mode`, `started_at`, `last_saved_at`, `submitted_at`), `attempt_answers` (immutable submitted answers), & `question_problem_reports` (append-only `0008` + `0009_phase2_check_reports` table with RLS, `INSERT`/`SELECT`-only for `prepai_app`, exactly one target `question_id` OR `check_item_id`, unique per `(tenant_id, student_id, attempt_id, question_id)` and `(tenant_id, student_id, check_item_id)`, `char_length(short_note) <= 280`, unmodified DB storage with HTML escaping strictly at output/export).
  - `skill_check_attempts` (append-only `SELECT, INSERT` per student/skill recording attempts against `skill_check_items` using server clock only to enforce `learning_check_max_attempts = 3`, `learning_check_required_items = 2`, and `learning_check_retry_cooldown_minutes = 1440` [24h]).
  - `student_pillar_diagnostics` (append-only provisional pillar snapshots with `items_tested`, `items_correct`, `score_pct`, `provisional_band`).
  - `student_skill_evidence` (`stage` `NULL` or Stage 1..4, `stage2_method` [`check_passed` | `other`], `confidence` `NULL` when untested, separate `diagnostic_signal` / `diagnostic_score_pct` / `diagnostic_scope`, DB constraints `ck_sse_baseline_never_stages_2_to_4`, `ck_sse_no_empty_untested_row`, `ck_sse_stage2_requires_method`) & `evidence_records` (immutable proof chain also carrying `stage2_method`).
  - `daily_plans` (`id`, `tenant_id`, `student_id`, `plan_date`, `budget_mins`, `total_planned_mins`, `status`, `content_mode`) & `daily_plan_items` (`item_order BETWEEN 1 AND 4`, `skill_id`, `resource_id`, `item_type`, `estimated_mins`, `priority_score`, `reason_text`, `completed_at`).

*Deferred from Thin Phase 2 to Phase 2B:* `notes`, `embeddings` (`pgvector` + FTS), `competency_snapshots`, `agent_runs`, `approvals`, `events`/`jobs` outbox, and `content_flags`.

### Phase 3: Assessments, SQL Sandbox, Projects & Career Passport
| Table | Key Columns | Purpose |
| :--- | :--- | :--- |
| `questions` & `question_variants` | `id`, `skill_id`, `q_type` (`mcq`, `sql`), `prompt_template`, `params_schema`, `sandbox_dataset_id`, `reference_sql` | Original parameterized bank + anti-copy variants |
| `assessment_attempts` & `attempt_answers` | `id`, `tenant_id`, `student_id`, `variant_id`, `submitted_answer`, `exec_result_hash`, `is_correct`, `score` | Timed assessment attempts & deterministic grading |
| `project_templates` & `project_milestones` | `id`, `track`, `title`, `rubric_json`, `milestone_order`, `required_skills` | Structured monthly project definitions |
| `student_projects` & `project_reviews` | `id`, `tenant_id`, `student_id`, `template_id`, `repo_url`, `milestone_status`, `advisory_feedback`, `verified_by` | Submissions, read-only GitHub link, defence Q&A |
| `career_passports` | `id`, `tenant_id`, `student_id`, `share_token_hash`, `is_active`, `consented_sections`, `expires_at` | Student-controlled public passport sharing |

### Phase 4 & 5: Interviews & Opportunities
| Table | Key Columns | Purpose |
| :--- | :--- | :--- |
| `interview_sessions`, `interview_turns`, `interview_reports` | `session_id`, `tenant_id`, `mode` (`text`, `voice`), `recording_retention_until`, `transcript_edited`, `six_dim_scores` | Turn-based interviews + retention auto-purge |
| `opportunities`, `opportunity_eligibility`, `opportunity_verifications` | `id`, `title`, `org_name`, `source_url`, `verification_status`, `verified_by`, `verified_at`, `deadline_at` | Central curated verified opportunity catalog |
| `opportunity_matches` & `applications` | `id`, `tenant_id`, `student_id`, `opportunity_id`, `match_score`, `missing_skills`, `status`, `applied_at` | Explained gaps & application tracker state machine |
