@echo off
setlocal EnableExtensions
cd /d "%~dp0"

title PrepAI - Stop Docker Stack
echo ============================================================================
echo   PrepAI - Stop Docker Demo Stack
echo ============================================================================
echo.

docker info >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker Desktop is not running. Start Docker Desktop if you need to remove containers/volumes.
    if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
    exit /b 1
)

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
    set /p "WIPE_CHOICE=Also delete the Docker PostgreSQL data volume (erases demo cohort & Docker DB data)? [y/N]: "
)

if /I "%WIPE_CHOICE%"=="Y" (
    echo Removing PostgreSQL volume and orphaned containers...
    if exist ".env.docker" (
        docker compose --env-file .env.docker down -v --remove-orphans
    ) else (
        docker compose -p prepai-demo down -v --remove-orphans
    )
    echo [DONE] Stack stopped and Docker PostgreSQL volume removed.
) else (
    echo [DONE] Stack stopped. PostgreSQL data volume preserved for next start.
)

echo.
if exist ".env.docker" (
    docker compose --env-file .env.docker ps -a
) else (
    docker compose -p prepai-demo ps -a
)
echo.
if not "%PREPAI_LAUNCHER_HEADLESS%"=="1" pause
exit /b 0
