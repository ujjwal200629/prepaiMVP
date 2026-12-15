@echo off
setlocal EnableExtensions
cd /d "%~dp0"

set "PATH=%SystemRoot%\System32\WindowsPowerShell\v1.0;%SystemRoot%\SysWOW64\WindowsPowerShell\v1.0;%SystemRoot%\System32;%ProgramFiles%\Docker\Docker\resources\bin;%ProgramFiles%\PowerShell\7;%LocalAppData%\Microsoft\WindowsApps;%PATH%"

set "PS_CMD="
if exist "%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" set "PS_CMD=powershell.exe"
if not defined PS_CMD if exist "%SystemRoot%\SysWOW64\WindowsPowerShell\v1.0\powershell.exe" set "PS_CMD=powershell.exe"
if not defined PS_CMD (
    where powershell.exe >nul 2>&1
    if not errorlevel 1 set "PS_CMD=powershell.exe"
)
if not defined PS_CMD (
    where pwsh.exe >nul 2>&1
    if not errorlevel 1 set "PS_CMD=pwsh.exe"
)
if defined PS_CMD (
    %PS_CMD% -NoProfile -Command "exit 0" >nul 2>&1
    if errorlevel 1 set "PS_CMD="
)

if not exist "docker-compose.yml" (
    echo [ERROR] docker-compose.yml was not found in this folder:
    echo         %CD%
    echo         Make sure you EXTRACT the full ZIP folder first and do not move run.bat out of it.
    echo.
    if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
    exit /b 1
)

set "ACTION=%~1"
if /I "%ACTION%"=="stop" goto :cmd_stop
if /I "%ACTION%"=="status" goto :cmd_status
if /I "%ACTION%"=="check" goto :cmd_check
if /I "%ACTION%"=="rebuild" goto :cmd_rebuild
if not "%ACTION%"=="" goto :cmd_help

title PrepAI - One-Click Docker Launcher
echo ============================================================================
echo   PrepAI - End-to-End Local Demo Installer and Launcher
echo   NOTE: Demo configuration only (APP_ENV=development). Not for production.
echo ============================================================================
echo.

where docker >nul 2>&1
if errorlevel 1 goto :err_no_docker

docker info >nul 2>&1
if errorlevel 1 goto :err_docker_stopped

set "LAUNCH_START="
if defined PS_CMD (
    for /f "usebackq delims=" %%T in (`%PS_CMD% -NoProfile -Command "[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()"`) do set "LAUNCH_START=%%T"
)

echo [1/6] Checking system RAM, WSL2 config, and local services...
if defined PS_CMD (
    %PS_CMD% -NoProfile -Command "$os=Get-CimInstance Win32_OperatingSystem; $freeMB=[math]::Round($os.FreePhysicalMemory / 1024); $totalGB=[math]::Round($os.TotalVisibleMemorySize / 1048576, 2); Write-Host ('      Free physical RAM: ' + $freeMB + ' MB / ' + $totalGB + ' GB total'); if ($freeMB -lt 3072) { Write-Host ('[WARNING] Free RAM is below 3 GB (' + $freeMB + ' MB). Close unused apps/browsers so Windows stays responsive.') }; $wslCfg=Join-Path $env:USERPROFILE '.wslconfig'; if (-not (Test-Path $wslCfg)) { Write-Host '[TIP] 8 GB laptops: create %USERPROFILE%\.wslconfig with memory=4GB while building and memory=3GB while running (see README).' }; $pg=@(Get-Service postgresql-x64-* -ErrorAction SilentlyContinue | Where-Object { $_.Status -eq 'Running' }); if ($pg.Count -gt 0) { Write-Host ('[INFO] Local Windows PostgreSQL running: ' + (($pg.Name) -join ', ') + ' (uses extra RAM; Docker DB stays isolated internally).') }"
) else (
    echo [INFO] PowerShell not detected; continuing with built-in Windows cmd mode.
    if not exist "%USERPROFILE%\.wslconfig" (
        echo [TIP] 8 GB laptops: create %USERPROFILE%\.wslconfig with memory=4GB while building and memory=3GB while running.
    )
)

set "STACK_ALREADY_UP=0"
docker ps --filter "label=com.docker.compose.project=prepai-demo" --filter "status=running" --format "{{.Names}}" 2>nul | findstr /I "backend" >nul 2>&1
if not errorlevel 1 (
    docker ps --filter "label=com.docker.compose.project=prepai-demo" --filter "status=running" --format "{{.Names}}" 2>nul | findstr /I "frontend" >nul 2>&1
    if not errorlevel 1 set "STACK_ALREADY_UP=1"
)

if "%STACK_ALREADY_UP%"=="1" (
    echo [INFO] PrepAI containers are already running. Checking health and credentials...
    goto :ensure_env
)

echo [2/6] Checking ports 3000 and 8000...
if defined PS_CMD (
    %PS_CMD% -NoProfile -Command "$ports=@(3000,8000); $hits=@(Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Where-Object { $ports -contains $_.LocalPort } | Select-Object LocalPort, OwningProcess -Unique); if ($hits.Count -gt 0) { $msgs=foreach($h in $hits){ $pname=(Get-Process -Id $h.OwningProcess -ErrorAction SilentlyContinue).ProcessName; 'port ' + $h.LocalPort + ' in use by PID ' + $h.OwningProcess + ' [' + $pname + ']' }; Write-Host '[ERROR] Required port(s) already in use:'; Write-Host ('        ' + ($msgs -join '; ')); exit 1 }"
    if errorlevel 1 goto :err_port_in_use
) else (
    netstat -ano -p tcp | findstr /R /C:":3000 .*LISTENING" /C:":8000 .*LISTENING" >nul 2>&1
    if not errorlevel 1 (
        echo [ERROR] Required port 3000 or 8000 is already in use:
        netstat -ano -p tcp | findstr /R /C:":3000 .*LISTENING" /C:":8000 .*LISTENING"
        goto :err_port_in_use
    )
)

:ensure_env
echo [3/6] Ensuring local Docker secrets file ^(.env.docker^)...
call :ensure_env_file
if errorlevel 1 goto :err_env_gen

if "%STACK_ALREADY_UP%"=="1" goto :wait_health

set "NEED_BE_BUILD=0"
set "NEED_FE_BUILD=0"
docker image inspect prepai-backend:demo >nul 2>&1
if errorlevel 1 set "NEED_BE_BUILD=1"
docker image inspect prepai-frontend:demo >nul 2>&1
if errorlevel 1 set "NEED_FE_BUILD=1"

if "%NEED_BE_BUILD%"=="1" (
    echo [4/6] First-time setup: pulling PostgreSQL 16 and building backend image sequentially...
    echo       This may take 5-10 minutes on first launch; progress streams below.
    docker compose --env-file .env.docker pull postgres >nul 2>&1
    call :build_one backend
    if errorlevel 1 goto :err_compose_fail
)
if "%NEED_FE_BUILD%"=="1" (
    echo [4/6] Building frontend image sequentially ^(low-memory Next.js build^)...
    call :build_one frontend
    if errorlevel 1 goto :err_compose_fail
)
if "%NEED_BE_BUILD%"=="0" if "%NEED_FE_BUILD%"=="0" (
    echo [4/6] Cached PrepAI images found; skipping build.
)

echo [5/6] Starting PrepAI stack ^(PostgreSQL, DB Init, Migrations, Backend, Frontend^)...
docker compose --env-file .env.docker up -d --no-build
if errorlevel 1 goto :err_compose_fail

:wait_health
echo [6/6] Waiting for services to pass healthchecks ^(timeout 90s^)...
if defined PS_CMD (
    %PS_CMD% -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $deadline=(Get-Date).AddSeconds(90); while ((Get-Date) -lt $deadline) { try { $r1=Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8000/api/v1/health' -TimeoutSec 3; $r2=Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:3000/' -TimeoutSec 3; if ($r1.StatusCode -eq 200 -and $r2.StatusCode -eq 200) { exit 0 } } catch {}; Start-Sleep -Seconds 2 }; Write-Error 'Timed out waiting for PrepAI healthchecks.'; exit 1"
    if errorlevel 1 goto :err_health_timeout
) else (
    call :wait_health_cmd
    if errorlevel 1 goto :err_health_timeout
)

if "%STACK_ALREADY_UP%"=="1" (
    docker compose --env-file .env.docker run --rm --no-deps --entrypoint python migrate scripts/docker_seed_demo.py --seed-demo --if-missing
) else (
    docker compose --env-file .env.docker run --rm --no-deps --entrypoint python migrate scripts/docker_seed_demo.py --seed-demo
)
if errorlevel 1 goto :err_seed_fail

set "LAUNCH_END="
set "LAUNCH_ELAPSED="
if defined PS_CMD if defined LAUNCH_START (
    for /f "usebackq delims=" %%T in (`%PS_CMD% -NoProfile -Command "[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()"`) do set "LAUNCH_END=%%T"
)
if defined LAUNCH_END if defined LAUNCH_START (
    set /a LAUNCH_ELAPSED=LAUNCH_END - LAUNCH_START
)

echo Live container memory usage:
call :print_stats
echo.
echo [8 GB RAM REMINDER] Close unused background apps and keep ONLY ONE browser
echo                     window open during the demo so Windows stays responsive.
echo.
echo ============================================================================
if defined LAUNCH_ELAPSED (
    echo   PrepAI is ready at http://localhost:3000  ^(and /preview^) in %LAUNCH_ELAPSED%s
) else (
    echo   PrepAI is ready at http://localhost:3000  ^(and /preview^)
)
echo   Keep this window open to copy the one-session password printed above.
echo   When finished, run:  run.bat stop   ^(or press Stop in Docker Desktop^)
echo ============================================================================
echo.

if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" (
    start "" "http://localhost:3000"
    pause
)
exit /b 0

:wait_health_cmd
set /a HEALTH_TRIES=0
:wait_health_cmd_loop
set "BE_ID="
set "FE_ID="
set "BE_H="
set "FE_H="
for /f "delims=" %%I in ('docker compose --env-file .env.docker ps -q backend 2^>nul') do set "BE_ID=%%I"
for /f "delims=" %%I in ('docker compose --env-file .env.docker ps -q frontend 2^>nul') do set "FE_ID=%%I"
if defined BE_ID for /f "delims=" %%H in ('docker inspect --format "{{.State.Health.Status}}" %BE_ID% 2^>nul') do set "BE_H=%%H"
if defined FE_ID for /f "delims=" %%H in ('docker inspect --format "{{.State.Health.Status}}" %FE_ID% 2^>nul') do set "FE_H=%%H"
if /I "%BE_H%"=="healthy" if /I "%FE_H%"=="healthy" exit /b 0
set /a HEALTH_TRIES+=1
if %HEALTH_TRIES% GEQ 45 exit /b 1
timeout /t 2 /nobreak >nul
goto :wait_health_cmd_loop

:print_stats
set "STATS_IDS="
for /f "delims=" %%I in ('docker ps --filter "label=com.docker.compose.project=prepai-demo" -q 2^>nul') do call :append_id %%I
if defined STATS_IDS (
    docker stats --no-stream --format "table {{.Name}}\t{{.MemUsage}}\t{{.MemPerc}}\t{{.CPUPerc}}" %STATS_IDS%
) else (
    echo No running prepai-demo containers.
)
exit /b 0

:append_id
if defined STATS_IDS (
    set "STATS_IDS=%STATS_IDS% %1"
) else (
    set "STATS_IDS=%1"
)
exit /b 0

:cmd_rebuild
echo ============================================================================
echo   PrepAI - Rebuild Docker Images Sequentially ^(8 GB RAM Safe^)
echo ============================================================================
echo.
where docker >nul 2>&1
if errorlevel 1 goto :err_no_docker
docker info >nul 2>&1
if errorlevel 1 goto :err_docker_stopped
call :ensure_env_file
if errorlevel 1 goto :err_env_gen
set "BUILD_START="
if defined PS_CMD (
    for /f "usebackq delims=" %%T in (`%PS_CMD% -NoProfile -Command "[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()"`) do set "BUILD_START=%%T"
)
docker compose --env-file .env.docker pull postgres
echo [1/2] Building backend image...
call :build_one backend
if errorlevel 1 goto :err_compose_fail
echo [2/2] Building frontend image...
call :build_one frontend
if errorlevel 1 goto :err_compose_fail
echo.
if defined PS_CMD if defined BUILD_START (
    for /f "usebackq delims=" %%T in (`%PS_CMD% -NoProfile -Command "[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()"`) do set "BUILD_END=%%T"
    set /a BUILD_ELAPSED=BUILD_END - BUILD_START
)
if defined BUILD_ELAPSED (
    echo Build completed in %BUILD_ELAPSED%s.
) else (
    echo Build completed.
)
docker images --format "table {{.Repository}}:{{.Tag}}\t{{.ID}}\t{{.Size}}" prepai-backend:demo prepai-frontend:demo postgres:16
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b 0

:cmd_stop
echo ============================================================================
echo   PrepAI - Stop Docker Demo Stack
echo ============================================================================
echo.
where docker >nul 2>&1
if errorlevel 1 goto :err_no_docker
docker info >nul 2>&1
if errorlevel 1 goto :err_docker_stopped
if exist ".env.docker" (
    docker compose --env-file .env.docker down
) else (
    docker compose -p prepai-demo down
)
echo.
if "%PREPAI_REMOVE_VOLUMES%"=="1" (
    set "WIPE_CHOICE=Y"
) else if "%PREPAI_LAUNCHER_HEADLESS%"=="1" (
    set "WIPE_CHOICE=N"
) else (
    set /p "WIPE_CHOICE=Also delete Docker PostgreSQL volume ^(erases demo DB data^)? [y/N]: "
)
if /I "%WIPE_CHOICE%"=="Y" (
    if exist ".env.docker" (
        docker compose --env-file .env.docker down -v --remove-orphans
    ) else (
        docker compose -p prepai-demo down -v --remove-orphans
    )
    echo [DONE] Containers stopped and PostgreSQL volume deleted.
) else (
    echo [DONE] Containers stopped. PostgreSQL volume preserved.
)
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b 0

:cmd_status
echo ============================================================================
echo   PrepAI - Docker Stack Status
echo ============================================================================
echo.
where docker >nul 2>&1
if errorlevel 1 goto :err_no_docker
docker info >nul 2>&1
if errorlevel 1 goto :err_docker_stopped
if exist ".env.docker" (
    docker compose --env-file .env.docker ps -a
) else (
    docker compose -p prepai-demo ps -a
)
echo.
call :print_stats
if defined PS_CMD (
    %PS_CMD% -NoProfile -Command "foreach ($u in @('http://127.0.0.1:8000/api/v1/health','http://127.0.0.1:3000/')) { try { $r=Invoke-WebRequest -UseBasicParsing -Uri $u -TimeoutSec 3; Write-Host ('  ' + $u + ' -> HTTP ' + $r.StatusCode) } catch { Write-Host ('  ' + $u + ' -> UNREACHABLE') } }"
)
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b 0

:cmd_check
echo ============================================================================
echo   PrepAI - Windows Prerequisites Check ^(8 GB RAM Demo Machine^)
echo ============================================================================
echo.
if not defined PS_CMD (
    echo [INFO] PowerShell is not installed/enabled on this PC; running basic cmd checks:
    where docker >nul 2>&1
    if errorlevel 1 (
        echo   [BLOCKER] Docker CLI not found. Install Docker Desktop.
        if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
        exit /b 1
    )
    docker info >nul 2>&1
    if errorlevel 1 (
        echo   [BLOCKER] Docker Desktop is installed but not running.
        if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
        exit /b 1
    )
    echo   [OK] Docker Desktop is running ^(run.bat works in cmd mode without PowerShell^).
    if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
    exit /b 0
)
%PS_CMD% -NoProfile -ExecutionPolicy Bypass -Command "$blockers = 0; $warnings = 0; $repoDrive = (Get-Location).Drive.Name + ':'; Write-Host '[1/6] CPU Virtualization...'; $cs = Get-CimInstance Win32_ComputerSystem; $cpus = @(Get-CimInstance Win32_Processor); $virtFw = @($cpus | Where-Object { $_.VirtualizationFirmwareEnabled -eq $true }).Count -gt 0; if ($cs.HypervisorPresent -or $virtFw) { Write-Host '  [OK] Hardware virtualization / hypervisor is active.' } else { $blockers++; Write-Host '  [BLOCKER] Hardware virtualization looks disabled in BIOS/UEFI. Enable Intel VT-x or AMD-V / SVM and restart Windows.' }; Write-Host '[2/6] WSL2 and .wslconfig...'; $env:WSL_UTF8 = '1'; $wslCmd = Get-Command wsl.exe -ErrorAction SilentlyContinue; if (-not $wslCmd) { $blockers++; Write-Host '  [BLOCKER] WSL is not installed. Run wsl --install in Administrator PowerShell and reboot.' } else { $wslOut = (& wsl.exe --status 2>&1 | Out-String).Trim(); if ($LASTEXITCODE -eq 0 -and $wslOut -match '2') { Write-Host '  [OK] WSL2 is installed.' } elseif ($LASTEXITCODE -eq 0) { $warnings++; Write-Host '  [WARNING] WSL responded, but version 2 was not confirmed. Run: wsl --set-default-version 2' } else { $blockers++; Write-Host '  [BLOCKER] WSL2 is not ready yet. Run wsl --install in Administrator PowerShell and reboot.' } }; $wslCfg = Join-Path $env:USERPROFILE '.wslconfig'; if (Test-Path $wslCfg) { $memLine = Get-Content $wslCfg -ErrorAction SilentlyContinue | Where-Object { $_ -match '^\s*memory\s*=' } | Select-Object -First 1; Write-Host ('  [INFO] Found .wslconfig (' + ([string]$memLine).Trim() + '). Recommended on 8 GB laptop: memory=4GB while building, memory=3GB while running.') } else { $warnings++; Write-Host '  [WARNING] No .wslconfig found in your user profile. On an 8 GB laptop, cap WSL2 to memory=4GB during build and memory=3GB while running, then run wsl --shutdown.' }; Write-Host '[3/6] Docker Desktop...'; $dockerCmd = Get-Command docker -ErrorAction SilentlyContinue; $desktopExe = 'C:\Program Files\Docker\Docker\Docker Desktop.exe'; if (-not $dockerCmd -and -not (Test-Path $desktopExe)) { $blockers++; Write-Host '  [BLOCKER] Docker Desktop is not installed. Download it from https://www.docker.com/products/docker-desktop/.' } else { docker info *> $null; if ($LASTEXITCODE -eq 0) { Write-Host '  [OK] Docker Desktop is installed and running.' } else { $blockers++; Write-Host '  [BLOCKER] Docker Desktop is installed but not running. Open Docker Desktop and wait until it says Engine running.' } }; Write-Host '[4/6] Free RAM and Disk Space...'; $os = Get-CimInstance Win32_OperatingSystem; $freeMB = [math]::Round($os.FreePhysicalMemory / 1024); $totalGB = [math]::Round($os.TotalVisibleMemorySize / 1048576, 2); if ($freeMB -lt 3072) { $warnings++; Write-Host ('  [WARNING] Free RAM is ' + $freeMB + ' MB (< 3 GB) out of ' + $totalGB + ' GB total. Close browsers, VS Code, and unused apps before building or starting PrepAI.') } else { Write-Host ('  [OK] Free RAM: ' + $freeMB + ' MB / ' + $totalGB + ' GB total.') }; $drives = @($env:SystemDrive, $repoDrive) | Select-Object -Unique; foreach ($d in $drives) { $letter = $d.TrimEnd(':'); $drv = Get-PSDrive -Name $letter -ErrorAction SilentlyContinue; if ($drv) { $freeGB = [math]::Round($drv.Free / 1GB, 2); if ($freeGB -lt 5) { $warnings++; Write-Host ('  [WARNING] Drive ' + $d + ' has only ' + $freeGB + ' GB free. Keep at least 4-5 GB free for Docker images and DB data.') } else { Write-Host ('  [OK] Drive ' + $d + ' free space: ' + $freeGB + ' GB.') } } }; Write-Host '[5/6] Port Conflicts (3000, 8000, 5432, 5433)...'; $dockerRunning = @(); if ($dockerCmd) { $dockerRunning = @(docker ps --filter 'label=com.docker.compose.project=prepai-demo' --filter 'status=running' --format '{{.Names}}' 2>$null) }; foreach ($p in @(3000, 8000, 5432, 5433)) { $conns = @(Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue | Select-Object OwningProcess -Unique); if ($conns.Count -eq 0) { Write-Host ('  [OK] Port ' + $p + ' is free.') } else { $owners = foreach ($c in $conns) { $pn = (Get-Process -Id $c.OwningProcess -ErrorAction SilentlyContinue).ProcessName; 'PID ' + $c.OwningProcess + ' [' + $pn + ']' }; $ownerText = $owners -join ', '; if (($p -eq 3000 -or $p -eq 8000) -and $dockerRunning.Count -gt 0) { Write-Host ('  [INFO] Port ' + $p + ' is used by ' + $ownerText + ' (Docker PrepAI containers are running).') } elseif ($p -eq 3000 -or $p -eq 8000) { $warnings++; Write-Host ('  [WARNING] Port ' + $p + ' is occupied by ' + $ownerText + '. Stop that process or run: run.bat stop') } else { Write-Host ('  [INFO] Port ' + $p + ' is used by ' + $ownerText + ' (local PostgreSQL). Docker Postgres is internal and will not collide, though stopping unused local DB services saves RAM.') } } }; Write-Host '[6/6] Local PostgreSQL Services...'; $pgSvcs = @(Get-Service -Name 'postgresql*' -ErrorAction SilentlyContinue); if ($pgSvcs.Count -eq 0) { Write-Host '  [INFO] No local Windows PostgreSQL service found.' } else { foreach ($s in $pgSvcs) { Write-Host ('  [INFO] Service ' + $s.Name + ': ' + $s.Status + ' (Startup: ' + $s.StartType + ')') }; if (@($pgSvcs | Where-Object { $_.Status -eq 'Running' }).Count -gt 0) { $warnings++; Write-Host '  [TIP] Local PostgreSQL uses host RAM even when idle. Stop unused local PostgreSQL services on an 8 GB laptop when running Docker.' } }; Write-Host ''; Write-Host ('Summary: ' + $blockers + ' blocker(s), ' + $warnings + ' warning(s).'); if ($blockers -gt 0) { exit 1 } else { exit 0 }"
set "CHECK_EXIT=%ERRORLEVEL%"
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b %CHECK_EXIT%

:cmd_help
echo Usage:
echo   run.bat           Install/build if needed, start PrepAI, seed demo data, open browser
echo   run.bat stop      Stop PrepAI containers ^(optional volume reset^)
echo   run.bat status    Show container health, memory usage, and HTTP status
echo   run.bat check     Check virtualization, WSL2, Docker, RAM, disk, and ports
echo   run.bat rebuild   Pre-build/rebuild backend and frontend images sequentially
exit /b 0

:ensure_env_file
if defined PS_CMD (
    %PS_CMD% -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $p=Join-Path (Get-Location) '.env.docker'; $req=@('POSTGRES_PASSWORD','PREPAI_MIGRATOR_PASSWORD','PREPAI_APP_PASSWORD','PREPAI_PLATFORM_PASSWORD','JWT_SECRET_KEY','OTP_HMAC_SECRET'); $valid=$false; if (Test-Path $p) { $map=@{}; foreach ($ln in (Get-Content $p -ErrorAction SilentlyContinue)) { if ($ln -match '^\s*([A-Z0-9_]+)\s*=\s*([0-9A-Za-z]+)\s*$') { $map[$matches[1]]=$matches[2] } }; $valid=$true; foreach ($k in $req) { if (-not $map.ContainsKey($k) -or $map[$k].Length -lt 32) { $valid=$false; break } } }; if ($valid) { Write-Host '      Using existing .env.docker.'; exit 0 }; function Hex([int]$n){ $b=New-Object byte[] $n; $rng=[System.Security.Cryptography.RandomNumberGenerator]::Create(); try { $rng.GetBytes($b) } finally { $rng.Dispose() }; [System.BitConverter]::ToString($b).Replace('-','').ToLowerInvariant() }; $hadExisting=(Test-Path $p); $lines=[string[]]@('# Auto-generated local Docker demo secrets (never commit)'; ('POSTGRES_PASSWORD=' + (Hex 24)); ('PREPAI_MIGRATOR_PASSWORD=' + (Hex 24)); ('PREPAI_APP_PASSWORD=' + (Hex 24)); ('PREPAI_PLATFORM_PASSWORD=' + (Hex 24)); ('JWT_SECRET_KEY=' + (Hex 32)); ('OTP_HMAC_SECRET=' + (Hex 32))); [System.IO.File]::WriteAllLines($p, $lines, (New-Object System.Text.UTF8Encoding($false))); if ($hadExisting) { Write-Host '      Regenerated incomplete .env.docker (git-ignored; secrets kept off console).' } else { Write-Host '      Generated fresh .env.docker (git-ignored; secrets kept off console).' }; exit 2"
    set "ENV_RC=%ERRORLEVEL%"
) else (
    call :ensure_env_file_cmd
    set "ENV_RC=%ERRORLEVEL%"
)
if "%ENV_RC%"=="0" exit /b 0
if not "%ENV_RC%"=="2" exit /b %ENV_RC%
docker volume inspect prepai-demo_prepai_pgdata >nul 2>&1
if not errorlevel 1 (
    echo [INFO] Resetting previous prepai-demo database volume to match new .env.docker credentials...
    docker compose -p prepai-demo down -v --remove-orphans >nul 2>&1
)
exit /b 0

:ensure_env_file_cmd
set "ENV_OK=1"
if not exist ".env.docker" set "ENV_OK=0"
if "%ENV_OK%"=="1" (
    for %%K in (POSTGRES_PASSWORD PREPAI_MIGRATOR_PASSWORD PREPAI_APP_PASSWORD PREPAI_PLATFORM_PASSWORD JWT_SECRET_KEY OTP_HMAC_SECRET) do (
        findstr /R "^%%K=[0-9A-Za-z][0-9A-Za-z][0-9A-Za-z][0-9A-Za-z][0-9A-Za-z][0-9A-Za-z][0-9A-Za-z][0-9A-Za-z][0-9A-Za-z][0-9A-Za-z][0-9A-Za-z][0-9A-Za-z]" ".env.docker" >nul 2>&1
        if errorlevel 1 set "ENV_OK=0"
    )
)
if "%ENV_OK%"=="1" (
    echo       Using existing .env.docker.
    exit /b 0
)
set "PY_GEN_IMG=prepai-backend:demo"
docker image inspect prepai-backend:demo >nul 2>&1
if errorlevel 1 (
    set "PY_GEN_IMG=python:3.11-slim"
    docker image inspect python:3.11-slim >nul 2>&1
    if errorlevel 1 docker pull python:3.11-slim >nul 2>&1
)
docker run --rm --entrypoint python %PY_GEN_IMG% -c "import secrets; keys=[('POSTGRES_PASSWORD',24),('PREPAI_MIGRATOR_PASSWORD',24),('PREPAI_APP_PASSWORD',24),('PREPAI_PLATFORM_PASSWORD',24),('JWT_SECRET_KEY',32),('OTP_HMAC_SECRET',32)]; print('# Auto-generated local Docker demo secrets (never commit)'); [print(f'{k}={secrets.token_hex(n)}') for k,n in keys]" > ".env.docker"
if errorlevel 1 exit /b 1
echo       Generated fresh .env.docker ^(git-ignored; secrets kept off console^).
exit /b 2

:build_one
set "SVC_NAME=%~1"
if not defined PS_CMD (
    docker compose --env-file .env.docker build %SVC_NAME%
    if errorlevel 1 (
        echo.
        echo [ERROR] Build of %SVC_NAME% failed. If exit code 137 / out of memory occurred:
        echo         Set %%USERPROFILE%%\.wslconfig memory=4GB, run wsl --shutdown, restart Docker Desktop, and retry.
        exit /b 1
    )
    exit /b 0
)
set "B_LOG=%TEMP%\prepai-build-%SVC_NAME%.log"
if exist "%B_LOG%" del /q "%B_LOG%" >nul 2>&1
%PS_CMD% -NoProfile -ExecutionPolicy Bypass -Command "& cmd /c 'docker compose --env-file .env.docker build %SVC_NAME% 2>&1' | Tee-Object -FilePath '%B_LOG%'; exit $LASTEXITCODE"
set "B_RC=%ERRORLEVEL%"
if "%B_RC%"=="0" (
    if exist "%B_LOG%" del /q "%B_LOG%" >nul 2>&1
    exit /b 0
)
set "B_OOM=0"
if "%B_RC%"=="137" set "B_OOM=1"
for /f "usebackq delims=" %%H in (`%PS_CMD% -NoProfile -Command "if (Test-Path '%B_LOG%') { $txt = Get-Content '%B_LOG%' -Raw -ErrorAction SilentlyContinue; if ($txt -match 'exit code:\s*137|\b137\b|Killed|out of memory|\bOOM\b|Allocation failed|JavaScript heap|Cannot allocate memory') { '1' } else { '0' } } else { '0' }"`) do set "B_OOM=%%H"
if exist "%B_LOG%" del /q "%B_LOG%" >nul 2>&1
if "%B_OOM%"=="1" (
    echo.
    echo ============================================================================
    echo   [OUT OF MEMORY] Build of %SVC_NAME% was killed ^(exit code 137 / OOM^).
    echo ============================================================================
    echo   How to fix on an 8 GB Windows laptop:
    echo     1. Set %%USERPROFILE%%\.wslconfig to:
    echo          [wsl2]
    echo          memory=4GB
    echo          swap=2GB
    echo     2. Close browsers, VS Code, and other apps, then run:  wsl --shutdown
    echo     3. Reopen Docker Desktop and double-click run.bat again.
    echo     4. After build finishes, set memory=3GB before demoing.
    echo ============================================================================
) else (
    echo [ERROR] Build of %SVC_NAME% failed with exit code %B_RC%.
)
exit /b %B_RC%

:err_no_docker
echo [ERROR] Docker Desktop is not installed or not added to PATH.
echo         1. Download Docker Desktop: https://www.docker.com/products/docker-desktop/
echo         2. Install it, open Docker Desktop, and wait until Engine is running.
echo         3. Double-click run.bat again.
echo.
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b 1

:err_docker_stopped
echo [ERROR] Docker Desktop is not running.
echo         Open the "Docker Desktop" app, wait until bottom-left shows Engine running,
echo         then double-click run.bat again.
echo.
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b 1

:err_port_in_use
echo         Stop the conflicting app ^(or run: run.bat stop^), then retry.
echo.
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b 1

:err_env_gen
echo [ERROR] Failed to create .env.docker.
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b 1

:err_compose_fail
echo [ERROR] Failed to build or start PrepAI containers.
echo         Inspect logs: docker compose --env-file .env.docker logs --tail=80
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b 1

:err_health_timeout
echo [ERROR] Containers started, but healthchecks did not pass within 90 seconds.
docker compose --env-file .env.docker ps
echo.
echo Inspect logs: docker compose --env-file .env.docker logs --tail=80 backend frontend postgres
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b 1

:err_seed_fail
echo [ERROR] Demo cohort seed failed. Check migrate/postgres logs:
echo         docker compose --env-file .env.docker logs --tail=50 migrate postgres
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b 1
