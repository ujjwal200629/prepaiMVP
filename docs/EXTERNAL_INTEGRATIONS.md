# PrepAI — External Integrations, Licences & Cost Verification

> **Covers (Section 8):** `EXTERNAL_INTEGRATIONS.md`  
> **Rule:** Every claim regarding pricing, free-tier quotas, commercial-use rules, or licences is marked **`[VERIFY]`** and must be re-checked on the vendor's official page before relying on it in production or a student pilot.

---

## 1. Core Application Stack (Zero-Cost OSS)

| Component | Tool / Library | Licence (`[VERIFY]`) | Commercial SaaS Use | Source & Notes |
| :--- | :--- | :--- | :--- | :--- |
| Frontend | Next.js, React, TypeScript, Tailwind CSS, `shadcn/ui` | MIT `[VERIFY]` | Permitted | [nextjs.org](https://nextjs.org), [ui.shadcn.com](https://ui.shadcn.com) — avoid heavy dev tooling on 8 GB RAM |
| Backend | Python 3.11.9, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic | PSF / MIT `[VERIFY]` | Permitted | [fastapi.tiangolo.com](https://fastapi.tiangolo.com), [sqlalchemy.org](https://www.sqlalchemy.org) — modular monolith |
| Auth / Crypto | `pwdlib[argon2]`, `argon2-cffi`, `PyJWT` | MIT `[VERIFY]` | Permitted | [github.com/frankie567/pwdlib](https://github.com/frankie567/pwdlib), [pyjwt.readthedocs.io](https://pyjwt.readthedocs.io) — replaces unmaintained `passlib` |
| Database | PostgreSQL 16.14 | PostgreSQL License `[VERIFY]` | Permitted | [postgresql.org/about/licence](https://www.postgresql.org/about/licence/) — native Windows PG 16 service |
| Vector Search | `pgvector` (`v1.0.0`) | PostgreSQL License `[VERIFY]` | Deferred to Phase 2 | Official source: [github.com/pgvector/pgvector](https://github.com/pgvector/pgvector). **Deferred to Phase 2** (unsigned community DLL will **not** be installed; Phase 2 will check `C:` disk space first and build official upstream source via Option B) |
| Job Queue / Cron | PostgreSQL `SKIP LOCKED` + `APScheduler` | MIT `[VERIFY]` | Permitted | [apscheduler.readthedocs.io](https://apscheduler.readthedocs.io) — replaces Redis + Celery |
| SQL Sandbox | DuckDB / SQLite | MIT / Public Domain `[VERIFY]` | Permitted | [duckdb.org](https://duckdb.org), [sqlite.org/copyright.html](https://www.sqlite.org/copyright.html) — subprocess-isolated, read-only |
| Python Practice (Opt.) | Pyodide (browser WebAssembly) | MPL 2.0 `[VERIFY]` | Permitted (weak copyleft on modified MPL files) | [pyodide.org](https://pyodide.org) — unverified practice only |
| Testing | `pytest`, `Vitest`, `Playwright` | MIT / Apache 2.0 `[VERIFY]` | Permitted | [pytest.org](https://docs.pytest.org), [vitest.dev](https://vitest.dev), [playwright.dev](https://playwright.dev) |

---

## 2. Local AI, Embeddings & Voice Stack

| Component | Candidate | Licence (`[VERIFY]`) | Source & Risks |
| :--- | :--- | :--- | :--- |
| Local LLM Runtime | Ollama (`v0.40.21`) | MIT `[VERIFY]` | [ollama.com](https://ollama.com), [github.com/ollama/ollama](https://github.com/ollama/ollama) — installed to `D:\Ollama` (`OLLAMA_MODELS=D:\ollama-models`) |
| Local 3B–4B Models | **Phi-4-mini (3.8B)** / **Qwen3-4B** | MIT (`Phi-4-mini`) / Apache 2.0 (`Qwen3-4B`) `[VERIFY]` | [huggingface.co/microsoft/Phi-4-mini-instruct](https://huggingface.co/microsoft/Phi-4-mini-instruct), [qwenlm.github.io](https://qwenlm.github.io) — prefer over `Qwen2.5-3B-Instruct` (Qwen Research License) and `Llama 3.2` (custom community licence) `[VERIFY]` |
| Embeddings | `BAAI/bge-small-en-v1.5` or `all-MiniLM-L6-v2` | MIT / Apache 2.0 `[VERIFY]` | [huggingface.co/BAAI/bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5) — `< 1 GB` RAM; cache under `D:\caches\huggingface` |
| Speech-to-Text (Ph 4B) | `faster-whisper` (`base` / `small`) | MIT `[VERIFY]` | [github.com/SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper) — turn-based inference |
| Text-to-Speech (Ph 4B) | `Kokoro` TTS (`82M`) | Apache 2.0 `[VERIFY]` | [huggingface.co/hexgrad/Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) — preferred over `Piper` (`GPL-3.0`, per-voice licences vary `[VERIFY]`) |

---

## 3. External APIs, Hosting, Email & Third-Party Free Tiers

| Service | Tier / Quota (`[VERIFY]`) | Commercial Use Allowed? | Source & Restrictions |
| :--- | :--- | :--- | :--- |
| **Cloudflare Pages** | Free (`500 builds/mo`, `20,000 files/project`, unlimited static bandwidth) `[VERIFY]` | **Yes** `[VERIFY]` | [developers.cloudflare.com/pages](https://developers.cloudflare.com/pages/) — no uptime SLA on free tier |
| **Vercel Hobby** | Free `[VERIFY]` | **NO — Strictly Non-Commercial** `[VERIFY]` | [vercel.com/docs/limits](https://vercel.com/docs/limits) — **Do NOT use for PrepAI SaaS**; Pro plan starts `$20/mo/seat` `[VERIFY]` |
| **Netlify Free** | Free tier with monthly credit/bandwidth limits `[VERIFY]` | Yes with limits `[VERIFY]` | [netlify.com/pricing](https://www.netlify.com/pricing/) — verify credit/function limits before choosing |
| **Oracle Cloud Always Free ARM** | **2 OCPUs + 12 GB RAM** Ampere A1 (`[VERIFY]` cut from 4 OCPU / 24 GB) | Yes `[VERIFY]` | [oracle.com/cloud/free](https://www.oracle.com/cloud/free/) — card required; idle instances can be reclaimed; capacity constraints |
| **Render / Neon / Supabase Free** | Free demo tiers `[VERIFY]` | Demo only; **unsuitable for real student pilot** | [render.com/pricing](https://render.com/pricing), [neon.tech/pricing](https://neon.tech/pricing), [supabase.com/pricing](https://supabase.com/pricing) — auto-pause/sleep, no automated backups |
| **Brevo / Resend (Email OTP)** | Brevo ~`300/day`; Resend ~`100/day`, `3,000/mo` `[VERIFY]` | Yes `[VERIFY]` | [brevo.com/pricing](https://www.brevo.com/pricing/), [resend.com/pricing](https://resend.com/pricing) — requires verified domain (`~800–1,500 INR/yr` `[VERIFY]`) |
| **GitHub REST/GraphQL API** | Free (`~5,000 req/hr` authenticated) `[VERIFY]` | Yes within API ToS `[VERIFY]` | [docs.github.com/rest](https://docs.github.com/en/rest) — read-only public repo check in Phase 3 |
| **YouTube Data API v3** | `~10,000 units/day` (search `~100 units`) `[VERIFY]` | Subject to YouTube API ToS `[VERIFY]` | [developers.google.com/youtube/v3](https://developers.google.com/youtube/v3) — store IDs + PrepAI metadata only; never scrape transcripts |
| **LeetCode / HackerRank / LinkedIn** | No general free public APIs `[VERIFY]` | N/A | **Link out only; never scrape** |
| **Free Hosted LLM Tiers** | Rate-limited free tiers (Gemini/Groq/OpenRouter) `[VERIFY]` | Often restricted / may log or train on prompts `[VERIFY]` | **Synthetic dev tests ONLY** — never send real student PII |

---

## 4. Machine Environment Setup Log (Executed vs. Pending Admin)

### Completed (User-Scope, Non-Admin, `D:` Drive Preserved)
1. Created directories on `D:`: `D:\caches\pip`, `D:\caches\npm`, `D:\caches\huggingface`, `D:\caches\torch`, `D:\caches\uv`, `D:\caches\downloads`, `D:\ollama-models`, `D:\Ollama`.
2. Configured persistent User environment variables (`OLLAMA_MODELS=D:\ollama-models`, `PIP_CACHE_DIR=D:\caches\pip`, `npm_config_cache=D:\caches\npm`, `HF_HOME=D:\caches\huggingface`, `TORCH_HOME=D:\caches\torch`, `UV_CACHE_DIR=D:\caches\uv`) + `npm config set cache D:\caches\npm`.
3. Added `C:\Program Files\PostgreSQL\16\bin` and `D:\Ollama` to User `PATH`.
4. Initialized Git repository (`main`) + `.gitignore` in `d:\prepaiMVP` and created `d:\prepaiMVP\.venv` (Python `3.11.9`).
5. Downloaded & SHA256-verified `OllamaSetup.exe` (`v0.40.21`), installed to `D:\Ollama` (`client version is 0.40.21`), and removed installer archive.
6. Checked `pgvector`: cloned official `pgvector/pgvector` `v1.0.0` (PostgreSQL License) to `D:\caches\pgvector`. Per founder decision, the unsigned community DLL will **not** be installed; PostgreSQL 16 (port `5433`) runs without `pgvector` in Phase 1, and official upstream build (Option B) is deferred to Phase 2 after checking `C:` disk space.

### Pending Elevated (Administrator) Step
Run `Stop-Service postgresql-x64-18; Set-Service postgresql-x64-18 -StartupType Disabled` in an Administrator PowerShell to stop/disable unused PostgreSQL 18 (port `5432`) and free RAM.
