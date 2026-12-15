"""Static & Compose verification tests for PrepAI Docker artifacts and secret hygiene."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
FRONTEND_DIR = REPO_ROOT / "frontend"


def _run(cmd: list[str], *, cwd: Path = REPO_ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=False,
    )


def test_env_files_are_git_ignored_and_not_tracked() -> None:
    tracked = _run(["git", "ls-files"])
    assert tracked.returncode == 0, tracked.stderr
    tracked_files = {line.strip().replace("\\", "/") for line in tracked.stdout.splitlines() if line.strip()}

    forbidden_tracked = [
        path
        for path in tracked_files
        if (Path(path).name == ".env" or Path(path).name.startswith(".env."))
        and not Path(path).name.endswith(".example")
    ]
    assert forbidden_tracked == [], f"Real .env files must never be tracked: {forbidden_tracked}"

    for secret_path in (".env", ".env.docker", "backend/.env", "backend/.env.test", "frontend/.env.local"):
        res = _run(["git", "check-ignore", "--no-index", "-q", secret_path])
        assert res.returncode == 0, f"{secret_path} is not matched by .gitignore"

    docker_example = (REPO_ROOT / ".env.docker.example").read_text(encoding="utf-8")
    assert "REPLACE_WITH_GENERATED" in docker_example
    for line in docker_example.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        assert "REPLACE_WITH_" in stripped, f"Unexpected non-placeholder default in .env.docker.example: {line}"


def test_dockerignore_excludes_secrets_caches_tests_and_models() -> None:
    required_common = {".git", ".env", ".env.*", ".env.docker", "logs", "dumps", "models"}
    required_by_scope = {
        REPO_ROOT / ".dockerignore": required_common | {".venv", "node_modules", ".next"},
        BACKEND_DIR / ".dockerignore": required_common | {".venv", "tests"},
        FRONTEND_DIR / ".dockerignore": required_common | {"node_modules", ".next", "src/__tests__"},
    }

    for path, expected in required_by_scope.items():
        assert path.is_file(), f"Missing {path}"
        entries = {
            line.strip()
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        }
        missing = sorted(expected - entries)
        assert not missing, f"{path} is missing exclusions: {missing}"
        assert "!.env" not in entries and "!.env.docker" not in entries


def test_dockerfiles_are_multistage_non_root_with_healthcheck_and_pinned_deps() -> None:
    backend_df = (BACKEND_DIR / "Dockerfile").read_text(encoding="utf-8")
    frontend_df = (FRONTEND_DIR / "Dockerfile").read_text(encoding="utf-8")
    req_lines = [
        line.strip()
        for line in (BACKEND_DIR / "requirements.docker.txt").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]

    assert len(re.findall(r"(?im)^FROM\s+", backend_df)) >= 2
    assert len(re.findall(r"(?im)^FROM\s+", frontend_df)) >= 2
    assert "USER 10001:10001" in backend_df
    assert "USER 10001:10001" in frontend_df
    assert "HEALTHCHECK " in backend_df
    assert "HEALTHCHECK " in frontend_df
    assert "app.main:create_app" in backend_df
    assert "--factory" in backend_df
    assert "0.0.0.0" in backend_df
    assert "http://backend:8000" in frontend_df
    assert "127.0.0.1:8000" not in frontend_df
    assert not re.search(r"(?im)^COPY\s+[^\n]*\.env", backend_df)
    assert not re.search(r"(?im)^COPY\s+[^\n]*\.env", frontend_df)

    pkg_names = {line.split("==", 1)[0].lower() for line in req_lines}
    assert all("==" in line for line in req_lines), "All Docker requirements must be strictly pinned"
    for forbidden in ("pytest", "playwright", "pip-audit"):
        assert forbidden not in pkg_names, f"Dev dependency {forbidden} must not be in requirements.docker.txt"


def test_compose_hardening_ports_limits_and_least_privilege() -> None:
    cfg = _run(["docker", "compose", "--env-file", ".env.docker.example", "config", "--format", "json"])
    assert cfg.returncode == 0, cfg.stderr
    data = json.loads(cfg.stdout)
    services = data["services"]

    assert set(services.keys()) == {"postgres", "db-init", "migrate", "backend", "frontend"}

    # PostgreSQL is internal-only (no host port publishing).
    assert not services["postgres"].get("ports"), "postgres must not publish host ports"

    # Only backend (8000) and frontend (3000) bind to loopback 127.0.0.1 only.
    expected_ports = {
        "backend": 8000,
        "frontend": 3000,
    }
    for name, svc in services.items():
        ports = svc.get("ports") or []
        if name in expected_ports:
            assert len(ports) == 1
            assert ports[0]["host_ip"] == "127.0.0.1"
            assert int(ports[0]["published"]) == expected_ports[name]
        else:
            assert ports == [], f"Service {name} must not expose host ports"

        assert not svc.get("privileged", False)
        volumes_text = json.dumps(svc.get("volumes") or [])
        assert "docker.sock" not in volumes_text

        assert svc.get("read_only") is True, f"{name} must enable read_only root filesystem"
        assert "no-new-privileges:true" in (svc.get("security_opt") or [])
        logging_opts = (svc.get("logging") or {}).get("options") or {}
        assert logging_opts.get("max-size") and logging_opts.get("max-file")

    for runtime_name in ("postgres", "backend", "frontend"):
        assert int(services[runtime_name]["mem_limit"]) == 512 * 1024 * 1024

    for app_svc in ("db-init", "migrate", "backend", "frontend"):
        assert services[app_svc].get("user") == "10001:10001"
        assert "ALL" in (services[app_svc].get("cap_drop") or [])

    # Least privilege: runtime backend uses prepai_app only, never postgres superuser or prepai_migrator.
    be_env = services["backend"]["environment"]
    assert "POSTGRES_PASSWORD" not in be_env
    assert "PREPAI_MIGRATOR_PASSWORD" not in be_env
    assert "prepai_app:" in be_env["DATABASE_URL"]
    assert "prepai_app:" in be_env["MIGRATION_DATABASE_URL"]
    assert "prepai_platform:" in be_env["PLATFORM_DATABASE_URL"]
    assert "prepai_migrator:" not in json.dumps(be_env)

    # Privileged migration credentials live strictly inside one-shot migrate & db-init.
    mig_env = services["migrate"]["environment"]
    assert "prepai_migrator:" in mig_env["MIGRATION_DATABASE_URL"]
