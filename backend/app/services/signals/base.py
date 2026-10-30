"""External signal provider interface (ADR-010)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Protocol


class SignalProviderError(Exception):
    """Raised when a provider cannot return events (network, timeout, bad payload)."""


@dataclass(frozen=True)
class SignalEvent:
    id: str
    event_date: date
    end_date: date | None
    region: str
    event_type: str
    severity: int
    title: str
    description: str
    source_label: str
    source: str  # "fixture" | "live_weather"
    is_synthetic: bool


class SignalProvider(Protocol):
    name: str
    mode: str

    def fetch_events(self, as_of: date) -> list[SignalEvent]:
        """Return events known on or before ``as_of``. Raise SignalProviderError on failure."""
        ...
