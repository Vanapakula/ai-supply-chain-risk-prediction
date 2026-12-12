"""Shared fixtures.

SQLite (default): a migrated + reset template database is built once per session and the file
is copied for every test.

PostgreSQL (``TEST_DATABASE_URL=postgresql+psycopg://user@localhost:5432/scrisk_test``): the
template is built once in ``<db>_template`` and every test gets a fresh ``CREATE DATABASE …
TEMPLATE …`` copy, which PostgreSQL does in milliseconds. Artifacts are still copied per test.
"""

from __future__ import annotations

import os
import shutil
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app import db as db_module
from app.config import BACKEND_DIR, Settings, get_settings
from app.ml import registry
from app.services.signals import service as signals

PERSONA_HEADERS = {
    p: {"X-Demo-User": p} for p in ("planner", "analyst", "risk_manager", "demo_admin")
}
PG_URL = os.environ.get("TEST_DATABASE_URL", "")
USING_POSTGRES = PG_URL.startswith("postgresql")


def _point_env(monkeypatch: pytest.MonkeyPatch, workdir: Path, db_url: str) -> None:
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("ARTIFACTS_DIR", str(workdir / "artifacts"))
    monkeypatch.setenv("EXTERNAL_SIGNALS_MODE", "fixture")
    get_settings.cache_clear()
    db_module.reset_engine()
    registry.clear_cache()
    signals.reset_state()


def migrate(workdir: Path, db_url: str | None = None) -> None:
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url or f"sqlite:///{workdir / 'app.db'}")
    command.upgrade(cfg, "head")


# ----------------------------------------------------------------------------- PostgreSQL


def _pg_admin_url() -> str:
    return str(make_url(PG_URL).set(database="postgres"))


def _pg_url(name: str) -> str:
    return str(make_url(PG_URL).set(database=name))


def _pg_recreate(name: str, template: str | None = None) -> None:
    engine = create_engine(_pg_admin_url(), isolation_level="AUTOCOMMIT")
    with engine.connect() as conn:
        conn.execute(
            text(
                "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                "WHERE datname = :n AND pid <> pg_backend_pid()"
            ),
            {"n": name},
        )
        conn.execute(text(f'DROP DATABASE IF EXISTS "{name}"'))
        conn.execute(
            text(f'CREATE DATABASE "{name}"' + (f' TEMPLATE "{template}"' if template else ""))
        )
    engine.dispose()


# ----------------------------------------------------------------------------- fixtures


@pytest.fixture(scope="session")
def template_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    from app.services.demo import reset_demo

    workdir = tmp_path_factory.mktemp("template")
    mp = pytest.MonkeyPatch()
    try:
        if USING_POSTGRES:
            name = make_url(PG_URL).database or "scrisk_test"
            _pg_recreate(f"{name}_template")
            url = _pg_url(f"{name}_template")
            migrate(workdir, url)
        else:
            url = f"sqlite:///{workdir / 'app.db'}"
            migrate(workdir)
        _point_env(mp, workdir, url)
        session = db_module.get_session_factory()()
        reset_demo(session, get_settings(), actor="test")
        session.commit()
        session.close()
        db_module.reset_engine()
    finally:
        mp.undo()
        get_settings.cache_clear()
    return workdir


@pytest.fixture
def workdir(
    template_dir: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    request: pytest.FixtureRequest,
) -> Iterator[Path]:
    shutil.copytree(template_dir / "artifacts", tmp_path / "artifacts")
    if USING_POSTGRES:
        base = make_url(PG_URL).database or "scrisk_test"
        name = f"{base}_t{abs(hash(request.node.nodeid)) % 10**8}"
        _pg_recreate(name, template=f"{base}_template")
        url = _pg_url(name)
    else:
        shutil.copy(template_dir / "app.db", tmp_path / "app.db")
        url = f"sqlite:///{tmp_path / 'app.db'}"
    _point_env(monkeypatch, tmp_path, url)
    yield tmp_path
    db_module.reset_engine()
    get_settings.cache_clear()
    registry.clear_cache()
    signals.reset_state()
    if USING_POSTGRES:
        engine = create_engine(_pg_admin_url(), isolation_level="AUTOCOMMIT")
        with engine.connect() as conn:
            conn.execute(
                text(
                    "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                    "WHERE datname = :n AND pid <> pg_backend_pid()"
                ),
                {"n": name},
            )
            conn.execute(text(f'DROP DATABASE IF EXISTS "{name}"'))
        engine.dispose()


@pytest.fixture
def settings(workdir: Path) -> Settings:
    return get_settings()


@pytest.fixture
def db(workdir: Path) -> Iterator[Session]:
    session = db_module.get_session_factory()()
    yield session
    session.close()


@pytest.fixture
def client(workdir: Path) -> TestClient:
    from app.main import create_app

    return TestClient(create_app(), raise_server_exceptions=False)
