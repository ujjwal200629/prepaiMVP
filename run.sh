#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [[ ! -f "docker-compose.yml" ]]; then
  echo "[ERROR] docker-compose.yml not found in $SCRIPT_DIR."
  echo "        Extract the full ZIP folder first and run run.sh from inside it."
  exit 1
fi

ACTION="${1:-start}"

if [[ "$ACTION" == "stop" ]]; then
  docker info >/dev/null 2>&1 || { echo "[ERROR] Docker is not running."; exit 1; }
  if [[ -f ".env.docker" ]]; then
    docker compose --env-file .env.docker down
  else
    docker compose -p prepai-demo down
  fi
  exit 0
fi

if [[ "$ACTION" == "status" ]]; then
  docker info >/dev/null 2>&1 || { echo "[ERROR] Docker is not running."; exit 1; }
  if [[ -f ".env.docker" ]]; then
    docker compose --env-file .env.docker ps -a
  else
    docker compose -p prepai-demo ps -a
  fi
  exit 0
fi

echo "============================================================================"
echo "  PrepAI - End-to-End Local Demo Installer and Launcher (Mac/Linux)"
echo "  NOTE: Demo configuration only (APP_ENV=development). Not for production."
echo "============================================================================"
echo

if ! command -v docker >/dev/null 2>&1; then
  echo "[ERROR] Docker CLI is not installed."
  echo "        Install Docker Desktop: https://www.docker.com/products/docker-desktop/"
  exit 1
fi

if ! docker info >/dev/null 2>&1; then
  echo "[ERROR] Docker Desktop / Docker daemon is not running."
  echo "        Open Docker Desktop, wait until it is running, then re-run: bash run.sh"
  exit 1
fi

hex_secret() {
  local nbytes="$1"
  if command -v openssl >/dev/null 2>&1; then
    openssl rand -hex "$nbytes"
  else
    head -c "$nbytes" /dev/urandom | od -An -tx1 | tr -d ' \n'
  fi
}

ENV_VALID=0
if [[ -f ".env.docker" ]]; then
  ENV_VALID=1
  for key in POSTGRES_PASSWORD PREPAI_MIGRATOR_PASSWORD PREPAI_APP_PASSWORD PREPAI_PLATFORM_PASSWORD JWT_SECRET_KEY OTP_HMAC_SECRET; do
    if ! grep -Eq "^${key}=[0-9A-Za-z]{32,}$" .env.docker; then
      ENV_VALID=0
      break
    fi
  done
fi

if [[ "$ENV_VALID" -eq 0 ]]; then
  echo "[1/5] Generating git-ignored .env.docker with local random secrets..."
  umask 077
  {
    echo "# Auto-generated local Docker demo secrets (never commit)"
    echo "POSTGRES_PASSWORD=$(hex_secret 24)"
    echo "PREPAI_MIGRATOR_PASSWORD=$(hex_secret 24)"
    echo "PREPAI_APP_PASSWORD=$(hex_secret 24)"
    echo "PREPAI_PLATFORM_PASSWORD=$(hex_secret 24)"
    echo "JWT_SECRET_KEY=$(hex_secret 32)"
    echo "OTP_HMAC_SECRET=$(hex_secret 32)"
  } > .env.docker
  if docker volume inspect prepai-demo_prepai_pgdata >/dev/null 2>&1; then
    echo "[INFO] Resetting previous prepai-demo database volume to match new .env.docker credentials..."
    docker compose -p prepai-demo down -v --remove-orphans >/dev/null 2>&1 || true
  fi
else
  echo "[1/5] Using existing .env.docker."
fi

RUNNING_NAMES="$(docker ps --filter "label=com.docker.compose.project=prepai-demo" --filter "status=running" --format "{{.Names}}" 2>/dev/null || true)"
STACK_ALREADY_UP=0
if echo "$RUNNING_NAMES" | grep -q "backend" && echo "$RUNNING_NAMES" | grep -q "frontend"; then
  STACK_ALREADY_UP=1
  echo "[INFO] PrepAI Docker stack is already running."
fi

if [[ "$STACK_ALREADY_UP" -eq 0 ]]; then
  if [[ "$ACTION" == "rebuild" ]] || ! docker image inspect prepai-backend:demo >/dev/null 2>&1; then
    echo "[2/5] Building backend image sequentially..."
    docker compose --env-file .env.docker pull postgres >/dev/null 2>&1 || true
    docker compose --env-file .env.docker build backend
  fi
  if [[ "$ACTION" == "rebuild" ]] || ! docker image inspect prepai-frontend:demo >/dev/null 2>&1; then
    echo "[2/5] Building frontend image sequentially..."
    docker compose --env-file .env.docker build frontend
  fi

  echo "[3/5] Starting containers (Postgres, DB Init, Migrate, Backend, Frontend)..."
  docker compose --env-file .env.docker up -d --no-build
fi

echo "[4/5] Waiting for healthchecks (timeout 90s)..."
DEADLINE=$((SECONDS + 90))
HEALTHY=0
check_url() {
  local url="$1"
  if command -v curl >/dev/null 2>&1; then
    curl -fsS -o /dev/null --max-time 3 "$url"
  elif command -v python3 >/dev/null 2>&1; then
    python3 -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('$url', timeout=3).status==200 else 1)"
  else
    return 1
  fi
}

while [[ $SECONDS -lt $DEADLINE ]]; do
  if check_url "http://127.0.0.1:8000/api/v1/health" && check_url "http://127.0.0.1:3000/"; then
    HEALTHY=1
    break
  fi
  sleep 2
done

if [[ "$HEALTHY" -ne 1 ]]; then
  echo "[ERROR] Services did not pass healthchecks within 90s."
  docker compose --env-file .env.docker ps
  exit 1
fi

echo "[5/5] Seeding synthetic demo cohort..."
if [[ "$STACK_ALREADY_UP" -eq 1 ]]; then
  docker compose --env-file .env.docker run --rm --no-deps --entrypoint python migrate scripts/docker_seed_demo.py --seed-demo --if-missing
else
  docker compose --env-file .env.docker run --rm --no-deps --entrypoint python migrate scripts/docker_seed_demo.py --seed-demo
fi

echo
echo "Live container memory usage:"
IDS="$(docker ps --filter "label=com.docker.compose.project=prepai-demo" -q 2>/dev/null || true)"
if [[ -n "$IDS" ]]; then
  # shellcheck disable=SC2086
  docker stats --no-stream --format "table {{.Name}}\t{{.MemUsage}}\t{{.MemPerc}}\t{{.CPUPerc}}" $IDS
fi

echo
echo "PrepAI is ready at http://localhost:3000 (and /preview)"
echo "To stop when finished: bash run.sh stop"

if [[ "${PREPAI_LAUNCHER_HEADLESS:-0}" != "1" ]]; then
  if command -v open >/dev/null 2>&1; then
    open "http://localhost:3000" >/dev/null 2>&1 || true
  elif command -v xdg-open >/dev/null 2>&1; then
    xdg-open "http://localhost:3000" >/dev/null 2>&1 || true
  fi
fi
