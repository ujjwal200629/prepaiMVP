"""Static & Compose verification tests for PrepAI Docker artifacts and secret hygiene."""

from __future__ import annotations

import json
import os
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
    assert "--max-old-space-size=" in frontend_df
    assert "postcss.config.mjs" in frontend_df
    assert "next-env.d.ts" not in frontend_df

    # Every direct build-context COPY source in Dockerfiles must be tracked in git
    # so fresh `git clone` / GitHub ZIP downloads never fail on git-ignored files.
    tracked_res = _run(["git", "ls-files"])
    assert tracked_res.returncode == 0
    tracked_set = {ln.strip().replace("\\", "/") for ln in tracked_res.stdout.splitlines() if ln.strip()}
    for ctx_prefix, df_text in (("backend", backend_df), ("frontend", frontend_df)):
        for line in df_text.splitlines():
            stripped = line.strip()
            if not stripped.upper().startswith("COPY ") or "--from=" in stripped:
                continue
            tokens = [t for t in stripped.split()[1:] if not t.startswith("--")]
            sources = tokens[:-1]
            for src in sources:
                norm = f"{ctx_prefix}/{src.lstrip('./')}"
                matches = any(t == norm or t.startswith(f"{norm}/") for t in tracked_set)
                assert matches, f"Dockerfile COPY source {norm!r} is not tracked in git"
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


def test_launchers_prereq_script_and_setup_card_for_8gb_laptop() -> None:
    run_bat = (REPO_ROOT / "run.bat").read_text(encoding="utf-8")
    run_sh = (REPO_ROOT / "run.sh").read_text(encoding="utf-8")
    fallback_bat = (REPO_ROOT / "scripts" / "win" / "start-prepai-local.bat").read_text(encoding="utf-8")
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    setup_card = (REPO_ROOT / "docs" / "DOCKER_LAPTOP_SETUP_CARD.md").read_text(encoding="utf-8")

    # Root folder exposes ONLY run.bat and run.sh as launcher scripts (Sweetbook-style simplicity).
    root_scripts = sorted(p.name for p in REPO_ROOT.glob("*") if p.suffix.lower() in {".bat", ".sh"})
    assert root_scripts == ["run.bat", "run.sh"], f"Unexpected root scripts: {root_scripts}"

    # Single-file run.bat covers prereq check, sequential build, exit 137 recovery,
    # 3 GB RAM warning, docker stats, demo seeding, and subcommands (stop/status/check/rebuild).
    for token in (
        "VirtualizationFirmwareEnabled",
        "wsl.exe --status",
        "3072",
        "3000, 8000, 5432, 5433",
        "postgresql*",
        "call :build_one backend",
        "call :build_one frontend",
        "137",
        "docker stats --no-stream",
        ":cmd_stop",
        ":cmd_status",
        ":cmd_check",
    ):
        assert token in run_bat

    assert "--env-file .env.docker build backend" in run_sh
    assert "--env-file .env.docker build frontend" in run_sh
    assert "--seed-demo" in run_sh
    assert "uvicorn.exe app.main:create_app" in fallback_bat
    assert "Spoon-Fed Installation Guide" in readme
    assert "run.bat" in readme
    assert "bash run.sh" in readme

    # 8 GB setup card documents 4 GB build / 3 GB run .wslconfig, 137 handling, and fallback tools.
    for token in ("memory=4GB", "memory=3GB", "wsl --shutdown", "137", "Python 3.11", "Node.js 22", "PostgreSQL 16"):
        assert token in setup_card


def test_run_bat_generates_and_repairs_valid_env_docker(tmp_path: Path) -> None:
    run_bat_text = (REPO_ROOT / "run.bat").read_text(encoding="utf-8")
    match = re.search(
        r":ensure_env_file\r?\n\s*if defined PS_CMD \(\r?\n\s*(%PS_CMD% [^\r\n]+)",
        run_bat_text,
    )
    assert match is not None, ":ensure_env_file command missing in run.bat"
    ps_cmd = match.group(1)
    bat_file = tmp_path / "test_ensure.bat"
    bat_file.write_text(
        "@echo off\r\n"
        'cd /d "%~dp0"\r\n'
        'set "PATH=%SystemRoot%\\System32\\WindowsPowerShell\\v1.0;%SystemRoot%\\System32;%PATH%"\r\n'
        'set "PS_CMD=powershell.exe"\r\n'
        f"{ps_cmd}\r\n",
        encoding="utf-8",
    )

    env_file = tmp_path / ".env.docker"

    # 1. Seed a malformed split-line .env.docker (simulating the earlier bug) and run repair.
    env_file.write_text("# header\nPOSTGRES_PASSWORD=\ndeadbeef\n", encoding="utf-8")
    res = _run(["cmd", "/c", str(bat_file)], cwd=tmp_path)
    assert res.returncode == 2, res.stderr
    assert "Regenerated incomplete .env.docker" in res.stdout

    # 2. Verify every required secret is a single-line non-empty hex string (no split lines).
    parsed: dict[str, str] = {}
    for line in env_file.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        assert "=" in line, f"Malformed line in generated .env.docker: {line}"
        key, val = line.split("=", 1)
        parsed[key] = val

    expected_lengths = {
        "POSTGRES_PASSWORD": 48,
        "PREPAI_MIGRATOR_PASSWORD": 48,
        "PREPAI_APP_PASSWORD": 48,
        "PREPAI_PLATFORM_PASSWORD": 48,
        "JWT_SECRET_KEY": 64,
        "OTP_HMAC_SECRET": 64,
    }
    assert set(parsed.keys()) == set(expected_lengths.keys())
    for key, expected_len in expected_lengths.items():
        assert re.fullmatch(rf"[0-9a-f]{{{expected_len}}}", parsed[key]), (
            f"Unexpected format for {key}"
        )

    # 3. Verify a second invocation preserves valid .env.docker without overwriting it.
    before = env_file.read_text(encoding="utf-8")
    res2 = _run(["cmd", "/c", str(bat_file)], cwd=tmp_path)
    assert res2.returncode == 0, res2.stderr
    assert "Using existing .env.docker" in res2.stdout
    assert env_file.read_text(encoding="utf-8") == before

    # 4. Verify docker compose accepts the generated .env.docker cleanly.
    cfg = _run(
        [
            "docker",
            "compose",
            "--env-file",
            str(env_file),
            "-f",
            str(REPO_ROOT / "docker-compose.yml"),
            "config",
            "-q",
        ],
        cwd=REPO_ROOT,
    )
    assert cfg.returncode == 0, cfg.stderr


def test_docker_seed_demo_points_to_existing_catalog_seed_dir() -> None:
    seed_script = (BACKEND_DIR / "scripts" / "docker_seed_demo.py").read_text(encoding="utf-8")
    assert '"content_seeds" / "data_analyst"' in seed_script
    assert (BACKEND_DIR / "content_seeds" / "data_analyst" / "skills_v1.json").is_file()


def test_fresh_env_resets_stale_prepai_demo_volume() -> None:
    run_bat = (REPO_ROOT / "run.bat").read_text(encoding="utf-8")
    run_sh = (REPO_ROOT / "run.sh").read_text(encoding="utf-8")
    assert "prepai-demo_prepai_pgdata" in run_bat
    assert "docker compose -p prepai-demo down -v" in run_bat
    assert 'if not exist "docker-compose.yml"' in run_bat
    assert "WindowsPowerShell\\v1.0" in run_bat
    assert "prepai-demo_prepai_pgdata" in run_sh
    assert "docker compose -p prepai-demo down -v" in run_sh
    assert 'if [[ ! -f "docker-compose.yml" ]]' in run_sh


def test_run_bat_check_works_when_powershell_missing_from_path(tmp_path: Path) -> None:
    # Simulate another Windows laptop whose PATH lacks WindowsPowerShell\v1.0 and System32.
    stripped_env = {
        k: v
        for k, v in os.environ.items()
        if k.upper() != "PATH"
    }
    stripped_env["PATH"] = str(tmp_path)
    stripped_env["PREPAI_LAUNCHER_HEADLESS"] = "1"
    res = subprocess.run(
        [str(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "cmd.exe"), "/c", str(REPO_ROOT / "run.bat"), "check"],
        cwd=str(REPO_ROOT),
        env=stripped_env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert "is not recognized" not in res.stderr
    assert "CPU Virtualization..." in res.stdout
    assert "Summary:" in res.stdout


def test_run_bat_no_powershell_fallback_runs_in_cmd_mode(tmp_path: Path) -> None:
    run_bat_text = (REPO_ROOT / "run.bat").read_text(encoding="utf-8")
    assert ":ensure_env_file_cmd" in run_bat_text
    assert ":wait_health_cmd" in run_bat_text
    assert '%PS_CMD% -NoProfile -Command "exit 0"' in run_bat_text

    # Simulate a Windows laptop where PowerShell exists/is set, fails at runtime,
    # and run.bat automatically falls back to pure cmd mode.
    target = 'if defined PS_CMD (\n    %PS_CMD% -NoProfile -Command "exit 0" >nul 2>&1'
    assert target in run_bat_text
    patched = run_bat_text.replace(
        target,
        'set "PS_CMD=failing_ps_stub_cmd"\n' + target,
        1,
    )
    copy_bat = tmp_path / "run_nops.bat"
    copy_bat.write_text(patched, encoding="utf-8")
    # Create dummy docker-compose.yml so folder guard passes and :cmd_check executes.
    (tmp_path / "docker-compose.yml").write_text("services: {}\n", encoding="utf-8")
    env = dict(os.environ)
    env["PREPAI_LAUNCHER_HEADLESS"] = "1"
    res = subprocess.run(
        [str(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "cmd.exe"), "/c", str(copy_bat), "check"],
        cwd=str(tmp_path),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert "is not recognized" not in res.stderr
    assert "PowerShell is not installed/enabled on this PC" in res.stdout
    assert res.returncode in (0, 1)
