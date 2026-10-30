"""Shared fixtures: a migrated + reset template DB built once, copied per test."""

from __future__ import annotations

import shutil
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app import db as db_module
from app.config import BACKEND_DIR, Settings, get_settings
from app.ml import registry
from app.services.signals import service as signals

PERSONA_HEADERS = {
    p: {"X-Demo-User": p} for p in ("planner", "analyst", "risk_manager", "demo_admin")
}


def _point_env(monkeypatch: pytest.MonkeyPatch, workdir: Path) -> None:
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{workdir / 'app.db'}")
    monkeypatch.setenv("ARTIFACTS_DIR", str(workdir / "artifacts"))
    monkeypatch.setenv("EXTERNAL_SIGNALS_MODE", "fixture")
    get_settings.cache_clear()
    db_module.reset_engine()
    registry.clear_cache()
    signals.reset_state()


def migrate(workdir: Path) -> None:
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{workdir / 'app.db'}")
    command.upgrade(cfg, "head")


@pytest.fixture(scope="session")
def template_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    from app.services.demo import reset_demo

    workdir = tmp_path_factory.mktemp("template")
    mp = pytest.MonkeyPatch()
    try:
        _point_env(mp, workdir)
        migrate(workdir)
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
def workdir(template_dir: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    shutil.copy(template_dir / "app.db", tmp_path / "app.db")
    shutil.copytree(template_dir / "artifacts", tmp_path / "artifacts")
    _point_env(monkeypatch, tmp_path)
    yield tmp_path
    db_module.reset_engine()
    get_settings.cache_clear()
    registry.clear_cache()
    signals.reset_state()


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
