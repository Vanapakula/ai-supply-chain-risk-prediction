"""Offline fixture provider — the default external-signal source (ADR-010, DR-005)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from app.constants import REGIONS, EventType
from app.services.signals.base import SignalEvent, SignalProviderError

FIXTURE_PATH = Path(__file__).resolve().parents[3] / "data" / "fixtures" / "external_events.json"
_EVENT_TYPES = {e.value for e in EventType}


def _parse_event(raw: dict[str, Any]) -> SignalEvent:
    try:
        event_date = date.fromisoformat(str(raw["event_date"]))
        end_raw = raw.get("end_date")
        end_date = date.fromisoformat(str(end_raw)) if end_raw else None
        severity = int(raw["severity"])
        region = str(raw["region"])
        event_type = str(raw["event_type"])
    except (KeyError, TypeError, ValueError) as exc:
        raise SignalProviderError(f"malformed fixture event: {exc}") from exc
    if region not in REGIONS or event_type not in _EVENT_TYPES or not 1 <= severity <= 5:
        raise SignalProviderError(f"fixture event {raw.get('id')} has invalid fields")
    if end_date is not None and end_date < event_date:
        raise SignalProviderError(f"fixture event {raw.get('id')} ends before it starts")
    return SignalEvent(
        id=str(raw["id"]),
        event_date=event_date,
        end_date=end_date,
        region=region,
        event_type=event_type,
        severity=severity,
        title=str(raw["title"])[:160],
        description=str(raw.get("description", ""))[:1000],
        source_label=str(raw["source_label"])[:120],
        source="fixture",
        is_synthetic=True,
    )


def load_fixture_events(path: Path = FIXTURE_PATH) -> list[SignalEvent]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SignalProviderError(f"cannot read fixture {path.name}: {exc}") from exc
    return [_parse_event(e) for e in payload.get("events", [])]


class FixtureSignalProvider:
    name = "fixture"
    mode = "fixture"

    def __init__(self, path: Path = FIXTURE_PATH) -> None:
        self.path = path

    def fetch_events(self, as_of: date) -> list[SignalEvent]:
        return [e for e in load_fixture_events(self.path) if e.event_date <= as_of]
