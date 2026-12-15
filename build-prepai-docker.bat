@echo off
setlocal EnableExtensions
cd /d "%~dp0"

title PrepAI - Pre-Build Docker Images (Low-Memory Sequential)
echo ============================================================================
echo   PrepAI - Pre-Build Docker Images (8 GB RAM Safe Sequential Build)
echo ============================================================================
echo.

where docker >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker CLI was not found in PATH.
    echo         Run check-prerequisites.bat or install Docker Desktop for Windows.
    echo.
    if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
    exit /b 1
)

docker info >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker Desktop engine is not running.
    echo         Start Docker Desktop, wait until it shows Engine running,
    echo         then double-click build-prepai-docker.bat again.
    echo.
    if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
    exit /b 1
)

for /f "usebackq delims=" %%M in (`powershell -NoProfile -Command "$os=Get-CimInstance Win32_OperatingSystem; [math]::Round($os.FreePhysicalMemory / 1024)"`) do set "FREE_RAM_MB=%%M"
echo [INFO] Free physical RAM: %FREE_RAM_MB% MB
if defined FREE_RAM_MB (
    if %FREE_RAM_MB% LSS 3072 (
        echo [WARNING] Free RAM is below 3072 MB - %FREE_RAM_MB% MB available.
        echo           Close other apps before building. On an 8 GB laptop, set
        echo           %%USERPROFILE%%\.wslconfig memory=4GB during build, then 3GB to run.
        echo.
    )
)

if not exist ".env.docker" (
    echo [1/4] Generating git-ignored .env.docker with local random secrets...
    powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; function Hex([int]$bytes){ $b=New-Object byte[] $bytes; [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b); -join ($b | ForEach-Object { $_.ToString('x2') }) }; $lines=@('# Auto-generated local Docker demo secrets (never commit)','POSTGRES_PASSWORD='+(Hex 24),'PREPAI_MIGRATOR_PASSWORD='+(Hex 24),'PREPAI_APP_PASSWORD='+(Hex 24),'PREPAI_PLATFORM_PASSWORD='+(Hex 24),'JWT_SECRET_KEY='+(Hex 32),'OTP_HMAC_SECRET='+(Hex 32)); [System.IO.File]::WriteAllLines((Join-Path (Get-Location) '.env.docker'), $lines, (New-Object System.Text.UTF8Encoding($false)))"
    if errorlevel 1 (
        echo [ERROR] Failed to create .env.docker.
        if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
        exit /b 1
    )
) else (
    echo [1/4] Using existing .env.docker.
)

for /f "usebackq delims=" %%T in (`powershell -NoProfile -Command "[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()"`) do set "BUILD_START=%%T"

echo [2/4] Pulling postgres:16 base image before compilation...
docker compose --env-file .env.docker pull postgres
if errorlevel 1 (
    echo [WARNING] Could not pull postgres:16 now; will use cached image if present.
)

echo.
echo [3/4] Building backend image first (prepai-backend:demo)...
call :run_build backend
if errorlevel 1 goto :build_failed

echo.
echo [4/4] Building frontend image second (prepai-frontend:demo, no parallel builds)...
call :run_build frontend
if errorlevel 1 goto :build_failed

for /f "usebackq delims=" %%T in (`powershell -NoProfile -Command "[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()"`) do set "BUILD_END=%%T"
set /a BUILD_ELAPSED=BUILD_END - BUILD_START

echo.
echo ============================================================================
echo   Build completed in %BUILD_ELAPSED% second^(s^).
echo ============================================================================
echo.
echo Image sizes:
docker images --format "table {{.Repository}}:{{.Tag}}\t{{.ID}}\t{{.Size}}" prepai-backend:demo prepai-frontend:demo postgres:16
echo.
echo TIP for 8 GB laptops: if you set .wslconfig memory=4GB for this build,
echo switch it to memory=3GB, run "wsl --shutdown", restart Docker Desktop,
echo and then double-click start-prepai-docker.bat.
echo.
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b 0

:run_build
set "TARGET_SVC=%~1"
set "BUILD_LOG=%TEMP%\prepai-build-%TARGET_SVC%.log"
if exist "%BUILD_LOG%" del /q "%BUILD_LOG%" >nul 2>&1
powershell -NoProfile -ExecutionPolicy Bypass -Command "& docker compose --env-file .env.docker build %TARGET_SVC% 2>&1 | Tee-Object -FilePath '%BUILD_LOG%'; exit $LASTEXITCODE"
set "RC=%ERRORLEVEL%"
if "%RC%"=="0" (
    if exist "%BUILD_LOG%" del /q "%BUILD_LOG%" >nul 2>&1
    exit /b 0
)
set "OOM_HIT=0"
if "%RC%"=="137" set "OOM_HIT=1"
for /f "usebackq delims=" %%H in (`powershell -NoProfile -Command "if (Test-Path '%BUILD_LOG%') { $txt = Get-Content '%BUILD_LOG%' -Raw -ErrorAction SilentlyContinue; if ($txt -match 'exit code:\s*137|\b137\b|Killed|out of memory|\bOOM\b|Allocation failed|JavaScript heap|Cannot allocate memory') { '1' } else { '0' } } else { '0' }"`) do set "OOM_HIT=%%H"
if exist "%BUILD_LOG%" del /q "%BUILD_LOG%" >nul 2>&1
if "%OOM_HIT%"=="1" (
    echo.
    echo ============================================================================
    echo   [OUT OF MEMORY] Build of %TARGET_SVC% was killed ^(exit code 137 / OOM^).
    echo ============================================================================
    echo   How to fix on an 8 GB Windows laptop:
    echo     1. Set %%USERPROFILE%%\.wslconfig to:
    echo          [wsl2]
    echo          memory=4GB
    echo          swap=2GB
    echo     2. Close browsers, VS Code, and other apps, then run:  wsl --shutdown
    echo     3. Reopen Docker Desktop and run build-prepai-docker.bat again.
    echo     4. After build finishes, set memory=3GB before running the app.
    echo ============================================================================
) else (
    echo.
    echo [ERROR] Build of %TARGET_SVC% failed with exit code %RC%.
)
exit /b %RC%

:build_failed
echo.
echo [FAILED] Image build did not complete. See troubleshooting notes above or in README Section 5.
echo.
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b 1
