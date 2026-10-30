"""Signal refresh, health status, fallback and simulated outage (FR-011, NFR-004/011)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import ExternalEvent
from app.seed.loader import event_row
from app.services import audit
from app.services.signals.base import SignalProvider, SignalProviderError
from app.services.signals.fixture import FixtureSignalProvider
from app.services.signals.openmeteo import OpenMeteoSignalProvider, utcnow


@dataclass
class SignalState:
    simulated_outage: bool = False
    status: str = "healthy"
    fallback_active: bool = False
    last_refresh_at: datetime | None = None
    last_error: str | None = None


STATE = SignalState()


def reset_state() -> None:
    global STATE
    STATE = SignalState()


def primary_provider(settings: Settings) -> SignalProvider:
    if settings.external_signals_mode == "live":
        return OpenMeteoSignalProvider(
            settings.open_meteo_base_url, settings.external_timeout_seconds
        )
    return FixtureSignalProvider()


def status_dict(session: Session, settings: Settings) -> dict[str, object]:
    provider = primary_provider(settings)
    count = session.scalar(select(func.count()).select_from(ExternalEvent)) or 0
    degraded = STATE.simulated_outage or STATE.status == "degraded"
    return {
        "mode": settings.external_signals_mode,
        "provider": provider.name,
        "status": "degraded" if degraded else "healthy",
        "fallback_active": STATE.fallback_active or STATE.simulated_outage,
        "simulated_outage": STATE.simulated_outage,
        "last_refresh_at": STATE.last_refresh_at,
        "last_error": STATE.last_error
        or ("Simulated outage: external provider unreachable." if STATE.simulated_outage else None),
        "event_count": int(count),
    }


def refresh(
    session: Session,
    settings: Settings,
    *,
    actor: str,
    request_id: str | None,
    provider: SignalProvider | None = None,
) -> tuple[int, int]:
    """Fetch from the primary provider; on any failure fall back to fixtures (never raises)."""
    primary = provider or primary_provider(settings)
    as_of = settings.demo_as_of_date
    try:
        if STATE.simulated_outage:
            raise SignalProviderError("simulated outage")
        events = primary.fetch_events(as_of)
        STATE.status, STATE.fallback_active, STATE.last_error = "healthy", False, None
    except SignalProviderError as exc:
        STATE.status, STATE.fallback_active = "degraded", True
        STATE.last_error = str(exc)[:200]
        try:
            events = FixtureSignalProvider().fetch_events(as_of)
        except SignalProviderError:
            events = []  # keep last good events in the DB
    now = utcnow()
    STATE.last_refresh_at = now
    upserted = 0
    for ev in events:
        row = event_row(ev, now)
        stmt = sqlite_insert(ExternalEvent).values(**row)
        stmt = stmt.on_conflict_do_update(
            index_elements=["id"], set_={k: v for k, v in row.items() if k != "id"}
        )
        session.execute(stmt)
        upserted += 1
    audit.record(
        session,
        actor=actor,
        action="signals.refreshed",
        details={
            "mode": settings.external_signals_mode,
            "status": "degraded" if STATE.fallback_active else "healthy",
            "fallback_active": STATE.fallback_active,
            "fetched": len(events),
            "upserted": upserted,
        },
        request_id=request_id,
    )
    return len(events), upserted


def set_outage(session: Session, enabled: bool, *, actor: str, request_id: str | None) -> None:
    STATE.simulated_outage = enabled
    if not enabled:
        STATE.status, STATE.fallback_active, STATE.last_error = "healthy", False, None
    else:
        STATE.status, STATE.fallback_active = "degraded", True
    audit.record(
        session,
        actor=actor,
        action="signals.outage_toggled",
        details={"enabled": enabled},
        request_id=request_id,
    )
