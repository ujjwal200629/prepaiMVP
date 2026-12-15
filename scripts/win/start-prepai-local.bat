@echo off
setlocal EnableExtensions
cd /d "%~dp0\..\.."

set "PATH=%SystemRoot%\System32\WindowsPowerShell\v1.0;%SystemRoot%\System32;%ProgramFiles%\PowerShell\7;%PATH%"
set "PS_CMD="
if exist "%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" set "PS_CMD=powershell.exe"
if not defined PS_CMD (
    where powershell.exe >nul 2>&1
    if not errorlevel 1 set "PS_CMD=powershell.exe"
)
if not defined PS_CMD (
    where pwsh.exe >nul 2>&1
    if not errorlevel 1 set "PS_CMD=pwsh.exe"
)
if not defined PS_CMD (
    echo [ERROR] PowerShell was not found.
    if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
    exit /b 1
)

title PrepAI - Non-Docker Local Fallback Launcher
echo ============================================================================
echo   PrepAI - Local Fallback Launcher (Non-Docker)
echo   Requires: Python 3.11 (.venv), Node 22, PostgreSQL 16 on port 5433.
echo ============================================================================
echo.

if not exist ".venv\Scripts\uvicorn.exe" (
    echo [ERROR] Local Python virtual environment not found at .venv\Scripts\uvicorn.exe.
    echo         Create Python 3.11 .venv and install backend\requirements.txt ^(see README Section 5^).
    if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
    exit /b 1
)
where node >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js was not found in PATH. Install Node.js 22 LTS first.
    if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
    exit /b 1
)
if not exist "backend\.env" (
    echo [ERROR] backend\.env is missing. Copy backend\.env.example to backend\.env and configure it.
    if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
    exit /b 1
)
if not exist "frontend\.next\BUILD_ID" (
    echo [ERROR] Built Next.js output not found in frontend\.next.
    echo         Run "npm run build" inside frontend\ first.
    if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
    exit /b 1
)

%PS_CMD% -NoProfile -Command "$ports=@(3000,8000); $hits=@(Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Where-Object { $ports -contains $_.LocalPort } | Select-Object LocalPort, OwningProcess -Unique); if ($hits.Count -gt 0) { $msgs=foreach($h in $hits){ $pname=(Get-Process -Id $h.OwningProcess -ErrorAction SilentlyContinue).ProcessName; 'port ' + $h.LocalPort + ' in use by PID ' + $h.OwningProcess + ' [' + $pname + ']' }; Write-Host ('[ERROR] Required port(s) already in use: ' + ($msgs -join '; ')); exit 1 }"
if errorlevel 1 (
    echo         If Docker PrepAI is running, run: run.bat stop
    if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
    exit /b 1
)

set "PG16_STATUS=MISSING"
for /f "usebackq delims=" %%S in (`%PS_CMD% -NoProfile -Command "$s=Get-Service postgresql-x64-16 -ErrorAction SilentlyContinue; if ($s) { $s.Status } else { 'MISSING' }"`) do set "PG16_STATUS=%%S"
if /I not "%PG16_STATUS%"=="Running" (
    echo [WARNING] Service postgresql-x64-16 status is "%PG16_STATUS%".
    echo           Local backend expects PostgreSQL 16 running on 127.0.0.1:5433.
)

echo [1/3] Running Alembic migrations locally...
pushd backend
..\.venv\Scripts\alembic.exe upgrade head
if errorlevel 1 (
    popd
    echo [ERROR] alembic upgrade head failed. Check backend\.env and PostgreSQL 16 on port 5433.
    if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
    exit /b 1
)
popd

echo [2/3] Launching local FastAPI backend (127.0.0.1:8000)...
start "PrepAI Backend (Local)" /D "%CD%\backend" cmd /k "..\.venv\Scripts\uvicorn.exe app.main:create_app --factory --host 127.0.0.1 --port 8000"

echo [3/3] Launching local Next.js frontend (localhost:3000)...
start "PrepAI Frontend (Local)" /D "%CD%\frontend" cmd /k "npm run start"

%PS_CMD% -NoProfile -Command "$deadline=(Get-Date).AddSeconds(45); while ((Get-Date) -lt $deadline) { try { $r1=Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8000/api/v1/health' -TimeoutSec 2; $r2=Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:3000/' -TimeoutSec 2; if ($r1.StatusCode -eq 200 -and $r2.StatusCode -eq 200) { exit 0 } } catch {}; Start-Sleep -Seconds 2 }; exit 1"
if errorlevel 1 (
    echo [WARNING] One or both local windows are still starting or encountered an error.
    echo           Check the opened Backend and Frontend windows.
) else (
    echo PrepAI local servers are ready at http://localhost:3000.
    if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" start "" "http://localhost:3000"
)

echo Close the two opened PrepAI server windows when done.
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b 0
