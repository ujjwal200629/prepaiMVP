@echo off
setlocal EnableExtensions
cd /d "%~dp0"

title PrepAI - Non-Docker Local Fallback Launcher
echo ============================================================================
echo   PrepAI - Local Fallback Launcher (Non-Docker)
echo   Uses local PostgreSQL 16 (port 5433), root .venv, and built Next.js app.
echo ============================================================================
echo.

if not exist ".venv\Scripts\uvicorn.exe" (
    echo [ERROR] Local Python virtual environment not found at .venv\Scripts\uvicorn.exe.
    pause
    exit /b 1
)
if not exist "frontend\.next\BUILD_ID" (
    echo [ERROR] Built Next.js output not found in frontend\.next.
    echo         Run "npm run build" inside d:\prepaiMVP\frontend first.
    pause
    exit /b 1
)

set "PORT_CONFLICT="
for /f "usebackq delims=" %%P in (`powershell -NoProfile -Command "$ports=@(3000,8000); $hits=Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Where-Object { $ports -contains $_.LocalPort } | Select-Object LocalPort, OwningProcess -Unique; if ($hits) { $msgs=foreach($h in $hits){ $pname=(Get-Process -Id $h.OwningProcess -ErrorAction SilentlyContinue).ProcessName; 'port ' + $h.LocalPort + ' in use by PID ' + $h.OwningProcess + ' (' + $pname + ')' }; $msgs -join '; ' }"`) do set "PORT_CONFLICT=%%P"
if defined PORT_CONFLICT (
    echo [ERROR] Required port^(s^) already in use: %PORT_CONFLICT%
    echo         If Docker PrepAI is running, run stop-prepai-docker.bat first.
    pause
    exit /b 1
)

for /f "usebackq delims=" %%S in (`powershell -NoProfile -Command "$s=Get-Service postgresql-x64-16 -ErrorAction SilentlyContinue; if ($s) { $s.Status } else { 'MISSING' }"`) do set "PG16_STATUS=%%S"
if /I not "%PG16_STATUS%"=="Running" (
    echo [WARNING] Service postgresql-x64-16 status is "%PG16_STATUS%".
    echo           Local backend requires PostgreSQL 16 running on 127.0.0.1:5433.
)

echo [1/3] Running Alembic migrations locally...
pushd backend
..\.venv\Scripts\alembic.exe upgrade head
if errorlevel 1 (
    popd
    echo [ERROR] alembic upgrade head failed. Check backend\.env and PostgreSQL 16 on port 5433.
    pause
    exit /b 1
)
popd

echo [2/3] Launching local FastAPI backend (127.0.0.1:8000)...
start "PrepAI Backend (Local)" /D "%~dp0backend" cmd /k "..\.venv\Scripts\uvicorn.exe app.main:create_app --factory --host 127.0.0.1 --port 8000"

echo [3/3] Launching local Next.js frontend (localhost:3000)...
start "PrepAI Frontend (Local)" /D "%~dp0frontend" cmd /k "npm run start"

powershell -NoProfile -Command "$deadline=(Get-Date).AddSeconds(45); while ((Get-Date) -lt $deadline) { try { $r1=Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8000/api/v1/health' -TimeoutSec 2; $r2=Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:3000/' -TimeoutSec 2; if ($r1.StatusCode -eq 200 -and $r2.StatusCode -eq 200) { exit 0 } } catch {}; Start-Sleep -Seconds 2 }; exit 1"
if errorlevel 1 (
    echo [WARNING] One or both local windows are still starting or encountered an error.
    echo           Check the opened Backend and Frontend windows.
) else (
    echo PrepAI local servers are ready at http://localhost:3000.
    start "" "http://localhost:3000"
)

echo Close the two opened PrepAI server windows when done.
pause
exit /b 0
