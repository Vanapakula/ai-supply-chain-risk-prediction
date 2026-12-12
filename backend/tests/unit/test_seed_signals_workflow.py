"""T-UNIT-010/011 seed quality & determinism, T-UNIT-012/013 signals, T-UNIT-014 alert workflow."""

from __future__ import annotations

import hashlib
import json
from datetime import date

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import Alert, AuditEvent
from app.seed.generator import DEMO_SUPPLIER_ID, DEMO_UPSTREAM_ID, generate
from app.services import alerts as wf
from app.services.signals import service as signals
from app.services.signals.base import SignalProviderError
from app.services.signals.fixture import FixtureSignalProvider, load_fixture_events
from app.services.signals.openmeteo import OpenMeteoSignalProvider, parse_daily

AS_OF = date(2026, 9, 30)


@pytest.fixture(scope="module")
def seed() -> object:
    return generate(42, AS_OF, FixtureSignalProvider().fetch_events(AS_OF))


def test_t_unit_010_seed_quality(seed: object) -> None:
    data = seed  # type: ignore[assignment]
    ids = [s["id"] for s in data.shipments]  # type: ignore[attr-defined]
    assert len(ids) == len(set(ids))
    sup_ids = {s["id"] for s in data.suppliers}  # type: ignore[attr-defined]
    assert {DEMO_SUPPLIER_ID, DEMO_UPSTREAM_ID} <= sup_ids
    assert all(s["supplier_id"] in sup_ids for s in data.shipments)  # type: ignore[attr-defined]
    delivered = [s for s in data.shipments if s["status"] == "delivered"]  # type: ignore[attr-defined]
    for s in data.shipments:  # type: ignore[attr-defined]
        assert s["expected_date"] >= s["order_date"]
        assert (s["actual_date"] is not None) == (s["status"] == "delivered")
        assert s["is_synthetic"] is True and s["source"] == "synthetic_seed"
    rate = sum((s["actual_date"] - s["expected_date"]).days > 2 for s in delivered) / len(delivered)
    assert 0.10 <= rate <= 0.35
    assert any(
        r["source_supplier_id"] == DEMO_UPSTREAM_ID and r["target_supplier_id"] == DEMO_SUPPLIER_ID
        for r in data.relationships
    )  # type: ignore[attr-defined]
    assert all(s["name"] and s["is_synthetic"] for s in data.suppliers)  # type: ignore[attr-defined]


def _digest(data: object) -> str:
    payload = {
        k: getattr(data, k) for k in ("suppliers", "relationships", "shipments", "observations")
    }
    return hashlib.sha256(json.dumps(payload, default=str, sort_keys=True).encode()).hexdigest()


def test_t_unit_011_seed_is_deterministic(seed: object) -> None:
    again = generate(42, AS_OF, FixtureSignalProvider().fetch_events(AS_OF))
    assert _digest(seed) == _digest(again)
    assert _digest(generate(7, AS_OF, FixtureSignalProvider().fetch_events(AS_OF))) != _digest(seed)


def test_t_unit_012_fixture_events_valid_and_labelled() -> None:
    events = load_fixture_events()
    assert len(events) >= 20
    assert all(
        e.source == "fixture" and e.is_synthetic and "synthetic" in e.title.lower() for e in events
    )
    assert any(
        e.id == "EVT-SCN-CNE-PORT" and e.region == "CN-E" and e.severity == 4 for e in events
    )
    assert all(e.event_date <= AS_OF for e in FixtureSignalProvider().fetch_events(AS_OF))


def _payload(precip: float, wind: float) -> dict[str, object]:
    return {
        "daily": {
            "time": ["2026-10-01"],
            "precipitation_sum": [precip],
            "wind_speed_10m_max": [wind],
        }
    }


def test_t_unit_013_openmeteo_parses_success() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=_payload(120, 20))

    provider = OpenMeteoSignalProvider(
        "https://example.invalid/v1", 1, transport=httpx.MockTransport(handler)
    )
    events = provider.fetch_events(AS_OF)
    assert len(events) == 8 and all(e.severity == 4 and e.source == "live_weather" for e in events)
    assert parse_daily("CN-E", _payload(0, 10)) == []


@pytest.mark.parametrize("mode", ["timeout", "http500", "malformed"])
def test_t_unit_013_openmeteo_failures_raise(mode: str) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if mode == "timeout":
            raise httpx.ReadTimeout("slow", request=request)
        if mode == "http500":
            return httpx.Response(500)
        return httpx.Response(200, json={"daily": {"time": ["x"]}})

    provider = OpenMeteoSignalProvider(
        "https://example.invalid/v1", 1, transport=httpx.MockTransport(handler)
    )
    with pytest.raises(SignalProviderError):
        provider.fetch_events(AS_OF)


def test_t_unit_013_failure_falls_back_to_fixture(db: Session, settings: Settings) -> None:
    class Broken:
        name, mode = "broken", "live"

        def fetch_events(self, as_of: date) -> list[object]:
            raise SignalProviderError("down")

    fetched, _ = signals.refresh(db, settings, actor="analyst", request_id=None, provider=Broken())  # type: ignore[arg-type]
    status = signals.status_dict(db, settings)
    assert fetched > 0 and status["status"] == "degraded" and status["fallback_active"] is True


def _alert(db: Session, band: str = "high") -> Alert:
    alert = db.scalars(select(Alert).where(Alert.status == "open")).first()
    assert alert is not None
    alert.band = band
    return alert


def test_t_unit_014_transition_table(db: Session) -> None:
    alert = _alert(db)
    assert set(wf.allowed_transitions(alert, "planner")) == {"in_review", "resolved", "dismissed"}
    assert wf.allowed_transitions(alert, "demo_admin") == []
    alert.status = "resolved"
    assert wf.allowed_transitions(alert, "planner") == []
    assert wf.allowed_transitions(alert, "risk_manager") == ["open"]


def test_t_unit_014_escalated_needs_risk_manager_to_close(db: Session) -> None:
    alert = _alert(db)
    alert.action = "escalate"
    assert "resolved" not in wf.allowed_transitions(alert, "analyst")
    assert "resolved" in wf.allowed_transitions(alert, "risk_manager")


def test_t_unit_014_mitigate_rules(db: Session) -> None:
    alert = _alert(db)
    assert "mitigate" not in wf.allowed_actions("analyst")
    with pytest.raises(wf.WorkflowError) as exc:
        wf.apply_review(
            db, alert, wf.AlertChange(version=alert.version, action="mitigate"), "planner", None
        )
    assert exc.value.code == "note_required"
    wf.apply_review(
        db,
        alert,
        wf.AlertChange(version=alert.version, action="mitigate", note="Plan: call supplier."),
        "planner",
        None,
    )
    assert alert.action == "mitigate"
    actions = [
        a.action
        for a in db.scalars(select(AuditEvent).where(AuditEvent.entity_id == str(alert.id)))
    ]
    assert "alert.updated" in actions and "alert.note_added" in actions


def test_t_unit_014_dismiss_high_needs_note_and_invalid_transition(db: Session) -> None:
    alert = _alert(db, band="critical")
    with pytest.raises(wf.WorkflowError) as exc:
        wf.apply_review(
            db, alert, wf.AlertChange(version=alert.version, status="dismissed"), "planner", None
        )
    assert exc.value.code == "note_required"
    alert.status = "resolved"
    with pytest.raises(wf.WorkflowError) as exc:
        wf.apply_review(
            db,
            alert,
            wf.AlertChange(version=alert.version, status="in_review"),
            "risk_manager",
            None,
        )
    assert exc.value.code == "invalid_transition"


def test_owner_validation_and_no_changes(db: Session) -> None:
    alert = _alert(db)
    with pytest.raises(wf.WorkflowError) as exc:
        wf.apply_review(db, alert, wf.AlertChange(version=alert.version), "planner", None)
    assert exc.value.code == "no_changes"
    wf.apply_review(
        db,
        alert,
        wf.AlertChange(version=alert.version, owner=None, owner_set=True, status="in_review"),
        "planner",
        None,
    )
    assert alert.status == "in_review"
