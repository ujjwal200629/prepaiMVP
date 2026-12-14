# PrepAI — Early Feedback Interview Guide & Capture Template

> **Goal:** Validate real user pain points and test reactions to the Phase 2 demo **before** committing to Phase 3 (SQL sandbox vs. project workspace vs. pilot hardening). Run `20–30 minute` conversations: ask about past behavior first, then walk through the `10-minute` demo ([DEMO_SCRIPT.md](./DEMO_SCRIPT.md)).

---

## Interview Ground Rules
- Ask about **what they actually did in the last 30 days**, not whether PrepAI sounds "cool".
- Show the live `demo-cohort-uni` walkthrough **after** Q1–Q2 so their baseline workflow answers aren't anchored by our UI.
- Clearly frame everything shown as **`DRAFT`** content and **Phase 2 MVP** (never pitch unbuilt Phase 3–6 features as finished).

---

## Track 1: Placement Officer / TPO / HoD / Dean (`20–25 min`)

1. **Current Reality:** Think back to your last placement season or semester prep review — how did you identify which students were genuinely ready for Data Analyst / entry-level analytics roles versus just holding certificates?
2. **Existing Tools & Gaps:** Which tools are already on campus (Excel sheets, Superset, Moodle/LMS, Mettl/Wheebox, Google Forms), and where does your current tracking fail or create manual work for your staff?
3. **Privacy-Preserving Aggregates vs. Individual Names:** Looking at `/university/dashboard` (group summaries only, minimum cohort `n >= 5` + complementary privacy suppression, `PROVISIONAL` diagnostic bands, Stage 2 short checks excluded from "verified" numbers):
   - *Does group-level cohort visibility help you decide batch interventions, or would your team refuse a tool unless you can inspect individual student test scores?*
4. **Accreditation & Outcomes:** When approving software purchases or pilots, what carries more weight with management — live placement-conversion readiness, or NAAC / NBA / NIRF evidence reports?
5. **Cohort Setup Fit:** In `/university/invites` and `/university/dashboard`, admins create Department & Batch lists and send institutional-domain invites (`Option A`) or assign registered emails without browsing a student directory (`Option B`). How does that match how your T&P cell onboards a 60–100 student batch?
6. **Pilot Gate:** If we ran a **free, time-boxed 3–4 week pilot** with 30–60 final/pre-final-year Data Analyst track students once our content review & DPDP compliance checklist is complete, what would need to be true for you to sponsor it (and who signs off)?

---

## Track 2: Student (`15–20 min`)

1. **Last Study Week:** Tell me about the last time you prepared for a Data Analyst test or internship — which websites/tools did you open (YouTube, ChatGPT, Kaggle, LeetCode, Coursera), and what made you stop or feel stuck?
2. **Honest Time Budget:** On `/student/goal`, the default daily budget is `25 minutes` (`15–60 min` slider) with at most `4` recommended items per day. On a busy college week, how many minutes do you *actually* spend per day on prep?
3. **Baseline Diagnostic Experience:** Look at `/student/diagnostic` (no timer, automatic save/resume across reloads, privacy notice upfront, `"Report a problem"` button). Does `24` baseline questions feel too long, right-sized, or too short?
4. **Clarity of `PROVISIONAL` & Stage 2 Check:** Look at `/student/diagnostic/results/...` and `/student/roadmap`:
   - *Is the difference between `"Diagnostic estimate (Provisional)"`, `"Learning completed (passed a short check)"`, and `"Assessment verified (Available in a later phase)"` clear in plain English?*
   - *If a `2-of-2` short check locks for 24 hours after 3 failed attempts, does that encourage reviewing resources or make you quit the app?*
5. **Consent Trust:** When you first sign in on `/student/consent` (`core_analytics` required vs. `tenant_visibility` optional), is anything confusing or worrying about how your data is handled?

---

## Track 3: Working Data Analyst (`20–30 min`)

1. **Real Junior Analyst Bar:** Think about the last junior Data Analyst / BI intern you interviewed or worked with — what **3 specific skills** separated someone who could do the job on Day 1 from someone who only watched tutorials?
2. **Reviewing the Skill Tree (`48` skills across Spreadsheets, SQL, Python basics, BI):**
   - Look through Section 1 of [review/DATA_ANALYST_CONTENT_REVIEW_PACK.md](../review/DATA_ANALYST_CONTENT_REVIEW_PACK.md). Which skills look unnecessary for entry-level roles, and what crucial Day-1 skills (e.g., messy CSV edge cases, join grain checks, business metric definitions) are missing?
3. **Diagnostic & Check Quality Check:** Sample `5–10` items from Section 2 (`24` diagnostic items) and Section 3 (`96` check items):
   - *Are any wrong options obviously silly so a beginner can guess without understanding?*
   - *Are any questions ambiguous, textbook-trivia heavy, or SQL-dialect awkward?*
4. **Beyond MCQs — Phase 3 Priority:** Given our next build choices are **(a)** Pilot security/compliance hardening, **(b)** Sandboxed SQL assessment runner (Stage 3), or **(c)** Guided monthly project workspace with milestones & rubric (Stage 4), which proof signal matters most when you screen a fresher candidate?

---

## 4. Answer Recording Template (Copy Per Interview)

```markdown
### Interview Record — [Role: TPO / Student / Working Analyst]
- **Date:** YYYY-MM-DD
- **Interviewee Code / Role:** `[e.g., TPO-01, Autonomous Engineering College]` *(do not store real PII in git if unconsented)*
- **Track:** Data Analyst (Phase 2 Demo v0)

#### 1. Context Before Seeing PrepAI
- Current workflow & tools used last 30 days:
- Biggest concrete frustration or blind spot mentioned:

#### 2. Reactions to Specific Product Decisions
- **University `n<5` + group-only analytics (TPO only):** `[ ] Helpful as-is  [ ] Needs individual view (dealbreaker?)  [ ] Unclear` — Notes:
- **Student 15–60m daily cap & max 4 plan items:** Notes:
- **Provisional diagnostic vs. 2-of-2 Stage 2 check + 24h cooldown:** Notes:
- **Content quality / missing skills (Analyst/Student):** Specific item slugs flagged:

#### 3. Top 3 Surprises / Friction Moments Observed During Demo
1.
2.
3.

#### 4. Key Verbatim Quotes (No Paraphrasing)
- "..."
- "..."

#### 5. Verdict & Next Decision Impact
- **Must-fix before pilot / next slice:**
- **Would sponsor / use weekly / review next build?** `[ ] Yes (concrete next step)  [ ] Maybe  [ ] No`
- **Signal for Phase 3 choice:** `( ) Hardening  ( ) SQL Sandbox  ( ) Project Workspace`
```
