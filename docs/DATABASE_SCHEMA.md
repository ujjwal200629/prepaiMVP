# PrepAI — Database Schema Architecture

> **Covers (Section 8):** `DATABASE_SCHEMA.md`  
> **Engine:** PostgreSQL 16 (Phase 1 runs **without** `pgvector`; `pgvector` official upstream build deferred to Phase 2)  
> **ORM & Migrations:** SQLAlchemy 2 + Alembic (all schema changes via versioned migrations; zero manual DDL edits)

---

## 1. Dual Database Roles, Multi-Tenancy & Fail-Closed RLS

1. **Separate Migration vs. Runtime Roles:**
   - **`prepai_migrator` (Migration / Schema Owner Role):** `NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS`. Owns schema objects and runs Alembic migrations (`MIGRATION_DATABASE_URL`).
   - **`prepai_app` (Application Runtime Role):** `NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS`, **not** table owner (`DML` privileges `SELECT, INSERT, UPDATE, DELETE` + sequence `USAGE` only). Cannot run DDL (`CREATE`/`ALTER`/`DROP`), cannot bypass RLS, and must execute all runtime queries and cross-tenant tests.
2. **Tenant Scoping:** Every tenant-owned table includes `tenant_id UUID NOT NULL REFERENCES tenants(id)` with a composite leading index `(tenant_id, ...)` for query speed and isolation.
3. **Fail-Closed Row-Level Security (RLS):**
   - Enabled and forced on all tenant-owned tables (`ALTER TABLE ... ENABLE ROW LEVEL SECURITY; ALTER TABLE ... FORCE ROW LEVEL SECURITY;`).
   - Fail-closed policy (when `app.current_tenant_id` is unset, `NULL`, or empty, `NULLIF(..., '')` evaluates to `NULL` and `tenant_id = NULL` evaluates to unknown/false — returning **0 rows** and rejecting writes):
     ```sql
     CREATE POLICY tenant_isolation ON <table_name>
     FOR ALL
     USING (
       tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid
     )
     WITH CHECK (
       tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid
     );
     ```
4. **Soft Delete & Retention:** User/student-owned tables carry `deleted_at TIMESTAMPTZ NULL` and `retention_until TIMESTAMPTZ NULL` ready for Phase 6 DPDP export/deletion workflows.

---

## 2. Core Tables by Phase

### Phase 1: Foundation, Tenancy, Auth, Consent & Audit
- **Slice 1.1 (Bootstrap & RLS Proof):** `tenants` (`prepai_app` restricted to read-only `SELECT (id, slug, name, status)`), `rls_foundation_checks` (uses shared `app.db.rls.enable_tenant_rls` helper + meta-test asserting every `tenant_id` table enables and forces RLS).
- **Slice 1.2 (Core Auth, Consent & Audit):**

| Table | Key Columns | Purpose |
| :--- | :--- | :--- |
| `tenants` | `id`, `slug`, `name`, `allowed_domains`, `seat_limit`, `ai_monthly_token_limit`, `status` | University tenant registry & quotas |
| `users` | `id`, `tenant_id`, `email`, `password_hash` (Argon2id), `is_email_verified`, `deleted_at`, `retention_until` | Core identity (unique `(tenant_id, email)`) |
| `memberships` | `user_id`, `tenant_id`, `role` (`student`, `university_admin`, `university_staff`, `super_admin`) | RBAC enforcement |
| `refresh_sessions` | `id`, `user_id`, `tenant_id`, `token_hash`, `expires_at`, `revoked_at` | Rotatable HTTP-only cookie session store |
| `email_otps` | `id`, `user_id`, `tenant_id`, `purpose`, `otp_hash`, `attempts`, `expires_at`, `consumed_at` | DB-backed email OTP verification |
| `consent_records` | `id`, `tenant_id`, `user_id`, `purpose`, `granted`, `policy_version`, `recorded_at` | Immutable DPDP consent history |
| `student_profiles` | `user_id`, `tenant_id`, `department`, `batch_year`, `target_track`, `daily_minutes_budget`, `deleted_at` | Student goal & cohort metadata |
| `audit_logs` | `id`, `tenant_id`, `actor_id`, `actor_role`, `action`, `target_type`, `target_id`, `metadata` | Immutable security & governance trail |

*(Note: `events` outbox and `jobs` queue tables are deferred to Phase 2 unless explicitly required later in Phase 1.)*

### Phase 2: Skill Graph, Evidence, Planner, Notes & Embeddings
| Table | Key Columns | Purpose |
| :--- | :--- | :--- |
| `skills` | `id`, `track`, `slug`, `name`, `domain`, `difficulty`, `estimated_mins` | Global curated skill taxonomy (40–60 skills) |
| `skill_prerequisites` | `skill_id`, `prerequisite_skill_id`, `strength` (`must_have`, `recommended`) | DAG prerequisite edges |
| `resources` & `resource_skills` | `id`, `title`, `url`, `source_type`, `external_id`, `duration_mins`, `verified_by` | Curated external learning links + metadata |
| `notes` | `id`, `skill_id`, `version`, `content_md`, `review_status` (`draft`, `approved`), `reviewed_by` | Pre-generated, human-reviewed 1-page notes |
| `student_skill_evidence` | `id`, `tenant_id`, `student_id`, `skill_id`, `stage` (1..4), `confidence`, `last_assessed_at` | Current per-student per-skill state |
| `evidence_records` | `id`, `tenant_id`, `student_id`, `skill_id`, `stage`, `source_type`, `source_id`, `verifier_type` | Immutable proof chain (no standalone AI score) |
| `competency_snapshots` | `id`, `tenant_id`, `student_id`, `readiness_score`, `readiness_band`, `captured_at` | Longitudinal time-series for pre/post lift |
| `roadmaps` & `plan_items` | `id`, `tenant_id`, `student_id`, `plan_date`, `item_type`, `ref_id`, `priority_score`, `status` | Daily deterministic 25-min prioritized tasks |
| `embeddings` | `id`, `tenant_id` (NULL for global approved notes), `source_type`, `source_id`, `chunk_text`, `embedding vector(384)`, `tsv tsvector` | Hybrid `pgvector` + Postgres FTS retrieval |
| `agent_runs` & `approvals` | `run_id`, `tenant_id`, `workflow`, `autonomy_level`, `inputs`, `outputs`, `token_cost`, `approval_status` | Agent observability & `APPROVAL_REQUIRED` gate |
| `content_flags` | `id`, `tenant_id`, `student_id`, `target_type`, `target_id`, `reason`, `status` | Student-reported errors for admin QA |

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
