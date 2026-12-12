"""Health, readiness, meta and dashboard endpoints (FR-001, FR-020, FR-022)."""

from __future__ import annotations

from collections import Counter
from datetime import date, timedelta

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import select, text

from app import schemas, views
from app.api.deps import SessionDep, SettingsDep
from app.constants import PERSONA_INFO
from app.ml.registry import load_active_model
from app.models import Alert, Shipment
from app.services import dataset
from app.services.forecast import week_start
from app.services.signals import service as signals

router = APIRouter(prefix="/api", tags=["system"])
ops_router = APIRouter(prefix="/api", tags=["ops"])  # liveness/readiness: no persona check
APP_VERSION = "0.1.0"


@ops_router.get("/health", response_model=schemas.Health, operation_id="getHealth")
def health() -> schemas.Health:
    return schemas.Health(status="ok", version=APP_VERSION)


@ops_router.get(
    "/ready",
    response_model=schemas.Readiness,
    responses={503: {"model": schemas.Readiness}},
    operation_id="getReadiness",
)
def ready(session: SessionDep, settings: SettingsDep) -> JSONResponse:
    checks = {"database": False, "model": False, "signals": True}
    try:
        session.execute(text("SELECT 1"))
        checks["database"] = True
    except Exception:
        checks["database"] = False
    try:
        load_active_model(session, settings)
        checks["model"] = True
    except Exception:
        checks["model"] = False
    ok = all(checks.values())
    body = schemas.Readiness(ready=ok, checks=checks).model_dump()
    return JSONResponse(status_code=200 if ok else 503, content=body)


@router.get("/meta", response_model=schemas.Meta, operation_id="getMeta")
def meta(session: SessionDep, settings: SettingsDep) -> schemas.Meta:
    ds = dataset.active_dataset(session)
    return schemas.Meta(
        app_name="AI Supply Chain Risk Prediction (capstone demo)",
        as_of_date=settings.demo_as_of_date,
        data_mode="dataset_pack" if ds is not None and not ds.is_synthetic else "synthetic",
        dataset=schemas.DatasetInfoOut.model_validate(ds) if ds is not None else None,
        disclaimer=dataset.disclaimer_for(ds),
        model=views.model_summary(session),
        signals=schemas.SignalStatus(**signals.status_dict(session, settings)),
        personas=[schemas.PersonaInfo(id=k, **v) for k, v in PERSONA_INFO.items()],
        weights=settings.weights,
        band_cutoffs=list(settings.cutoffs),
        delay_threshold_days=settings.delay_threshold_days,
    )


@router.get(
    "/dashboard/summary",
    response_model=schemas.DashboardSummary,
    operation_id="getDashboardSummary",
)
def dashboard(session: SessionDep, settings: SettingsDep) -> schemas.DashboardSummary:
    as_of, thr = settings.demo_as_of_date, settings.delay_threshold_days
    sup_ras = views.current_assessments(session, "supplier")
    ship_ras = views.current_assessments(session, "shipment")
    sup_bands = Counter(r.band for r in sup_ras.values())
    ship_bands = Counter(r.band for r in ship_ras.values())
    open_alerts = list(
        session.scalars(select(Alert).where(Alert.status.in_(("open", "in_review"))))
    )
    names = views.supplier_names(session)
    items = views.supplier_items(session, settings)
    top = sorted(
        (i for i in items if i.risk_index is not None), key=lambda i: -(i.risk_index or 0)
    )[:5]
    recent = sorted(open_alerts, key=lambda a: (a.updated_at, a.id), reverse=True)[:5]
    first_week = week_start(as_of) - timedelta(weeks=11)
    weeks: dict[date, list[int]] = {first_week + timedelta(weeks=w): [0, 0] for w in range(12)}
    for s in session.scalars(
        select(Shipment).where(Shipment.status == "delivered", Shipment.actual_date >= first_week)
    ):
        if s.actual_date is None or s.actual_date > as_of:
            continue
        bucket = weeks.get(week_start(s.actual_date))
        if bucket is not None:
            bucket[0] += 1
            bucket[1] += int((s.actual_date - s.expected_date).days > thr)
    n_open = len(ship_ras)
    high = sum(1 for r in ship_ras.values() if r.band in ("high", "critical"))
    return schemas.DashboardSummary(
        as_of_date=as_of,
        supplier_bands=schemas.BandCounts(**sup_bands),
        shipment_bands=schemas.BandCounts(**ship_bands),
        open_alerts=len(open_alerts),
        open_alerts_by_action=dict(Counter(a.action or a.recommended_action for a in open_alerts)),
        open_shipments=n_open,
        high_exposure_share=round(high / n_open, 4) if n_open else 0.0,
        top_suppliers=top,
        recent_alerts=[views.alert_item(a, names) for a in recent],
        weekly_trend=[
            schemas.WeeklyTrendPoint(
                week_start=w,
                delivered=d,
                delayed=late,
                delay_rate=round(late / d, 4) if d else None,
            )
            for w, (d, late) in sorted(weeks.items())
        ],
        model=views.model_summary(session),
    )
