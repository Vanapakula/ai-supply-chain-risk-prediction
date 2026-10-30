"""T-CON-001…004 and migration check — the checked contract and prohibited operations."""

from __future__ import annotations

import json
import re
from pathlib import Path

from fastapi.routing import APIRoute
from sqlalchemy import create_engine, inspect

from app.db import Base
from app.main import create_app
from scripts.export_openapi import render
from tests.conftest import migrate

CONTRACT = Path(__file__).resolve().parents[3] / "docs" / "openapi.json"
PROHIBITED = re.compile(
    r"(^|[-_/{])(order|orders|purchase|buy|pay|payment|switch|contract|cancel|deactivate|send|email)($|[-_/}])",
    re.I,
)
CAMEL_PROHIBITED = re.compile(
    r"(Order|Purchase|Buy|Pay|Payment|Switch|Contract|Cancel|Deactivate|Send|Email)"
)


def test_t_con_001_schema_matches_checked_contract() -> None:
    assert json.loads(render()) == json.loads(CONTRACT.read_text()), (
        "run `make openapi` and review the diff"
    )


def test_t_con_002_no_prohibited_operations() -> None:
    spec = json.loads(CONTRACT.read_text())
    for path, ops in spec["paths"].items():
        assert not PROHIBITED.search(path), path
        for op in ops.values():
            assert not CAMEL_PROHIBITED.search(op["operationId"]), op["operationId"]


def test_t_con_003_every_api_route_checks_persona() -> None:
    app = create_app()
    for route in app.routes:
        if isinstance(route, APIRoute) and route.path.startswith("/api"):
            calls = {d.call.__name__ for d in route.dependant.dependencies if d.call}
            assert "current_user" in calls, route.path


def test_t_con_004_design_brief_endpoints_exist() -> None:
    spec = json.loads(CONTRACT.read_text())["paths"]
    expected = {
        ("get", "/api/health"),
        ("get", "/api/ready"),
        ("get", "/api/meta"),
        ("get", "/api/dashboard/summary"),
        ("get", "/api/suppliers"),
        ("get", "/api/suppliers/{supplier_id}"),
        ("get", "/api/suppliers/{supplier_id}/trend"),
        ("get", "/api/shipments"),
        ("get", "/api/shipments/{shipment_id}"),
        ("get", "/api/alerts"),
        ("get", "/api/alerts/{alert_id}"),
        ("patch", "/api/alerts/{alert_id}"),
        ("post", "/api/alerts/{alert_id}/notes"),
        ("get", "/api/audit"),
        ("get", "/api/network"),
        ("get", "/api/anomalies"),
        ("get", "/api/signals/events"),
        ("get", "/api/signals/status"),
        ("post", "/api/signals/refresh"),
        ("get", "/api/model/current"),
        ("get", "/api/model/evaluation"),
        ("post", "/api/imports/shipments"),
        ("get", "/api/imports/{batch_id}"),
        ("get", "/api/imports/{batch_id}/errors.csv"),
        ("get", "/api/imports/template.csv"),
        ("post", "/api/admin/reset"),
        ("post", "/api/admin/signals/outage"),
    }
    actual = {(m, p) for p, ops in spec.items() for m in ops}
    assert expected <= actual


def test_migration_matches_models(tmp_path: Path) -> None:
    """T-API-022 (part): `alembic upgrade head` on an empty DB yields every ORM table and column."""
    migrate(tmp_path)
    insp = inspect(create_engine(f"sqlite:///{tmp_path / 'app.db'}"))
    for table in Base.metadata.sorted_tables:
        cols = {c["name"] for c in insp.get_columns(table.name)}
        assert cols == {c.name for c in table.columns}, table.name
