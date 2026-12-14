# PrepAI — Employability & Competency Intelligence Platform

> **Status:** Documentation & Environment Setup Complete (Pre-Phase 1 — Awaiting Founder Approval)  
> **Architecture:** Modular Monolith (`Next.js` + `FastAPI` + `PostgreSQL 16` + `pgvector`)  
> **MVP Track:** Data Analyst (`Excel`, `SQL`, `Python Basics`, `BI`) — English Only  
> **Founder Capacity:** ~6 hours/week initially

PrepAI is a B2B SaaS career development and employability intelligence platform sold to universities and used daily by students. Its core differentiator is a **4-stage competency evidence model**, **original anti-copy assessments + sandboxed SQL grading**, a **deterministic 25-minute daily orchestrator**, and **evidence-backed university analytics**.

---

## 1. Confirmed Decisions & Unverified Assumptions

| Item | Confirmed Decision / Status |
| :--- | :--- |
| **Authentication** | **Option A:** FastAPI JWT + HTTP-only refresh cookies + Argon2id (`pwdlib[argon2]`) + DB-backed Email OTP |
| **MVP Career Track** | **Data Analyst** (`Excel`, `SQL`, `Python basics`, `BI`), ~40–60 skills |
| **Language** | English only for MVP |
| **Python Grading** | Deferred (`SQL` + `MCQ` + structured milestone/project review for pilot; browser Pyodide optional for unverified practice only) |
| **Pilot Hosting Budget** | `1,500–5,000 INR/month` approved **only after** a signed pilot commitment |
| **Legal Entity** | Not yet formed; founder plans to incorporate an **OPC / Pvt Ltd** before signing first pilot agreement / DPA |
| **Weekly Hours** | **6 hours/week initially** (roadmap calibrated accordingly) |
| **Pilot Champion** | **[UNVERIFIED ASSUMPTION — NONE YET]** Must be secured before Phase 3 completion |
| **University Priority** | **[UNVERIFIED ASSUMPTION — UNCONFIRMED]** Placement readiness outcomes vs. NAAC/NBA/NIRF accreditation reporting |

---

## 2. Streamlined Documentation Map (31 Section 8 Docs -> 14 Docs)

To prevent documentation drift for a solo founder while keeping core technical specifications isolated, the 31 documents listed in Section 8 are organized into **14 files**:

| Streamlined Document | Merged / Covered Original Section 8 Documents | Link |
| :--- | :--- | :--- |
| **Root Overview & Index** | `README.md` | [README.md](./README.md) |
| **Product & PRD** | `PRODUCT_VISION.md`, `PRODUCT_REQUIREMENTS_DOCUMENT.md`, `MVP_SCOPE.md`, `FEATURE_SPECIFICATIONS.md` | [docs/PRODUCT_AND_PRD.md](./docs/PRODUCT_AND_PRD.md) |
| **Market & Business** | `BUSINESS_MODEL.md`, `USER_PERSONAS.md`, `COMPETITIVE_ANALYSIS.md`, `COMMERCIAL_LAUNCH_PLAN.md` | [docs/MARKET_AND_BUSINESS.md](./docs/MARKET_AND_BUSINESS.md) |
| **UI/UX & Design System** | `DESIGN_SYSTEM.md`, `INFORMATION_ARCHITECTURE.md`, `USER_FLOWS.md`, `SCREEN_INVENTORY.md`, `RESPONSIVE_DESIGN.md` | [docs/UI_UX_AND_DESIGN_SYSTEM.md](./docs/UI_UX_AND_DESIGN_SYSTEM.md) |
| **Portal Specifications** | `STUDENT_PORTAL_SPECIFICATION.md`, `UNIVERSITY_PORTAL_SPECIFICATION.md`, `SUPER_ADMIN_PORTAL_SPECIFICATION.md` | [docs/PORTAL_SPECIFICATIONS.md](./docs/PORTAL_SPECIFICATIONS.md) |
| **System Architecture** | `SYSTEM_ARCHITECTURE.md`, `OPPORTUNITY_DISCOVERY_ARCHITECTURE.md` | [docs/SYSTEM_ARCHITECTURE.md](./docs/SYSTEM_ARCHITECTURE.md) |
| **API Specification** | `API_SPECIFICATION.md` | [docs/API_SPECIFICATION.md](./docs/API_SPECIFICATION.md) |
| **Database Schema** | `DATABASE_SCHEMA.md` | [docs/DATABASE_SCHEMA.md](./docs/DATABASE_SCHEMA.md) |
| **Security & Privacy** | `SECURITY_AND_PRIVACY.md`, `AUTHENTICATION_AND_AUTHORIZATION.md` | [docs/SECURITY_AND_PRIVACY.md](./docs/SECURITY_AND_PRIVACY.md) |
| **AI & Agent Architecture** | `AI_AND_AGENT_ARCHITECTURE.md` | [docs/AI_AND_AGENT_ARCHITECTURE.md](./docs/AI_AND_AGENT_ARCHITECTURE.md) |
| **Student Intelligence Model** | `STUDENT_INTELLIGENCE_MODEL.md` | [docs/STUDENT_INTELLIGENCE_MODEL.md](./docs/STUDENT_INTELLIGENCE_MODEL.md) |
| **External Integrations** | `EXTERNAL_INTEGRATIONS.md` | [docs/EXTERNAL_INTEGRATIONS.md](./docs/EXTERNAL_INTEGRATIONS.md) |
| **Roadmap & Backlog** | `DEVELOPMENT_ROADMAP.md`, `IMPLEMENTATION_BACKLOG.md` | [docs/ROADMAP_AND_BACKLOG.md](./docs/ROADMAP_AND_BACKLOG.md) |
| **Operations & Testing** | `TESTING_STRATEGY.md`, `DEPLOYMENT_ARCHITECTURE.md`, `MONITORING_AND_MAINTENANCE.md` | [docs/OPERATIONS_AND_TESTING.md](./docs/OPERATIONS_AND_TESTING.md) |
| **Pilot Readiness Checklist** | Added pre-pilot gate checklist (blocking vs optional items) | [docs/PILOT_READINESS_CHECKLIST.md](./docs/PILOT_READINESS_CHECKLIST.md) |
| **Demo Script & Feedback Guide** | 10-minute grounded walkthrough + TPO/student/analyst interview templates | [docs/DEMO_SCRIPT.md](./docs/DEMO_SCRIPT.md) · [docs/FEEDBACK_QUESTIONS.md](./docs/FEEDBACK_QUESTIONS.md) |

---

## 3. Local Environment & Setup Steps (Windows 11, D: Drive Constrained)

### Machine Baseline Observed
- **OS / CPU / RAM:** Windows 11 Pro (`10.0.26300`), AMD Ryzen 5 4600H (6C/12T), **7.42 GB usable RAM**, **NVIDIA GeForce GTX 1650 (4 GB VRAM)**
- **Storage:** `C:` had `11.91 GB` free; `D:` had `269.77 GB` free
- **PostgreSQL Port:** **PostgreSQL 16.14 runs on port `5433`** (PostgreSQL 18.4 runs on port `5432` until disabled). All PrepAI dev/test DB URLs point to `127.0.0.1:5433`.
- **Runtimes:** Node `v24.15.0`, npm `11.12.1`, Python `3.11.9` (used for `.venv`), Git `2.53.0`, Docker Desktop stopped/off

### Steps Completed (Non-Admin, User Scope)
1. **Git Initialization:** `git init -b main` in `d:\prepaiMVP` + `.gitignore` covering `node_modules/`, `.venv/`, `.env`, model weights, data dumps, and recordings.
2. **Cache & Model Relocation to `D:`:**
   - Created `D:\caches\{pip,npm,huggingface,torch,uv,downloads,ms-playwright}`, `D:\ollama-models`, `D:\Ollama`.
   - Set User env vars / test settings: `OLLAMA_MODELS=D:\ollama-models`, `PIP_CACHE_DIR=D:\caches\pip`, `npm_config_cache=D:\caches\npm`, `PLAYWRIGHT_BROWSERS_PATH=D:\caches\ms-playwright`, `HF_HOME=D:\caches\huggingface`, `TORCH_HOME=D:\caches\torch`, `UV_CACHE_DIR=D:\caches\uv`, and configured `npm config set cache D:\caches\npm`.
3. **PostgreSQL 16 `PATH`:** Added `C:\Program Files\PostgreSQL\16\bin` to User `PATH`.
4. **Python 3.11.9 Virtualenv:** Created `d:\prepaiMVP\.venv` using Python `3.11.9`.
5. **Ollama (`v0.40.21`, MIT License):** Installer downloaded & SHA256-verified (`613C3D713A2B2E40A24782A96A36748260E147C847D7BE2D38A1666752DB5CD2`), installed to `D:\Ollama` with `OLLAMA_MODELS=D:\ollama-models`.
6. **PostgreSQL Ports & `pgvector` Policy:**
   - **Port Check:** PostgreSQL `16.14` runs on port **`5433`**, while PostgreSQL `18.4` currently runs on port **`5432`**.
   - **`pgvector` Deferred to Phase 2:** Unsigned community `pgvector` DLL is **not** installed. PostgreSQL 16 stays without `pgvector` during Phase 1. In **Phase 2**, we will check `C:` disk space first and compile the official upstream `https://github.com/pgvector/pgvector` (`PostgreSQL License`, already cloned to `D:\caches\pgvector`) via Option B.

### Decisions Log (Source of Truth)
| Date | Decision | Details |
| :--- | :--- | :--- |
| 2026-12-12 | Auth Choice | Confirmed Option A: FastAPI JWT + HTTP-only refresh cookies + Argon2id (`pwdlib[argon2]`) + DB Email OTP |
| 2026-12-12 | MVP Track & Scope | Data Analyst (`Excel`, `SQL`, `Python basics`, `BI`), English only, Python grading deferred |
| 2026-12-12 | Documentation Structure | Streamlined 31 Section 8 docs -> 14 docs (`README.md` + 13 in `docs/`) |
| 2026-12-12 | Local Drive & Runtime Layout | Python 3.11.9 `.venv`, PostgreSQL 16 (port `5433`), PG 18 disabled, Ollama + caches on `D:` |
| 2026-12-12 | Capacity & Legal | `6 hours/week` initial roadmap; OPC/Pvt Ltd before first pilot agreement; pilot budget post-commitment |
| 2026-12-12 | `pgvector` Deferral | Do not install unsigned community DLL; defer `pgvector` to Phase 2 using official Option B source build after checking `C:` space |
| 2026-12-12 | Dual DB Roles & Fail-Closed RLS | Separate `prepai_migrator` (owner), `prepai_app` (tenant DML), and `prepai_platform` (read-only cross-tenant role), all `NOSUPERUSER NOBYPASSRLS`; `memberships` single source of truth; append-only `audit_logs` & `consent_records` |
| 2026-12-12 | Phase 1 Security & Scope Trim | Add CSRF protection, strict CORS, `SameSite` cookies, login rate limiting; defer DPDP export/delete endpoints to Phase 6 (keep schema columns) & defer outbox/worker out of Slice 1.1 |
| 2026-12-12 | Low-RAM Execution Rule | Machine has ~7.42 GB usable RAM; never run Next.js dev, Postgres, Ollama, and heavy test suites simultaneously |

### Remaining Step Requiring Administrator PowerShell
Run this in an **elevated (Run as Administrator) PowerShell** to free RAM by stopping/disabling unused PostgreSQL 18:

```powershell
Stop-Service postgresql-x64-18
Set-Service postgresql-x64-18 -StartupType Disabled
```

*(Note: Do **not** copy any unsigned community `pgvector` DLL into PostgreSQL 16; `pgvector` installation is deferred to Phase 2.)*

---

## 4. Running Locally & Current Status

- **Canonical Backend Migrate + Start Command:**
  ```powershell
  Set-Location d:\prepaiMVP\backend
  d:\prepaiMVP\.venv\Scripts\alembic.exe upgrade head
  d:\prepaiMVP\.venv\Scripts\uvicorn.exe app.main:create_app --factory --host 127.0.0.1 --port 8000
  ```
  *(Note: `app.main:app` is also exported as a module-level instance of `create_app()`, so `app.main:app` also starts the same app, while `app.main:create_app --factory` is the canonical factory form.)*
- **Canonical Frontend Start Command (built):**
  ```powershell
  Set-Location d:\prepaiMVP\frontend
  npm run build; npm run start
  ```

Phase 1 Slices 1.1–1.4 and Thin Phase 2 Steps A–D (plus cohort invites & exact-email assignment) are implemented locally against PostgreSQL 16 (port `5433`). Wait for review before Phase 3.
