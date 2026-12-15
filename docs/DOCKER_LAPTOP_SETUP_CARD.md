# Setting Up on Another Windows Laptop (8 GB RAM)

> **Demo-only stack:** Runs `APP_ENV=development` locally on `127.0.0.1` HTTP for live demos (not production). Container limits stay capped (`postgres` 512M, `backend` 512M, `frontend` 512M).

## 1. One-Time Setup (Before Demo Day)
1. **Run `check-prerequisites.bat`** (double-click from repo root). Fix any `[BLOCKER]` items it reports (BIOS VT-x/AMD-V virtualization, `wsl --install`, Docker Desktop running, ports `3000`/`8000` free).
2. **Set `%USERPROFILE%\.wslconfig` to 4 GB for building images:**
   ```ini
   [wsl2]
   memory=4GB
   swap=2GB
   processors=2
   ```
   Apply in PowerShell:
   ```powershell
   wsl --shutdown
   ```
   Then start **Docker Desktop** and wait until bottom-left says **Engine running**.
3. **Close all browsers, IDEs, and unused apps**, then double-click **`build-prepai-docker.bat`**.
   - Builds sequentially (`postgres:16` pull -> `backend` -> `frontend` with Node capped at 1536 MB) to prevent parallel RAM spikes.
   - **Expected build time (first run):** ~5–10 minutes *(estimated; varies with internet speed)*. Subsequent rebuilds take ~20–60 seconds.
4. **Switch `%USERPROFILE%\.wslconfig` down to 3 GB for running the demo:**
   ```ini
   [wsl2]
   memory=3GB
   swap=1GB
   processors=2
   ```
   Run `wsl --shutdown` again and reopen **Docker Desktop**.

## 2. If the Build Is Killed (Exit Code `137` / Out of Memory)
If `build-prepai-docker.bat` stops with `[OUT OF MEMORY] ... exit code 137 / OOM`:
1. Confirm `%USERPROFILE%\.wslconfig` has `memory=4GB` and `swap=2GB`.
2. Close browsers (Chrome/Edge), VS Code, Teams, and any running local PostgreSQL services.
3. Run `wsl --shutdown`, reopen Docker Desktop cleanly, and run `build-prepai-docker.bat` again (`backend` stays cached, so it picks up cleanly).
4. Once both images build, switch `.wslconfig` back to `memory=3GB` and run `wsl --shutdown`.

## 3. Starting the Demo on Stage
1. Close background apps, leave Docker Desktop running (`3 GB` WSL2 cap), and verify free RAM (`>= 3 GB` free if possible; `check-prerequisites.bat` checks this).
2. Double-click **`start-prepai-docker.bat`**.
   - **Expected start time (pre-built images):** ~20–45 seconds *(estimated)*.
   - Check the launcher console window for the **one-session demo credentials** (student, university admin, university staff) and live `docker stats` memory usage. Keep this window open!
3. Use **only one browser window** at `http://localhost:3000` (and `/preview` if showing the student-only preview).
4. When done, close the app by double-clicking **`stop-prepai-docker.bat`** (choose `Y` only if you want to erase the Docker DB volume and demo data).

## 4. Non-Docker Emergency Fallback (`start-prepai.bat`)
Requires installing on that laptop beforehand: **Python 3.11 (64-bit)** (root `.venv` + `backend\requirements.txt`), **Node.js 22 LTS** (`npm ci && npm run build` inside `frontend\`), and **PostgreSQL 16** on port `5433` initialized with `backend\scripts\init_local_db.py` + `backend\.env`. Run `stop-prepai-docker.bat` first if switching from Docker so ports `3000`/`8000` are free.
