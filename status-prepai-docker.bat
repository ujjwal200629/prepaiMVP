@echo off
setlocal EnableExtensions
cd /d "%~dp0"

title PrepAI - Docker Stack Status
echo ============================================================================
echo   PrepAI - Docker Container and Health Status
echo ============================================================================
echo.

docker info >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker Desktop engine is not running.
    if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
    exit /b 1
)

if exist ".env.docker" (
    docker compose --env-file .env.docker ps -a
) else (
    echo [INFO] .env.docker not yet generated ^(run start-prepai-docker.bat first^).
    docker compose -p prepai-demo ps -a
)

echo.
echo Live container memory usage:
powershell -NoProfile -Command "$ids=@(docker ps --filter 'label=com.docker.compose.project=prepai-demo' -q 2>$null); if ($ids) { docker stats --no-stream --format 'table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.MemPerc}}' $ids } else { Write-Host 'No running prepai-demo containers.' }"

echo.
echo Endpoint checks:
powershell -NoProfile -Command "foreach ($u in @('http://127.0.0.1:8000/api/v1/health','http://127.0.0.1:3000/')) { try { $r=Invoke-WebRequest -UseBasicParsing -Uri $u -TimeoutSec 3; Write-Host ('  ' + $u + ' -> HTTP ' + $r.StatusCode) } catch { Write-Host ('  ' + $u + ' -> UNREACHABLE') } }"

echo.
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b 0
