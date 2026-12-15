# PrepAI Concept Preview — Cleanup & Removal Instructions

This branch (`preview/investor-demo`) contains a **temporary, disposable frontend-only Concept Preview** built strictly for the investor demo under `/preview`.

Nothing in the backend, PostgreSQL schema, migrations, authentication, or real Phase 1–2 student/university workflows was modified.

## How to Discard Completely After the Meeting

Run the following commands from `d:\prepaiMVP`:

```powershell
Set-Location d:\prepaiMVP

# 1. Switch back to the untouched main branch
git checkout main

# 2. Delete the temporary investor demo branch permanently
git branch -D preview/investor-demo

# 3. Verify working tree is clean and main matches your prior commit
git status
git log -3 --oneline
```

Expected result:
- `git status` shows `nothing to commit, working tree clean` on `main`.
- Top commit on `main` remains unchanged (`a46857e docs(demo): add live-demo checklist and data location section`).
- All `/preview` routes (`frontend/src/app/preview/**`), helper modules (`frontend/src/preview/**`), `PREVIEW_CLEANUP.md`, and the home page link on `frontend/src/app/page.tsx` are completely gone from `main`.
