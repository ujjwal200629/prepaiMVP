# PrepAI — AI & Agent Architecture

> **Covers (Section 8):** `AI_AND_AGENT_ARCHITECTURE.md`  
> **Hardware Constraint:** Local dev on 7.42 GB usable RAM, Ryzen 5 4600H, **NVIDIA GeForce GTX 1650 (4 GB VRAM)**. Run **at most 1 local model at a time**.

---

## 1. Core Design Principle: One Framework, Six Workflows

PrepAI does **NOT** build six independent agent backends or agent-to-agent chat loops.
- **One shared agent execution framework** executes six bounded workflows.
- Workflows read from and write to the **Student Intelligence Layer** and the **`events` outbox table** using structured Pydantic schemas — **never via free-form agent chat**.
- **Deterministic code runs first** for scheduling, gap math, SQL grading, MCQ grading, readiness scoring, eligibility matching, and reminders. LLMs are reserved for summarization, draft note/question authoring, grounded explanation, advisory project feedback, and conversational interview/mentor turns.

---

## 2. The Six Workflows

| Workflow | Mode | Phase | Deterministic vs. LLM Split |
| :--- | :--- | :---: | :--- |
| **1. Content Intelligence** | Offline / Admin Batch | 2 | Curated links & metadata managed by humans; LLM summarizes descriptions for review |
| **2. Knowledge Synthesis** | Offline / Admin Batch + Grounded QA | 2 | Offline LLM drafts 1-page skill notes -> human review -> cached DB serve; Mentor retrieves student DB + approved notes via `pgvector` + FTS |
| **3. Practice & Assessment** | Deterministic Core + Offline Variant Draft | 3 | LLM helps author variant distractors/prompts offline (human-reviewed); **SQL & MCQ grading are 100% deterministic** |
| **4. Opportunity Intelligence** | Deterministic Matching (+ Optional Draft Feed Ph 5B) | 5 | Rules engine matches verified opportunities & computes gaps; human verification strictly mandatory |
| **5. Project Intelligence** | Advisory Review + Defence Gen | 3 | Milestones & rubrics deterministic; LLM generates tailored defence Qs & **advisory-only** feedback |
| **6. Interview Engine** | Conversational (Text Ph 4A -> Voice Ph 4B) | 4 | Turn-based grounded questioning over student evidence; structured 6-dim report; no accent scoring |

---

## 3. Deterministic Orchestrator & Autonomy Governance

### Orchestrator Execution Loop
1. Worker consumes `events` row (`assessment_submitted`, `resource_completed`, `deadline_near`, `milestone_submitted`, `inactivity_72h`).
2. **Deterministic Priority Scorer** ranks candidate skills/tasks for the student's `daily_minutes_budget` (default `25 mins`):
   - `priority = gap_severity * prerequisite_unlock_count * opportunity_deadline_weight * decay_urgency`
3. Persists `plan_items` for Today's Plan.
4. Optionally invokes `LLMProvider.generate(task_type="explain", ...)` to write a 1–2 sentence student explanation (skipped or templated when budget/model unavailable).
5. Enforces per-tenant monthly token/call budget; degrades gracefully to deterministic template copy when capped.
6. Writes `agent_runs` (inputs, sources, outputs, provider, tokens, latency, status) and `audit_logs`.

### Autonomy Tiers (Enforced in Code via `approvals` Table)
| Level | Allowed Actions | Enforcement |
| :--- | :--- | :--- |
| **AUTOMATIC** | Research indexing, offline note drafts (to `draft` status only), recommendations, skill-gap math, read-only explanations | Logged in `agent_runs` |
| **CONTROLLED** | Daily schedule reprioritization, difficulty adjustment within limits, provisional Stage 2 updates | Reversible, logged in `audit_logs` + `events` |
| **APPROVAL REQUIRED** | Submitting external applications (never auto-done), sending external emails beyond OTP/configured alerts, publishing/modifying public GitHub repos, sharing Career Passport externally, changing identity details, consequential eligibility overrides | Creates `approvals(status='pending')`; execution blocked until explicit user/admin approval |

---

## 4. Model Abstraction (`LLMProvider`) & Local Hardware Plan

```python
class LLMProvider(Protocol):
    async def complete(
        self,
        *,
        task_type: Literal["explain", "generate", "grade", "summarise", "interview"],
        system_prompt: str,
        user_prompt: str,
        response_schema: type[BaseModel] | None = None,
        max_tokens: int = 512,
    ) -> LLMResult: ...
```

### Providers
1. **`MockProvider` (Default in CI & automated tests):** Deterministic fast fixture responses; outputs tagged `SIMULATED` in dev/demo UI if surfaced to users.
2. **`OllamaProvider` (Local dev & offline batch generation):** Calls local Ollama (`http://localhost:11434`, models stored in `D:\ollama-models`).
   - **Recommended Model Candidates (`[VERIFY]` exact model card terms):**
     - **`Phi-4-mini` (3.8B, MIT License)** or **`Qwen3-4B` (Apache 2.0)** in 4-bit quantization (~2.2–2.8 GB). *Note:* `Qwen2.5-3B-Instruct` uses the custom Qwen Research License, so **Phi-4-mini (MIT)** or **Qwen3-4B (Apache 2.0)** is safer commercially (`[VERIFY]` exact Ollama tags/VRAM fit).
   - **GTX 1650 (4 GB VRAM) Advantage:** A 4-bit 3.8B–4B model fits largely in the 4 GB GPU VRAM, freeing system RAM (`7.42 GB`) for Postgres + FastAPI + Next.js, provided `num_ctx` stays modest (`4096`) and **only 1 model is loaded at a time**.
3. **`HostedProvider` (Stubbed & Disabled Until Approved):** Adapter interface ready for future non-training commercial API (Phase 6 / paid pilot only after founder approval and DPDP safeguards).

### Embeddings & Voice (Local)
- **Embeddings:** `BAAI/bge-small-en-v1.5` (MIT, 384 dims) or `sentence-transformers/all-MiniLM-L6-v2` (Apache 2.0) (`[VERIFY]` before pinning), cached in `D:\caches\huggingface`, stored in `pgvector` alongside PostgreSQL `tsvector` FTS.
- **Voice (Phase 4B only):** Turn-based pipeline: browser push-to-talk audio -> `faster-whisper` (`base`/`small`, MIT) -> **student transcript review/edit** -> LLM text response -> `Kokoro` TTS (`Apache 2.0`, `[VERIFY]` exact voice weights) or Web Speech API fallback. No streaming voice loop.
