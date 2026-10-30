"""Builders that turn ORM rows into API payloads (shared by routers)."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import schemas
from app.config import Settings
from app.constants import REGIONS
from app.models import Alert, ExternalEvent, ModelVersion, RiskAssessment, Shipment, Supplier
from app.services.anomaly import Anomaly
from app.services.scoring import BASE_LIMITATIONS


def current_assessments(session: Session, entity_type: str) -> dict[str, RiskAssessment]:
    rows = session.scalars(
        select(RiskAssessment).where(
            RiskAssessment.entity_type == entity_type, RiskAssessment.is_current.is_(True)
        )
    )
    return {r.entity_id: r for r in rows}


def open_alert_ids(session: Session, entity_type: str) -> dict[str, int]:
    rows = session.scalars(
        select(Alert).where(
            Alert.entity_type == entity_type, Alert.status.in_(("open", "in_review"))
        )
    )
    return {a.entity_id: a.id for a in rows}


def supplier_stats(session: Session, as_of: date, threshold: int) -> dict[str, dict[str, Any]]:
    since = as_of - timedelta(days=90)
    stats: dict[str, dict[str, Any]] = defaultdict(lambda: {"n": 0, "on_time": 0, "open": 0})
    for s in session.scalars(select(Shipment).where(Shipment.status != "cancelled")):
        st = stats[s.supplier_id]
        if s.status == "in_transit":
            st["open"] += 1
        elif s.actual_date is not None and since <= s.actual_date <= as_of:
            st["n"] += 1
            st["on_time"] += int((s.actual_date - s.expected_date).days <= threshold)
    return stats


def supplier_items(
    session: Session, settings: Settings, suppliers: list[Supplier] | None = None
) -> list[schemas.SupplierListItem]:
    sups = suppliers if suppliers is not None else list(session.scalars(select(Supplier)))
    ras = current_assessments(session, "supplier")
    alerts = open_alert_ids(session, "supplier")
    stats = supplier_stats(session, settings.demo_as_of_date, settings.delay_threshold_days)
    out = []
    for s in sups:
        ra, st = ras.get(s.id), stats[s.id]
        out.append(
            schemas.SupplierListItem(
                id=s.id,
                name=s.name,
                tier=s.tier,
                region=s.region,
                region_name=REGIONS[s.region].name if s.region in REGIONS else s.region,
                country=s.country,
                category=s.category,
                criticality=s.criticality,
                is_synthetic=s.is_synthetic,
                on_time_rate_90d=round(st["on_time"] / st["n"], 4) if st["n"] else None,
                shipments_90d=st["n"],
                open_shipments=st["open"],
                risk_index=ra.risk_index if ra else None,
                band=ra.band if ra else None,
                probability=ra.probability if ra else None,
                recommended_action=ra.recommended_action if ra else None,
                open_alert_id=alerts.get(s.id),
            )
        )
    return out


def shipment_item(
    s: Shipment, supplier_name: str, ra: RiskAssessment | None, as_of: date, threshold: int
) -> schemas.ShipmentListItem:
    delay = (s.actual_date - s.expected_date).days if s.actual_date else None
    return schemas.ShipmentListItem(
        id=s.id,
        supplier_id=s.supplier_id,
        supplier_name=supplier_name,
        origin_region=s.origin_region,
        destination=s.destination,
        product_category=s.product_category,
        transport_mode=s.transport_mode,
        order_date=s.order_date,
        expected_date=s.expected_date,
        actual_date=s.actual_date,
        status=s.status,
        delay_days=delay,
        is_delayed=(delay > threshold) if delay is not None else None,
        is_overdue=s.status == "in_transit" and (as_of - s.expected_date).days > threshold,
        is_cold_chain=s.is_cold_chain,
        quantity=s.quantity,
        source=s.source,
        is_synthetic=s.is_synthetic,
        risk_index=ra.risk_index if ra else None,
        band=ra.band if ra else None,
        probability=ra.probability if ra else None,
    )


def supplier_names(session: Session) -> dict[str, str]:
    return {row.id: row.name for row in session.execute(select(Supplier.id, Supplier.name))}


def alert_item(a: Alert, names: dict[str, str]) -> schemas.AlertListItem:
    return schemas.AlertListItem(
        id=a.id,
        entity_type=a.entity_type,
        entity_id=a.entity_id,
        supplier_id=a.supplier_id,
        supplier_name=names.get(a.supplier_id, a.supplier_id),
        title=a.title,
        band=a.band,
        risk_index=a.risk_index,
        recommended_action=a.recommended_action,
        action=a.action,
        status=a.status,
        owner=a.owner,
        created_at=a.created_at,
        updated_at=a.updated_at,
        version=a.version,
    )


def assessment_out(session: Session, ra: RiskAssessment) -> schemas.Assessment:
    comp = ra.components or {}
    mv = session.get(ModelVersion, ra.model_version)
    return schemas.Assessment(
        id=ra.id,
        entity_type=ra.entity_type,
        entity_id=ra.entity_id,
        assessed_at=ra.assessed_at,
        as_of_date=ra.as_of_date,
        horizon_days=ra.horizon_days,
        horizon_label=ra.horizon_label,
        probability=ra.probability,
        probability_note=str(comp.get("probability_note", "")),
        observed_late=bool(comp.get("observed_late", False)),
        risk_index=ra.risk_index,
        band=ra.band,
        recommended_action=ra.recommended_action,
        model_version=ra.model_version,
        model_trained_at=mv.trained_at if mv else None,
        components=schemas.Components(**comp.get("values", {})),
        weights=dict(comp.get("weights", {})),
        factors=[schemas.Factor(**f) for f in ra.factors],
        evidence=[schemas.Evidence(**e) for e in ra.evidence],
        limitations=BASE_LIMITATIONS,
    )


def anomaly_out(a: Anomaly) -> schemas.AnomalyOut:
    return schemas.AnomalyOut(**a.__dict__)


def event_out(e: ExternalEvent) -> schemas.ExternalEventOut:
    return schemas.ExternalEventOut(
        id=e.id,
        event_date=e.event_date,
        end_date=e.end_date,
        region=e.region,
        region_name=REGIONS[e.region].name if e.region in REGIONS else e.region,
        event_type=e.event_type,
        severity=e.severity,
        title=e.title,
        description=e.description,
        source_label=e.source_label,
        source=e.source,
        is_synthetic=e.is_synthetic,
    )


def model_summary(session: Session) -> schemas.ModelSummary | None:
    mv = session.scalars(select(ModelVersion).where(ModelVersion.is_active.is_(True))).first()
    if mv is None:
        return None
    md = mv.metadata_json
    return schemas.ModelSummary(
        version=mv.version,
        model_type=mv.model_type,
        trained_at=mv.trained_at,
        seed=mv.seed,
        threshold=float(md.get("threshold", 0.5)),
        features=list(md.get("features", [])),
        split=schemas.SplitInfo(**md["split"]),
        calibrated=bool(md.get("calibrated", False)),
    )


def paginate[T](items: list[T], page: int, page_size: int) -> tuple[list[T], int]:
    start = (page - 1) * page_size
    return items[start : start + page_size], len(items)
