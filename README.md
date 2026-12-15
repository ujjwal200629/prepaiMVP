# PrepAI — Employability & Competency Intelligence Platform

> **Status:** Documentation & Environment Setup Complete (Pre-Phase 1 — Awaiting Founder Approval)  
> **Architecture:** Modular Monolith (`Next.js` + `FastAPI` + `PostgreSQL 16` + `pgvector`)  
> **MVP Track:** Data Analyst (`Excel`, `SQL`, `Python Basics`, `BI`) — English Only  
> **Founder Capacity:** ~6 hours/week initially

PrepAI is a B2B SaaS career development and employability intelligence platform sold to universities and used daily by students. Its core differentiator is a **4-stage competency evidence model**, **original anti-copy assessments + sandboxed SQL grading**, a **deterministic 25-minute daily orchestrator**, and **evidence-backed university analytics**.

---

## 🚀 Spoon-Fed Installation Guide

We have made running **PrepAI** incredibly easy. You do not need to install Node.js, Python, databases, or configure environment variables manually. The entire demo ecosystem boots up with one click.

### Step 1: Install Docker Desktop

Before doing anything, you need Docker installed on your computer.

1. Go to: https://www.docker.com/products/docker-desktop/
2. Download the version for your computer (Windows or Mac/Linux).
3. Run the installer and finish the setup.
4. **CRITICAL:** Open the **"Docker Desktop"** application on your computer and leave it running in the background.

*(On an 8 GB RAM Windows laptop: double-click `check-prerequisites.bat` first and set `%USERPROFILE%\.wslconfig` to `4GB` while building, then `3GB` while running — see [8 GB Laptop Setup Card](docs/DOCKER_LAPTOP_SETUP_CARD.md) and Section 5 below.)*

### Step 2: Download the Project

1. Select the **`docker/one-click`** branch on GitHub and click **Code -> Download ZIP** (and extract it), **or** run:
   ```bash
   git clone -b docker/one-click https://github.com/ujjwal200629/prepaiMVP.git
   ```
2. Open the **`prepaiMVP`** folder you just downloaded.

### Step 3: Run the Setup File

**For Windows Users:**

1. Inside the folder, find the file named `start-prepai-docker.bat` (it might just show up as `start-prepai-docker` with a gear/window icon).
2. **Double-click it.**
3. A terminal window will open. It automatically generates local secrets (`.env.docker`), builds the backend and frontend sequentially on first run, starts PostgreSQL, runs migrations, and injects synthetic demo data (~67 students across 4 departments), displaying the **one-session demo credentials** right in that window.
4. *Wait ~20–45 seconds once built* (first build takes ~5–10 minutes, or pre-build with `build-prepai-docker.bat`). The script will automatically open `http://localhost:3000` in your browser when ready (keep the terminal window open to copy the session password; double-click `stop-prepai-docker.bat` when finished).

**For Mac/Linux Users:**

1. Open your terminal and navigate to the `prepaiMVP` folder.
2. Run this command:
   ```bash
   bash start-prepai-docker.sh
   ```

> *(Demo-only configuration: runs with `APP_ENV=development` on `http://localhost:3000`. Not a production deployment.)*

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

---

## 5. One-click start (Docker)

> **Demo-Only Configuration Notice:** The Docker Compose stack runs with `APP_ENV=development` on `127.0.0.1` HTTP (`COOKIE_SECURE=false`) so the synthetic demo cohort and console OTP output work out of the box. It is **strictly for local demos** and is **not** a production deployment configuration.

See [docs/DOCKER_LAPTOP_SETUP_CARD.md](docs/DOCKER_LAPTOP_SETUP_CARD.md) for a printable one-page setup and demo-day reference card tailored for 8 GB RAM Windows laptops.

### Requirements (Docker Path)
- Windows 10/11 (64-bit) with **hardware virtualization** enabled in BIOS/UEFI (`VT-x` / `AMD-V`) and **WSL2** installed (`wsl --status`)
- **Docker Desktop** running (Linux containers mode)
- **8 GB RAM** laptop with **~4+ GB free disk space** (move Docker Desktop's disk image to another drive if `C:` is low on space)

### 8 GB Laptop `.wslconfig` Caps (4 GB While Building -> 3 GB While Running)
Docker Compose caps runtime containers (`postgres: 512m`, `backend: 512m`, `frontend: 512m`), while Next.js compilation needs extra headroom during image build. Edit `%USERPROFILE%\.wslconfig`:

1. **While building images (`memory=4GB`):**
   ```ini
   [wsl2]
   memory=4GB
   swap=2GB
   processors=2
   ```
2. **Apply any `.wslconfig` change** (in PowerShell, then reopen Docker Desktop):
   ```powershell
   wsl --shutdown
   ```
3. **After `build-prepai-docker.bat` finishes, lower `.wslconfig` for daily running (`memory=3GB`):**
   ```ini
   [wsl2]
   memory=3GB
   swap=1GB
   processors=2
   ```
   Run `wsl --shutdown` again and reopen Docker Desktop before running `start-prepai-docker.bat`.
4. *(Optional, if `C:` is nearly full)* Move Docker Desktop's disk image in **Docker Desktop -> Settings -> Resources -> Advanced -> Disk image location** (for example `D:\docker-data`) and click **Apply & restart**.

### Launchers & Timings
Double-click from the repository root:
- `check-prerequisites.bat` — Checks virtualization, WSL2, `.wslconfig`, Docker Desktop, free RAM (`< 3 GB` warning), disk space, ports (`3000`, `8000`, `5432`, `5433`), and local PostgreSQL services with plain-English fixes.
- `build-prepai-docker.bat` — Pulls `postgres:16`, then builds `backend` and `frontend` **one after another** (no parallel builds; Next.js build capped with `NODE_OPTIONS=--max-old-space-size=1536`), detects `exit code 137` / OOM kills with fix steps, and prints duration + image sizes.
- `start-prepai-docker.bat` — Checks Docker, RAM (`< 3 GB` warning), and ports (`3000`/`8000`), generates random secrets into git-ignored `.env.docker` if missing, starts containers, waits for healthchecks, seeds the synthetic demo cohort with a **one-session ephemeral password** printed only in that console window, prints live `docker stats --no-stream` memory per container, reminds you to keep only one browser window open, and opens `http://localhost:3000`.
- `status-prepai-docker.bat` — Prints container states, live memory usage (`docker stats --no-stream`), and `/api/v1/health` + `/` HTTP status.
- `stop-prepai-docker.bat` — Stops the stack (`docker compose down`) and asks explicitly (`y/N`) before deleting the `prepai_pgdata` volume and synthetic demo cohort.
- `start-prepai.bat` — Non-Docker fallback launcher.

**Expected timings on an 8 GB Windows laptop** *(unmeasured baseline ranges — verify once built on the target machine)*:
- **First build (`build-prepai-docker.bat`):** ~5–10 minutes depending on internet and CPU (sequential build avoids parallel RAM spikes).
- **Normal start (`start-prepai-docker.bat`, images pre-built):** ~20–45 seconds.

### Non-Docker Fallback Prerequisites (`start-prepai.bat`)
On a fresh Windows laptop without existing local dev tools, `start-prepai.bat` requires:
1. **Python 3.11 (64-bit):** create `.venv` at the repo root (`python -m venv .venv`) and install dependencies (`pip install -r backend\requirements.txt`).
2. **Node.js 22 LTS:** run `npm ci && npm run build` inside `frontend\`.
3. **PostgreSQL 16** running on port `5433`, initialized with least-privilege roles via `backend\scripts\init_local_db.py`, plus `backend\.env` copied from `backend\.env.example` with strong generated credentials.

### Security Boundaries in the Compose Stack
- Secrets live only in git-ignored `.env.docker` (generated randomly on first run; never baked into images or committed).
- `postgres` is **internal only** (no host port published); only `127.0.0.1:3000` and `127.0.0.1:8000` are bound locally.
- `db-init` and `migrate` run as one-shot containers; the long-running `backend` container runs as non-root `prepai_app` (`NOSUPERUSER`, `NOBYPASSRLS`) with `read_only: true`, `cap_drop: [ALL]`, `no-new-privileges`, and never receives `postgres` or `prepai_migrator` passwords.

### Switching Between Docker and Local Fallback (`start-prepai.bat`)
- Both modes bind `127.0.0.1:3000` and `127.0.0.1:8000`. Always stop one cleanly before starting the other (`stop-prepai-docker.bat` before `start-prepai.bat`, or close the two local CMD server windows before `start-prepai-docker.bat`).
- Databases never collide: Docker uses its own `postgres:16` container volume (`prepai_pgdata`), while `start-prepai.bat` uses Windows PostgreSQL 16 on `127.0.0.1:5433`. Stop unused local PostgreSQL services on an 8 GB machine when running Docker.

### Troubleshooting
- **Build killed with exit code `137` / Out of Memory:** Set `%USERPROFILE%\.wslconfig` to `memory=4GB` / `swap=2GB`, run `wsl --shutdown`, restart Docker Desktop, close browsers/IDEs, and re-run `build-prepai-docker.bat`. Lower back to `memory=3GB` afterward.
- **Port `3000` or `8000` in use:** Run `check-prerequisites.bat` or `Get-NetTCPConnection -LocalPort 3000,8000 -State Listen` in PowerShell, or stop the other launcher first.
- **Docker Desktop / WSL2 not running:** Ensure BIOS virtualization is enabled (`VT-x` / `AMD-V`), run `wsl --install` in Administrator PowerShell, reboot, start Docker Desktop until `"Engine running"`, then retry.
- **Out of memory / sluggish laptop while running:** Confirm `%USERPROFILE%\.wslconfig` uses `memory=3GB`, close extra apps/browser tabs, keep a single browser window open, and stop local Windows `postgresql` services.
- **Container unhealthy or failed to start:** Run `status-prepai-docker.bat` and inspect logs:
  ```powershell
  docker compose --env-file .env.docker logs --tail=80 backend frontend postgres migrate
  ```
- **Full reset (clean slate + new secrets):** Run `stop-prepai-docker.bat` and answer `Y` to delete the volume, then optionally delete `.env.docker` before running `start-prepai-docker.bat`.
