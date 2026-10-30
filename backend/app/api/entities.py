"""Suppliers, shipments, network, anomalies and external events (FR-002…005, 009…012)."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select

from app import schemas, views
from app.api.deps import PAGE_SIZE_MAX, SessionDep, SettingsDep
from app.constants import OUR_COMPANY_ID, OUR_COMPANY_LABEL, REGIONS
from app.models import Alert, ExternalEvent, Observation, Shipment, Supplier, SupplierRelationship
from app.services import anomaly as anomaly_svc
from app.services import forecast
from app.services.network import DECAY, METHOD
from app.services.scoring import active_events

router = APIRouter(prefix="/api", tags=["entities"])

Page = Annotated[int, Query(ge=1)]
PageSize = Annotated[int, Query(ge=1, le=PAGE_SIZE_MAX)]
BandQ = Literal["low", "medium", "high", "critical"]
Order = Literal["asc", "desc"]
_BAND_RANK = {None: -1, "low": 0, "medium": 1, "high": 2, "critical": 3}


def _not_found(code: str, what: str) -> HTTPException:
    return HTTPException(
        status_code=404, detail=f"{what} not found.", headers={"X-Error-Code": code}
    )


@router.get("/suppliers", response_model=schemas.SupplierPage, operation_id="listSuppliers")
def list_suppliers(
    session: SessionDep,
    settings: SettingsDep,
    search: Annotated[str | None, Query(max_length=60)] = None,
    tier: Annotated[int | None, Query(ge=1, le=3)] = None,
    band: BandQ | None = None,
    sort: Literal["risk_index", "name", "on_time_rate_90d", "tier"] = "risk_index",
    order: Order = "desc",
    page: Page = 1,
    page_size: PageSize = 25,
) -> schemas.SupplierPage:
    items = views.supplier_items(session, settings)
    if search:
        q = search.lower()
        items = [i for i in items if q in i.name.lower() or q in i.id.lower()]
    if tier:
        items = [i for i in items if i.tier == tier]
    if band:
        items = [i for i in items if i.band == band]
    items.sort(key=lambda i: i.id)
    keyfn = {
        "risk_index": lambda i: (i.risk_index is not None, i.risk_index or 0.0),
        "name": lambda i: i.name.lower(),
        "on_time_rate_90d": lambda i: (i.on_time_rate_90d is not None, i.on_time_rate_90d or 0.0),
        "tier": lambda i: i.tier,
    }[sort]
    items.sort(key=keyfn, reverse=order == "desc")
    page_items, total = views.paginate(items, page, page_size)
    return schemas.SupplierPage(items=page_items, total=total, page=page, page_size=page_size)


def _neighbors(
    session: SessionDep, supplier_id: str, upstream: bool
) -> list[schemas.NetworkNeighbor]:
    col = (
        SupplierRelationship.target_supplier_id
        if upstream
        else SupplierRelationship.source_supplier_id
    )
    rels = list(session.scalars(select(SupplierRelationship).where(col == supplier_id)))
    ras = views.current_assessments(session, "supplier")
    out = []
    for r in rels:
        other_id = r.source_supplier_id if upstream else r.target_supplier_id
        other = session.get(Supplier, other_id)
        if other is None:
            continue
        ra = ras.get(other_id)
        out.append(
            schemas.NetworkNeighbor(
                id=other.id,
                name=other.name,
                tier=other.tier,
                band=ra.band if ra else None,
                risk_index=ra.risk_index if ra else None,
                relation_type=r.relation_type,
                weight=r.weight,
            )
        )
    return sorted(out, key=lambda n: -(n.risk_index or 0))


@router.get(
    "/suppliers/{supplier_id}",
    response_model=schemas.SupplierDetail,
    responses={404: {"model": schemas.ErrorResponse}},
    operation_id="getSupplier",
)
def get_supplier(
    supplier_id: str, session: SessionDep, settings: SettingsDep
) -> schemas.SupplierDetail:
    sup = session.get(Supplier, supplier_id)
    if sup is None:
        raise _not_found("supplier_not_found", "Supplier")
    as_of, thr = settings.demo_as_of_date, settings.delay_threshold_days
    item = views.supplier_items(session, settings, [sup])[0]
    ra = views.current_assessments(session, "supplier").get(supplier_id)
    ship_ras = views.current_assessments(session, "shipment")
    recent = session.scalars(
        select(Shipment)
        .where(Shipment.supplier_id == supplier_id)
        .order_by(Shipment.order_date.desc(), Shipment.id)
        .limit(10)
    )
    names = views.supplier_names(session)
    alerts = session.scalars(
        select(Alert).where(Alert.supplier_id == supplier_id).order_by(Alert.updated_at.desc())
    )
    anomalies = anomaly_svc.detect(session, settings, as_of=as_of, days=90, supplier_id=supplier_id)
    return schemas.SupplierDetail(
        supplier=schemas.SupplierDetailInfo(
            **item.model_dump(), baseline_lead_time_days=sup.baseline_lead_time_days
        ),
        assessment=views.assessment_out(session, ra) if ra else None,
        upstream=_neighbors(session, supplier_id, upstream=True),
        downstream=_neighbors(session, supplier_id, upstream=False),
        recent_shipments=[
            views.shipment_item(s, sup.name, ship_ras.get(s.id), as_of, thr) for s in recent
        ],
        anomalies=[views.anomaly_out(a) for a in anomalies[:20]],
        events=[views.event_out(e) for e in active_events(session, as_of).get(sup.region, [])],
        alerts=[views.alert_item(a, names) for a in alerts],
    )


@router.get(
    "/suppliers/{supplier_id}/trend",
    response_model=schemas.SupplierTrend,
    responses={404: {"model": schemas.ErrorResponse}},
    operation_id="getSupplierTrend",
)
def supplier_trend(
    supplier_id: str,
    session: SessionDep,
    settings: SettingsDep,
    weeks: Annotated[int, Query(ge=12, le=78)] = 26,
) -> schemas.SupplierTrend:
    if session.get(Supplier, supplier_id) is None:
        raise _not_found("supplier_not_found", "Supplier")
    pts = forecast.weekly_series(
        session, supplier_id, settings.demo_as_of_date, weeks, settings.delay_threshold_days
    )
    fc, ev = forecast.forecast(pts)
    return schemas.SupplierTrend(
        supplier_id=supplier_id,
        points=[schemas.TrendPoint(**p.__dict__) for p in pts],
        forecast=[schemas.ForecastPoint(**f.__dict__) for f in fc],
        evaluation=schemas.ForecastEval(**ev.__dict__) if ev else None,
        message=None
        if fc
        else "Not enough history to forecast (need at least 8 weeks with deliveries).",
    )


@router.get("/shipments", response_model=schemas.ShipmentPage, operation_id="listShipments")
def list_shipments(
    session: SessionDep,
    settings: SettingsDep,
    supplier_id: Annotated[str | None, Query(max_length=32)] = None,
    status: Literal["in_transit", "delivered", "cancelled"] | None = None,
    band: BandQ | None = None,
    search: Annotated[str | None, Query(max_length=60)] = None,
    cold_chain: bool | None = None,
    sort: Literal["risk_index", "order_date", "expected_date", "id"] = "order_date",
    order: Order = "desc",
    page: Page = 1,
    page_size: PageSize = 25,
) -> schemas.ShipmentPage:
    stmt = select(Shipment)
    if supplier_id:
        stmt = stmt.where(Shipment.supplier_id == supplier_id)
    if status:
        stmt = stmt.where(Shipment.status == status)
    if cold_chain is not None:
        stmt = stmt.where(Shipment.is_cold_chain.is_(cold_chain))
    rows = list(session.scalars(stmt))
    names = views.supplier_names(session)
    ras = views.current_assessments(session, "shipment")
    as_of, thr = settings.demo_as_of_date, settings.delay_threshold_days
    items = [
        views.shipment_item(s, names.get(s.supplier_id, s.supplier_id), ras.get(s.id), as_of, thr)
        for s in rows
    ]
    if band:
        items = [i for i in items if i.band == band]
    if search:
        q = search.lower()
        items = [
            i
            for i in items
            if q in i.id.lower() or q in i.supplier_name.lower() or q in i.destination.lower()
        ]
    items.sort(key=lambda i: i.id)
    keyfn = {
        "risk_index": lambda i: (i.risk_index is not None, i.risk_index or 0.0),
        "order_date": lambda i: i.order_date,
        "expected_date": lambda i: i.expected_date,
        "id": lambda i: i.id,
    }[sort]
    items.sort(key=keyfn, reverse=order == "desc")
    page_items, total = views.paginate(items, page, page_size)
    return schemas.ShipmentPage(items=page_items, total=total, page=page, page_size=page_size)


@router.get(
    "/shipments/{shipment_id}",
    response_model=schemas.ShipmentDetail,
    responses={404: {"model": schemas.ErrorResponse}},
    operation_id="getShipment",
)
def get_shipment(
    shipment_id: str, session: SessionDep, settings: SettingsDep
) -> schemas.ShipmentDetail:
    s = session.get(Shipment, shipment_id)
    if s is None:
        raise _not_found("shipment_not_found", "Shipment")
    as_of, thr = settings.demo_as_of_date, settings.delay_threshold_days
    ra = views.current_assessments(session, "shipment").get(shipment_id)
    names = views.supplier_names(session)
    obs = session.scalars(
        select(Observation)
        .where(Observation.shipment_id == shipment_id)
        .order_by(Observation.observed_at)
    )
    anomalies = anomaly_svc.detect(
        session, settings, as_of=as_of, days=365, shipment_id=shipment_id
    )
    end = s.actual_date or as_of
    events = [
        e
        for e in session.scalars(
            select(ExternalEvent).where(ExternalEvent.region == s.origin_region)
        )
        if e.event_date <= min(end, as_of)
        and (e.end_date or e.event_date) >= s.order_date - timedelta(days=14)
    ]
    alerts = session.scalars(
        select(Alert).where(Alert.entity_type == "shipment", Alert.entity_id == shipment_id)
    )
    note = None
    if ra is None:
        note = (
            "Risk is assessed for open (in-transit) shipments only. "
            "This shipment's actual outcome is shown instead."
        )
    return schemas.ShipmentDetail(
        shipment=views.shipment_item(s, names.get(s.supplier_id, s.supplier_id), ra, as_of, thr),
        assessment=views.assessment_out(session, ra) if ra else None,
        assessment_note=note,
        observations=[
            schemas.ObservationOut(observed_at=o.observed_at, metric=o.metric, value=o.value)
            for o in obs
        ],
        anomalies=[views.anomaly_out(a) for a in anomalies],
        events=[
            views.event_out(e) for e in sorted(events, key=lambda e: e.event_date, reverse=True)
        ],
        alerts=[views.alert_item(a, names) for a in alerts],
    )


@router.get("/anomalies", response_model=list[schemas.AnomalyOut], operation_id="listAnomalies")
def list_anomalies(
    session: SessionDep,
    settings: SettingsDep,
    supplier_id: Annotated[str | None, Query(max_length=32)] = None,
    shipment_id: Annotated[str | None, Query(max_length=32)] = None,
    kind: Literal["temperature", "lead_time"] | None = None,
    days: Annotated[int, Query(ge=1, le=365)] = 90,
) -> list[schemas.AnomalyOut]:
    found = anomaly_svc.detect(
        session,
        settings,
        as_of=settings.demo_as_of_date,
        days=days,
        supplier_id=supplier_id,
        shipment_id=shipment_id,
        kind=kind,
    )
    return [views.anomaly_out(a) for a in found]


@router.get("/network", response_model=schemas.NetworkGraph, operation_id="getNetwork")
def get_network(session: SessionDep) -> schemas.NetworkGraph:
    ras = views.current_assessments(session, "supplier")
    sups = list(session.scalars(select(Supplier).order_by(Supplier.tier, Supplier.id)))
    nodes = [
        schemas.NetworkNode(
            id=OUR_COMPANY_ID,
            label=OUR_COMPANY_LABEL,
            tier=0,
            region=None,
            band=None,
            risk_index=None,
            network_score=None,
            is_synthetic=True,
        )
    ]
    for s in sups:
        ra = ras.get(s.id)
        comp = (ra.components or {}).get("values", {}) if ra else {}
        nodes.append(
            schemas.NetworkNode(
                id=s.id,
                label=s.name,
                tier=s.tier,
                region=s.region,
                band=ra.band if ra else None,
                risk_index=ra.risk_index if ra else None,
                network_score=comp.get("network"),
                is_synthetic=s.is_synthetic,
            )
        )
    edges = [
        schemas.NetworkEdge(
            source=r.source_supplier_id,
            target=r.target_supplier_id,
            relation_type=r.relation_type,
            weight=r.weight,
        )
        for r in session.scalars(select(SupplierRelationship).order_by(SupplierRelationship.id))
    ]
    edges += [
        schemas.NetworkEdge(
            source=s.id, target=OUR_COMPANY_ID, relation_type="supplies_component", weight=1.0
        )
        for s in sups
        if s.tier == 1
    ]
    return schemas.NetworkGraph(nodes=nodes, edges=edges, method=METHOD, decay=DECAY)


@router.get(
    "/signals/events",
    response_model=list[schemas.ExternalEventOut],
    operation_id="listExternalEvents",
)
def list_events(
    session: SessionDep,
    region: Annotated[str | None, Query(max_length=8)] = None,
    since: date | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> list[schemas.ExternalEventOut]:
    if region is not None and region not in REGIONS:
        raise HTTPException(
            status_code=422,
            detail="Unknown region code.",
            headers={"X-Error-Code": "invalid_region"},
        )
    stmt = select(ExternalEvent)
    if region:
        stmt = stmt.where(ExternalEvent.region == region)
    if since:
        stmt = stmt.where(ExternalEvent.event_date >= since)
    rows = session.scalars(
        stmt.order_by(ExternalEvent.event_date.desc(), ExternalEvent.id).limit(limit)
    )
    return [views.event_out(e) for e in rows]
