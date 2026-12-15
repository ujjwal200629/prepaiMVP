@echo off
setlocal EnableExtensions
cd /d "%~dp0"

title PrepAI Docker Image Pre-Builder
echo ============================================================================
echo   PrepAI - Pre-Build Docker Images
echo ============================================================================
echo.

where docker >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker CLI was not found in PATH.
    echo         Install Docker Desktop for Windows and re-run this script.
    echo.
    pause
    exit /b 1
)

docker info >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker Desktop engine is not running.
    echo         Start Docker Desktop, wait until it shows "Engine running",
    echo         and double-click build-prepai-docker.bat again.
    echo.
    pause
    exit /b 1
)

if not exist ".env.docker" (
    echo [1/3] Generating git-ignored .env.docker with local random secrets...
    powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; function Hex([int]$bytes){ $b=New-Object byte[] $bytes; [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b); -join ($b | ForEach-Object { $_.ToString('x2') }) }; $lines=@('# Auto-generated local Docker demo secrets (never commit)','POSTGRES_PASSWORD='+(Hex 24),'PREPAI_MIGRATOR_PASSWORD='+(Hex 24),'PREPAI_APP_PASSWORD='+(Hex 24),'PREPAI_PLATFORM_PASSWORD='+(Hex 24),'JWT_SECRET_KEY='+(Hex 32),'OTP_HMAC_SECRET='+(Hex 32)); [System.IO.File]::WriteAllLines((Join-Path (Get-Location) '.env.docker'), $lines, (New-Object System.Text.UTF8Encoding($false)))"
    if errorlevel 1 (
        echo [ERROR] Failed to create .env.docker.
        pause
        exit /b 1
    )
) else (
    echo [1/3] Using existing .env.docker.
)

for /f "usebackq delims=" %%T in (`powershell -NoProfile -Command "[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()"`) do set "BUILD_START=%%T"

echo [2/3] Building PrepAI backend and frontend Docker images...
echo       First build downloads Python/Node bases and may take several minutes.
echo.
docker compose --env-file .env.docker build
if errorlevel 1 (
    echo.
    echo [ERROR] Docker image build failed. Check disk space on D: and WSL2 memory.
    pause
    exit /b 1
)

for /f "usebackq delims=" %%T in (`powershell -NoProfile -Command "[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()"`) do set "BUILD_END=%%T"
set /a BUILD_ELAPSED=BUILD_END - BUILD_START

echo.
echo [3/3] Build completed in %BUILD_ELAPSED% second^(s^).
echo.
echo Image sizes:
docker images --format "table {{.Repository}}:{{.Tag}}\t{{.ID}}\t{{.Size}}" prepai-backend:demo prepai-frontend:demo postgres:16
echo.
echo Next: double-click start-prepai-docker.bat to launch PrepAI.
echo.
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b 0
