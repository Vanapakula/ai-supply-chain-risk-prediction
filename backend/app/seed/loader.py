"""Load synthetic seed data and fixture events into an empty schema (FR-019)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import delete, insert, text
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import (
    ALL_TABLES_DELETE_ORDER,
    ExternalEvent,
    Observation,
    Shipment,
    Supplier,
    SupplierRelationship,
)
from app.seed.generator import generate
from app.services import audit
from app.services.dataset import record_dataset
from app.services.signals.base import SignalEvent
from app.services.signals.fixture import FixtureSignalProvider


@dataclass
class SeedCounts:
    suppliers: int
    relationships: int
    shipments: int
    observations: int
    events: int


def clear_all(session: Session) -> None:
    """Delete every row (FK-safe order). Schema is untouched — migrations own it.

    On PostgreSQL the identity sequences are restarted too, so a reset yields the same ids every
    time (SQLite restarts rowids on its own once a table is empty).
    """
    bind = session.get_bind()
    if bind.dialect.name == "postgresql":
        names = ", ".join(f'"{m.__tablename__}"' for m in ALL_TABLES_DELETE_ORDER)
        session.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))
        return
    for model in ALL_TABLES_DELETE_ORDER:
        session.execute(delete(model))


def event_row(ev: SignalEvent, fetched_at: datetime) -> dict[str, object]:
    return {
        "id": ev.id,
        "event_date": ev.event_date,
        "end_date": ev.end_date,
        "region": ev.region,
        "event_type": ev.event_type,
        "severity": ev.severity,
        "title": ev.title,
        "description": ev.description,
        "source_label": ev.source_label,
        "source": ev.source,
        "is_synthetic": ev.is_synthetic,
        "fetched_at": fetched_at,
    }


def load_seed(session: Session, settings: Settings) -> SeedCounts:
    as_of = settings.demo_as_of_date
    events = FixtureSignalProvider().fetch_events(as_of)
    data = generate(settings.seed, as_of, events)
    now = audit.now_utc()
    session.execute(insert(Supplier), data.suppliers)
    session.execute(insert(SupplierRelationship), data.relationships)
    session.execute(insert(ExternalEvent), [event_row(e, now) for e in events])
    session.execute(insert(Shipment), data.shipments)
    if data.observations:
        session.execute(insert(Observation), data.observations)
    counts = {
        "suppliers": len(data.suppliers),
        "relationships": len(data.relationships),
        "shipments": len(data.shipments),
        "observations": len(data.observations),
        "events": len(events),
    }
    record_dataset(
        session,
        name=f"Synthetic seed (seed {settings.seed})",
        source_label="Deterministic synthetic generator — backend/app/seed/generator.py",
        license="Synthetic; no licence restrictions",
        is_synthetic=True,
        as_of=as_of,
        counts=counts,
    )
    return SeedCounts(
        len(data.suppliers),
        len(data.relationships),
        len(data.shipments),
        len(data.observations),
        len(events),
    )
