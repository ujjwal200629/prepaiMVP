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
- **Slice 1.3b+:** `invites`, `consent_records.policy_text_sha256`, `student_profiles` (deferred outbox `events` & `jobs` in Phase 2 unless required).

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
