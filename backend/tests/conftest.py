"""Shared pytest setup forcing test suite against isolated prepai_test DB."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from dotenv import load_dotenv


BACKEND_DIR = Path(__file__).resolve().parents[1]
ENV_TEST_PATH = BACKEND_DIR / ".env.test"
if ENV_TEST_PATH.exists():
    load_dotenv(ENV_TEST_PATH, override=True)
    os.environ["APP_ENV"] = "test"


@pytest.fixture(autouse=True, scope="session")
def _clear_settings_cache_for_tests() -> None:
    from alembic import command
    from alembic.config import Config
    from app.core.config import get_settings

    get_settings.cache_clear()
    settings = get_settings()
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", settings.migration_database_url)
    command.upgrade(cfg, "head")
