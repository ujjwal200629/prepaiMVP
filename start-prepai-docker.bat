@echo off
setlocal EnableExtensions
cd /d "%~dp0"

title PrepAI - One-Click Docker Demo Launcher
echo ============================================================================
echo   PrepAI - Local Demo Launcher (Docker)
echo   NOTE: Demo configuration only (APP_ENV=development). Not for production.
echo ============================================================================
echo.

where docker >nul 2>&1
if errorlevel 1 goto :err_no_docker

docker info >nul 2>&1
if errorlevel 1 goto :err_docker_stopped

for /f "usebackq delims=" %%T in (`powershell -NoProfile -Command "[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()"`) do set "LAUNCH_START=%%T"

echo [1/6] Checking system memory and local services...
for /f "usebackq delims=" %%M in (`powershell -NoProfile -Command "$os=Get-CimInstance Win32_OperatingSystem; [math]::Round($os.FreePhysicalMemory / 1024)"`) do set "FREE_RAM_MB=%%M"
echo       Free physical RAM: %FREE_RAM_MB% MB
if defined FREE_RAM_MB (
    if %FREE_RAM_MB% LSS 2048 (
        echo [WARNING] Free RAM is below 2048 MB - %FREE_RAM_MB% MB available.
        echo           Close unused apps if startup is slow, and verify %%USERPROFILE%%\.wslconfig caps memory=3GB.
    )
)

set "RUNNING_PG="
for /f "usebackq delims=" %%S in (`powershell -NoProfile -Command "$svcs=Get-Service postgresql-x64-* -ErrorAction SilentlyContinue | Where-Object { $_.Status -eq 'Running' }; if ($svcs) { ($svcs.Name -join ', ') }"`) do set "RUNNING_PG=%%S"
if defined RUNNING_PG (
    echo [INFO] Local Windows PostgreSQL service^(s^) running: %RUNNING_PG%
    echo        Docker PostgreSQL stays isolated on internal container network port 5432,
    echo        so databases will not clash, though stopping unused local services frees RAM.
)

set "STACK_ALREADY_UP=0"
for /f "usebackq delims=" %%C in (`powershell -NoProfile -Command "$names=@(docker ps --filter 'label=com.docker.compose.project=prepai-demo' --filter 'status=running' --format '{{.Names}}' 2>$null); if (($names | Where-Object { $_ -like '*backend*' }) -and ($names | Where-Object { $_ -like '*frontend*' })) { '1' } else { '0' }"`) do set "STACK_ALREADY_UP=%%C"

if "%STACK_ALREADY_UP%"=="1" (
    echo [INFO] PrepAI Docker stack is already running.
    goto :ensure_env
)

echo [2/6] Checking ports 3000 and 8000...
set "PORT_CONFLICT="
for /f "usebackq delims=" %%P in (`powershell -NoProfile -Command "$ports=@(3000,8000); $hits=Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Where-Object { $ports -contains $_.LocalPort } | Select-Object LocalPort, OwningProcess -Unique; if ($hits) { $msgs=foreach($h in $hits){ $pname=(Get-Process -Id $h.OwningProcess -ErrorAction SilentlyContinue).ProcessName; 'port ' + $h.LocalPort + ' in use by PID ' + $h.OwningProcess + ' (' + $pname + ')' }; $msgs -join '; ' }"`) do set "PORT_CONFLICT=%%P"
if defined PORT_CONFLICT goto :err_port_in_use
goto :ensure_env_msg

:err_port_in_use
echo [ERROR] Cannot start PrepAI because required port^(s^) are already occupied:
echo         %PORT_CONFLICT%
echo         If you started the non-Docker fallback launcher, close its windows first,
echo         or stop the conflicting process before retrying.
echo.
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b 1

:ensure_env_msg
echo [3/6] Preparing local Docker secrets (.env.docker)...

:ensure_env
if not exist ".env.docker" (
    powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; function Hex([int]$bytes){ $b=New-Object byte[] $bytes; [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b); -join ($b | ForEach-Object { $_.ToString('x2') }) }; $lines=@('# Auto-generated local Docker demo secrets (never commit)','POSTGRES_PASSWORD='+(Hex 24),'PREPAI_MIGRATOR_PASSWORD='+(Hex 24),'PREPAI_APP_PASSWORD='+(Hex 24),'PREPAI_PLATFORM_PASSWORD='+(Hex 24),'JWT_SECRET_KEY='+(Hex 32),'OTP_HMAC_SECRET='+(Hex 32)); [System.IO.File]::WriteAllLines((Join-Path (Get-Location) '.env.docker'), $lines, (New-Object System.Text.UTF8Encoding($false)))"
    if errorlevel 1 goto :err_env_gen
    echo       Generated fresh .env.docker ^(git-ignored; secrets kept off console^).
) else (
    echo       Using existing .env.docker.
)

if "%STACK_ALREADY_UP%"=="1" goto :wait_health

set "NEED_BUILD=0"
docker image inspect prepai-backend:demo >nul 2>&1
if errorlevel 1 set "NEED_BUILD=1"
docker image inspect prepai-frontend:demo >nul 2>&1
if errorlevel 1 set "NEED_BUILD=1"

if "%NEED_BUILD%"=="1" (
    echo [4/6] First-time Docker image build ^(pre-build anytime with build-prepai-docker.bat^)...
    docker compose --env-file .env.docker build
    if errorlevel 1 goto :err_compose_fail
) else (
    echo [4/6] Pre-built images found; skipping build.
)

echo [5/6] Starting containers ^(Postgres, DB Init, Migrate, Backend, Frontend^)...
docker compose --env-file .env.docker up -d --no-build
if errorlevel 1 goto :err_compose_fail

:wait_health
echo [6/6] Waiting for PrepAI services to pass healthchecks (timeout 90s)...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $deadline=(Get-Date).AddSeconds(90); while ((Get-Date) -lt $deadline) { try { $r1=Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8000/api/v1/health' -TimeoutSec 3; $r2=Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:3000/' -TimeoutSec 3; if ($r1.StatusCode -eq 200 -and $r2.StatusCode -eq 200) { exit 0 } } catch {}; Start-Sleep -Seconds 2 }; Write-Error 'Timed out waiting for PrepAI healthchecks.'; exit 1"
if errorlevel 1 goto :err_health_timeout

if "%STACK_ALREADY_UP%"=="1" (
    docker compose --env-file .env.docker run --rm --no-deps --entrypoint python migrate scripts/docker_seed_demo.py --seed-demo --if-missing
) else (
    docker compose --env-file .env.docker run --rm --no-deps --entrypoint python migrate scripts/docker_seed_demo.py --seed-demo
)
if errorlevel 1 goto :err_seed_fail

for /f "usebackq delims=" %%T in (`powershell -NoProfile -Command "[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()"`) do set "LAUNCH_END=%%T"
set /a LAUNCH_ELAPSED=LAUNCH_END - LAUNCH_START

echo PrepAI is ready at http://localhost:3000 (started in %LAUNCH_ELAPSED%s).
echo Keep this window open if you need to copy the one-session demo password above.
echo Run stop-prepai-docker.bat when finished.
echo.

if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" (
    start "" "http://localhost:3000"
    pause
)
exit /b 0

:err_no_docker
echo [ERROR] Docker CLI is not installed or not on PATH.
echo         Install Docker Desktop for Windows with WSL2 enabled, then retry.
echo.
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b 1

:err_docker_stopped
echo [ERROR] Docker Desktop is not running.
echo         Please launch Docker Desktop, wait until its status says "Engine running",
echo         and double-click start-prepai-docker.bat again.
echo.
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b 1

:err_env_gen
echo [ERROR] Failed to generate .env.docker.
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b 1

:err_compose_fail
echo [ERROR] Failed to build or start PrepAI containers.
echo         Inspect logs with: docker compose --env-file .env.docker logs --tail=80
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b 1

:err_health_timeout
echo [ERROR] Containers started, but healthchecks did not pass within 90 seconds.
docker compose --env-file .env.docker ps
echo.
echo Inspect logs with: docker compose --env-file .env.docker logs --tail=80 backend frontend postgres
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b 1

:err_seed_fail
echo [ERROR] Demo cohort seed failed. Check migrate logs:
echo         docker compose --env-file .env.docker logs --tail=50 migrate postgres
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b 1
