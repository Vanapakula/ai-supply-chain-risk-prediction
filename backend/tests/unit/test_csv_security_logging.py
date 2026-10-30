"""T-UNIT-006/007 CSV validation & escaping, T-UNIT-008 persona/roles, T-UNIT-009 logging."""

from __future__ import annotations

import json
import logging

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.config import Settings
from app.logging_config import JsonFormatter, new_request_id, request_id_var
from app.security import current_user, require_roles
from app.services import csv_import

HEADER = (
    "shipment_id,supplier_id,origin_region,destination,product_category,transport_mode,"
    "order_date,expected_date,actual_date,status,quantity,is_cold_chain\n"
)
GOOD = "NEW-0001,SUP-001,US-W,Seattle DC (synthetic),packaging,road,2026-09-10,2026-09-18,,in_transit,10,false\n"


def _errors(db: Session, settings: Settings, body: str) -> list[tuple[int, str]]:
    parsed = csv_import.parse(HEADER + body, db, settings)
    return [(e.row, e.column) for e in parsed.errors]


def test_t_unit_006_valid_row_accepted(db: Session, settings: Settings) -> None:
    parsed = csv_import.parse(HEADER + GOOD, db, settings)
    assert parsed.errors == [] and len(parsed.valid_rows) == 1
    assert parsed.valid_rows[0]["source"] == "csv_import"


@pytest.mark.parametrize(
    ("row", "column"),
    [
        (GOOD.replace("2026-09-10", "10/09/2026"), "order_date"),
        (GOOD.replace("2026-09-18", "2026-09-01"), "expected_date"),
        (GOOD.replace("SUP-001", "SUP-999"), "supplier_id"),
        (GOOD.replace(",road,", ",boat,"), "transport_mode"),
        (GOOD.replace(",10,", ",-3,"), "quantity"),
        (GOOD.replace("US-W", "MARS"), "origin_region"),
        (GOOD.replace(",false", ",perhaps"), "is_cold_chain"),
        (GOOD.replace("in_transit", "delivered"), "actual_date"),
        (
            GOOD.replace("2026-09-10", "2026-12-01").replace("2026-09-18", "2026-12-09"),
            "order_date",
        ),
        (GOOD.replace("NEW-0001", "SHP-00001"), "shipment_id"),
    ],
)
def test_t_unit_006_row_rules(db: Session, settings: Settings, row: str, column: str) -> None:
    assert (1, column) in _errors(db, settings, row)


def test_t_unit_006_duplicate_in_file(db: Session, settings: Settings) -> None:
    assert (2, "shipment_id") in _errors(db, settings, GOOD + GOOD)


def test_t_unit_006_missing_columns(db: Session, settings: Settings) -> None:
    with pytest.raises(csv_import.ImportFileError) as exc:
        csv_import.parse("shipment_id,supplier_id\nA,B\n", db, settings)
    assert exc.value.code == "missing_columns" and exc.value.status_code == 422


def test_file_checks(settings: Settings) -> None:
    with pytest.raises(csv_import.ImportFileError) as exc:
        csv_import.decode(b"x", settings, "data.xlsx")
    assert exc.value.status_code == 415
    with pytest.raises(csv_import.ImportFileError) as exc:
        csv_import.decode(b"\xff\xfe\x00bad", settings, "data.csv")
    assert exc.value.code == "invalid_encoding"
    with pytest.raises(csv_import.ImportFileError) as exc:
        csv_import.decode(b"a" * (settings.max_upload_bytes + 1), settings, "big.csv")
    assert exc.value.status_code == 413


@pytest.mark.parametrize("prefix", ["=", "+", "-", "@", "\t", "\r"])
def test_t_unit_007_injection_escaped(prefix: str) -> None:
    assert csv_import.escape_cell(prefix + "SUM(A1)").startswith("'")


def test_t_unit_007_plain_values_untouched() -> None:
    assert csv_import.escape_cell("SUP-001") == "SUP-001"


def test_safe_filename_strips_paths() -> None:
    assert csv_import.safe_filename("../../etc/passwd.csv") == "passwd.csv"
    assert "/" not in csv_import.safe_filename("a/b\\c.csv")


def test_t_unit_008_persona_allow_list() -> None:
    assert current_user(None).persona == "viewer"
    assert current_user("planner").persona == "planner"
    with pytest.raises(HTTPException) as exc:
        current_user("root")
    assert exc.value.status_code == 401


@pytest.mark.parametrize(
    ("persona", "allowed"),
    [
        ("demo_admin", True),
        ("analyst", True),
        ("planner", False),
        ("risk_manager", False),
        ("viewer", False),
    ],
)
def test_t_unit_008_role_matrix_for_import(persona: str, allowed: bool) -> None:
    check = require_roles("analyst", "demo_admin")
    user = current_user(None if persona == "viewer" else persona)
    if allowed:
        check(user)
    else:
        with pytest.raises(HTTPException) as exc:
            check(user)
        assert exc.value.status_code == 403


def test_t_unit_009_json_log_fields() -> None:
    token = request_id_var.set("req-123")
    try:
        record = logging.LogRecord("scrisk.http", logging.INFO, __file__, 1, "request", None, None)
        record.method, record.path, record.status, record.duration_ms = "GET", "/api/x", 200, 1.5
        payload = json.loads(JsonFormatter().format(record))
    finally:
        request_id_var.reset(token)
    assert payload["request_id"] == "req-123"
    assert {"ts", "level", "method", "path", "status", "duration_ms"} <= set(payload)


def test_request_id_sanitised() -> None:
    assert new_request_id("abc-123") == "abc-123"
    assert new_request_id("bad id; drop") != "bad id; drop"
    assert len(new_request_id(None)) == 32
