"""Deterministic demo reset: wipe rows → seed → train → score → alerts (FR-019)."""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.ml.train import train_and_register
from app.models import Alert, RiskAssessment
from app.seed.loader import clear_all, load_seed
from app.services import audit
from app.services.scoring import rescore_all
from app.services.signals import service as signals


@dataclass
class ResetResult:
    as_of_date: str
    suppliers: int
    shipments: int
    observations: int
    events: int
    assessments: int
    alerts: int
    model_version: str
    duration_seconds: float


def reset_demo(
    session: Session,
    settings: Settings,
    *,
    actor: str = "system",
    request_id: str | None = None,
    train: bool = True,
) -> ResetResult:
    start = time.perf_counter()
    clear_all(session)
    counts = load_seed(session, settings)
    session.flush()
    signals.reset_state()
    version = ""
    if train:
        version = train_and_register(session, settings).version
        rescore_all(session, settings, actor="system", request_id=request_id)
    assessments = (
        session.scalar(
            select(func.count())
            .select_from(RiskAssessment)
            .where(RiskAssessment.is_current.is_(True))
        )
        or 0
    )
    alerts = session.scalar(select(func.count()).select_from(Alert)) or 0
    result = ResetResult(
        as_of_date=settings.demo_as_of_date.isoformat(),
        suppliers=counts.suppliers,
        shipments=counts.shipments,
        observations=counts.observations,
        events=counts.events,
        assessments=int(assessments),
        alerts=int(alerts),
        model_version=version,
        duration_seconds=round(time.perf_counter() - start, 2),
    )
    audit.record(
        session,
        actor=actor,
        action="demo.reset",
        details={"counts": asdict(result), "model_version": version},
        request_id=request_id,
    )
    return result
