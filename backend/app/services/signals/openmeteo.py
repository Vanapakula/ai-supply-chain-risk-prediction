"""Optional live weather adapter using Open-Meteo (no API key) — FR-025, ADR-010.

Converts daily precipitation / wind forecasts per region into weather events. Used only when
EXTERNAL_SIGNALS_MODE=live; any failure raises SignalProviderError and the service falls back
to fixtures. Live events are dated by the wall clock, so with the fixed demo as-of date they are
listed but do not change scores (documented limitation).
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any

import httpx

from app.constants import REGIONS
from app.services.signals.base import SignalEvent, SignalProviderError


def _severity(precip_mm: float, wind_kmh: float) -> int:
    sev = 0
    if precip_mm >= 100:
        sev = 4
    elif precip_mm >= 50:
        sev = 3
    elif precip_mm >= 25:
        sev = 2
    if wind_kmh >= 118:
        sev = max(sev, 5)
    elif wind_kmh >= 90:
        sev = max(sev, 4)
    elif wind_kmh >= 60:
        sev = max(sev, 3)
    return sev


def parse_daily(region: str, payload: dict[str, Any]) -> list[SignalEvent]:
    try:
        daily = payload["daily"]
        days = [date.fromisoformat(str(d)) for d in daily["time"]]
        precip = [float(v or 0) for v in daily["precipitation_sum"]]
        wind = [float(v or 0) for v in daily["wind_speed_10m_max"]]
    except (KeyError, TypeError, ValueError) as exc:
        raise SignalProviderError(f"unexpected Open-Meteo payload: {exc}") from exc
    if not len(days) == len(precip) == len(wind):
        raise SignalProviderError("Open-Meteo arrays have different lengths")
    out = []
    for d, p, w in zip(days, precip, wind, strict=True):
        sev = _severity(p, w)
        if sev == 0:
            continue
        out.append(
            SignalEvent(
                id=f"LIVE-{region}-{d:%Y%m%d}",
                event_date=d,
                end_date=d,
                region=region,
                event_type="weather",
                severity=sev,
                title=f"Forecast: {p:.0f} mm rain, wind {w:.0f} km/h in {REGIONS[region].name}",
                description="Derived from an Open-Meteo daily forecast by a simple threshold rule.",
                source_label="Open-Meteo forecast (live)",
                source="live_weather",
                is_synthetic=False,
            )
        )
    return out


class OpenMeteoSignalProvider:
    name = "open-meteo"
    mode = "live"

    def __init__(
        self, base_url: str, timeout: float, transport: httpx.BaseTransport | None = None
    ) -> None:
        self.base_url, self.timeout, self.transport = base_url, timeout, transport

    def fetch_events(self, as_of: date) -> list[SignalEvent]:
        del as_of  # live forecasts are always "now"
        events: list[SignalEvent] = []
        try:
            with httpx.Client(timeout=self.timeout, transport=self.transport) as client:
                for code, region in REGIONS.items():
                    resp = client.get(
                        self.base_url,
                        params={
                            "latitude": region.lat,
                            "longitude": region.lon,
                            "daily": "precipitation_sum,wind_speed_10m_max",
                            "timezone": "UTC",
                            "forecast_days": 3,
                        },
                    )
                    resp.raise_for_status()
                    events.extend(parse_daily(code, resp.json()))
        except (httpx.HTTPError, ValueError) as exc:
            raise SignalProviderError(f"Open-Meteo request failed: {type(exc).__name__}") from exc
        return events


def utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None, microsecond=0)
