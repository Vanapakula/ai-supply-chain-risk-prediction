"""Score suppliers and open shipments, store assessments, upsert alerts (FR-006/013/014)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Any

import pandas as pd
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import Settings
from app.constants import Band, EntityType
from app.ml.explain import occlusion_factors
from app.ml.features import (
    FEATURE_NAMES,
    build_context,
    reference_order_features,
    shipment_features,
    supplier_history_stats,
)
from app.ml.registry import LoadedModel, load_active_model
from app.models import (
    Alert,
    ExternalEvent,
    RiskAssessment,
    Shipment,
    Supplier,
    SupplierRelationship,
)
from app.services import anomaly as anomaly_svc
from app.services import audit
from app.services.network import network_score
from app.services.risk import band_for, composite_index, own_risk, recommended_action

EXTERNAL_WINDOW_DAYS = 14
ANOMALY_WINDOW_DAYS = 14
SUPPLIER_ANOMALY_WINDOW_DAYS = 30
ALERT_BANDS = {Band.MEDIUM, Band.HIGH, Band.CRITICAL}

BASE_LIMITATIONS = [
    "Synthetic demo data: this estimate reflects the demo generator, not a real supplier.",
    "The risk index is a weighted heuristic of four signals; it is not a probability.",
    "Factor contributions are approximate (occlusion) and ignore feature interactions.",
    "The network component is a graph propagation heuristic, not a graph neural network.",
]


@dataclass
class ScoreSummary:
    suppliers: int
    shipments: int
    alerts_created: int
    alerts_reassessed: int
    model_version: str


def active_events(session: Session, as_of: date) -> dict[str, list[ExternalEvent]]:
    lo = as_of - timedelta(days=EXTERNAL_WINDOW_DAYS)
    out: dict[str, list[ExternalEvent]] = {}
    for ev in session.scalars(select(ExternalEvent).where(ExternalEvent.event_date <= as_of)):
        end = ev.end_date or ev.event_date
        if end >= lo:
            out.setdefault(ev.region, []).append(ev)
    for evs in out.values():
        evs.sort(key=lambda e: (-e.severity, e.event_date))
    return out


def probability_note(threshold_days: int) -> str:
    return (
        f"Estimated likelihood of a delay of more than {threshold_days} days, calibrated on "
        "synthetic validation data. It is an estimate, not a guarantee."
    )


def _event_evidence(evs: list[ExternalEvent]) -> list[dict[str, Any]]:
    return [
        {
            "kind": "event",
            "ref_id": e.id,
            "summary": f"{e.title} — severity {e.severity}/5 ({e.source_label})",
            "occurred_at": e.event_date.isoformat(),
        }
        for e in evs[:3]
    ]


def _anomaly_evidence(items: list[anomaly_svc.Anomaly]) -> list[dict[str, Any]]:
    ranked = sorted(items, key=lambda a: a.severity, reverse=True)[:3]
    return [
        {
            "kind": "anomaly",
            "ref_id": a.id,
            "summary": a.description,
            "occurred_at": a.observed_at.isoformat(),
        }
        for a in ranked
    ]


def rescore_all(
    session: Session, settings: Settings, *, actor: str = "system", request_id: str | None = None
) -> ScoreSummary:
    as_of, thr, weights = settings.demo_as_of_date, settings.delay_threshold_days, settings.weights
    model: LoadedModel = load_active_model(session, settings)
    ctx = build_context(session, thr)
    suppliers = {s.id: s for s in session.scalars(select(Supplier).order_by(Supplier.id))}
    upstream: dict[str, list[tuple[str, float]]] = {}
    for rel in session.scalars(select(SupplierRelationship).order_by(SupplierRelationship.id)):
        upstream.setdefault(rel.target_supplier_id, []).append((rel.source_supplier_id, rel.weight))
    events = active_events(session, as_of)
    anomalies = anomaly_svc.detect(
        session, settings, as_of=as_of, days=SUPPLIER_ANOMALY_WINDOW_DAYS
    )
    recent_cut = datetime.combine(as_of - timedelta(days=ANOMALY_WINDOW_DAYS), time(0, 0))
    by_shipment: dict[str, list[anomaly_svc.Anomaly]] = {}
    by_supplier: dict[str, list[anomaly_svc.Anomaly]] = {}
    for a in anomalies:
        by_supplier.setdefault(a.supplier_id, []).append(a)
        if a.shipment_id and a.observed_at >= recent_cut:
            by_shipment.setdefault(a.shipment_id, []).append(a)

    def external(region: str) -> float:
        evs = events.get(region, [])
        return max((e.severity for e in evs), default=0) / 5.0

    # --- supplier-level (reference order as of the as-of date) ---
    sup_ids = list(suppliers)
    Xs = pd.DataFrame(
        [reference_order_features(ctx, sid, as_of) for sid in sup_ids],
        columns=list(FEATURE_NAMES),
        index=sup_ids,
    )
    sup_probs = model.predict_proba(Xs)
    sup_factors = occlusion_factors(model.predict_proba, Xs, model.reference_values)
    sup_comp: dict[str, dict[str, float]] = {}
    for i, sid in enumerate(sup_ids):
        sup_comp[sid] = {
            "ml": float(sup_probs[i]),
            "anomaly": max((a.severity for a in by_supplier.get(sid, [])), default=0.0),
            "external": external(suppliers[sid].region),
        }
    own = {sid: own_risk(c, weights) for sid, c in sup_comp.items()}
    sup_paths = {}
    for sid in sup_ids:
        score, paths = network_score(sid, upstream, own)
        sup_comp[sid]["network"] = score
        sup_paths[sid] = paths

    now = audit.now_utc()
    session.execute(
        update(RiskAssessment).where(RiskAssessment.is_current.is_(True)).values(is_current=False)
    )
    new_assessments: list[RiskAssessment] = []
    note = probability_note(thr)
    for i, sid in enumerate(sup_ids):
        sup = suppliers[sid]
        comp = {k: round(v, 4) for k, v in sup_comp[sid].items()}
        index = composite_index(comp, weights)
        band = band_for(index, settings.cutoffs)
        rate, n, _ = supplier_history_stats(ctx, sid, as_of)
        late = round((rate * (n + 2)) - 1)
        evidence = _event_evidence(events.get(sup.region, []))
        evidence += _anomaly_evidence(by_supplier.get(sid, []))
        for p in sup_paths[sid][:3]:
            if own.get(p.upstream_id, 0) >= 0.4:
                u = suppliers[p.upstream_id]
                evidence.append(
                    {
                        "kind": "upstream",
                        "ref_id": u.id,
                        "summary": (
                            f"Upstream supplier {u.name} (tier {u.tier}, {p.hops} hop"
                            f"{'s' if p.hops > 1 else ''}) has own risk {own[u.id]:.0%}; "
                            f"dependency weight {p.weight:.2f}."
                        ),
                    }
                )
        evidence.append(
            {
                "kind": "history",
                "ref_id": sid,
                "summary": f"{late} of {n} deliveries were late in the last 90 days.",
            }
        )
        new_assessments.append(
            RiskAssessment(
                entity_type=EntityType.SUPPLIER.value,
                entity_id=sid,
                supplier_id=sid,
                assessed_at=now,
                as_of_date=as_of,
                horizon_days=sup.baseline_lead_time_days,
                horizon_label=f"next order (~{sup.baseline_lead_time_days} days)",
                probability=round(float(sup_probs[i]), 4),
                risk_index=index,
                band=band.value,
                recommended_action=recommended_action(band).value,
                model_version=model.version,
                components={"values": comp, "weights": weights, "probability_note": note},
                factors=sup_factors[i],
                evidence=evidence,
                is_current=True,
            )
        )

    # --- open shipments ---
    open_ships = list(
        session.scalars(
            select(Shipment).where(Shipment.status == "in_transit").order_by(Shipment.id)
        )
    )
    predictable = [s for s in open_ships if (as_of - s.expected_date).days <= thr]
    Xo = shipment_features(ctx, predictable)
    probs = (
        dict(zip([s.id for s in predictable], model.predict_proba(Xo), strict=True))
        if predictable
        else {}
    )
    factors = (
        dict(
            zip(
                [s.id for s in predictable],
                occlusion_factors(model.predict_proba, Xo, model.reference_values),
                strict=True,
            )
        )
        if predictable
        else {}
    )
    for s in open_ships:
        overdue = (as_of - s.expected_date).days
        observed_late = s.id not in probs
        comp = {
            "ml": 1.0 if observed_late else round(float(probs[s.id]), 4),
            "anomaly": round(max((a.severity for a in by_shipment.get(s.id, [])), default=0.0), 4),
            "external": round(external(s.origin_region), 4),
            "network": round(sup_comp[s.supplier_id]["network"], 4),
        }
        index = composite_index(comp, weights)
        band = band_for(index, settings.cutoffs)
        evidence = _anomaly_evidence(by_shipment.get(s.id, [])) + _event_evidence(
            events.get(s.origin_region, [])
        )
        ship_note = (
            f"Already {overdue} days past its expected date on the as-of date — this is observed, "
            "not predicted."
            if observed_late
            else note
        )
        new_assessments.append(
            RiskAssessment(
                entity_type=EntityType.SHIPMENT.value,
                entity_id=s.id,
                supplier_id=s.supplier_id,
                assessed_at=now,
                as_of_date=as_of,
                horizon_days=(s.expected_date - s.order_date).days,
                horizon_label=f"by expected delivery {s.expected_date.isoformat()}",
                probability=comp["ml"],
                risk_index=index,
                band=band.value,
                recommended_action=recommended_action(band).value,
                model_version=model.version,
                components={
                    "values": comp,
                    "weights": weights,
                    "probability_note": ship_note,
                    "observed_late": observed_late,
                },
                factors=[] if observed_late else factors[s.id],
                evidence=evidence,
                is_current=True,
            )
        )
    session.add_all(new_assessments)
    session.flush()
    created, reassessed = _upsert_alerts(session, new_assessments, suppliers, actor, request_id)
    audit.record(
        session,
        actor=actor,
        action="risk.rescored",
        details={
            "model_version": model.version,
            "suppliers": len(sup_ids),
            "shipments": len(open_ships),
            "alerts_created": created,
            "alerts_reassessed": reassessed,
        },
        request_id=request_id,
    )
    return ScoreSummary(len(sup_ids), len(open_ships), created, reassessed, model.version)


def _alert_title(a: RiskAssessment, suppliers: dict[str, Supplier]) -> str:
    name = suppliers[a.supplier_id].name
    if a.entity_type == EntityType.SUPPLIER.value:
        return f"{name}: {a.band} supplier delay risk"
    return f"Shipment {a.entity_id} from {name}: {a.band} delay risk"


def _upsert_alerts(
    session: Session,
    assessments: list[RiskAssessment],
    suppliers: dict[str, Supplier],
    actor: str,
    request_id: str | None,
) -> tuple[int, int]:
    open_alerts = {
        (a.entity_type, a.entity_id): a
        for a in session.scalars(select(Alert).where(Alert.status.in_(("open", "in_review"))))
    }
    created = reassessed = 0
    now = audit.now_utc()
    for ra in assessments:
        existing = open_alerts.get((ra.entity_type, ra.entity_id))
        if existing is not None:
            # Never auto-close: only re-link to the newest assessment (DECISIONS 2026-10-22).
            changed = (existing.band, existing.risk_index, existing.recommended_action) != (
                ra.band,
                ra.risk_index,
                ra.recommended_action,
            )
            existing.assessment_id = ra.id
            if changed:
                before = {"band": existing.band, "risk_index": existing.risk_index}
                existing.band, existing.risk_index = ra.band, ra.risk_index
                existing.recommended_action = ra.recommended_action
                existing.title = _alert_title(ra, suppliers)
                existing.updated_at = now
                existing.version += 1
                reassessed += 1
                audit.record(
                    session,
                    actor=actor,
                    action="alert.reassessed",
                    entity_type="alert",
                    entity_id=str(existing.id),
                    details={
                        "changes": {
                            "band": [before["band"], ra.band],
                            "risk_index": [before["risk_index"], ra.risk_index],
                        },
                        "assessment_id": ra.id,
                    },
                    request_id=request_id,
                )
            continue
        if Band(ra.band) not in ALERT_BANDS:
            continue
        alert = Alert(
            entity_type=ra.entity_type,
            entity_id=ra.entity_id,
            supplier_id=ra.supplier_id,
            assessment_id=ra.id,
            title=_alert_title(ra, suppliers),
            band=ra.band,
            risk_index=ra.risk_index,
            recommended_action=ra.recommended_action,
            action=None,
            status="open",
            owner=None,
            created_at=now,
            updated_at=now,
            version=1,
        )
        session.add(alert)
        session.flush()
        created += 1
        audit.record(
            session,
            actor=actor,
            action="alert.created",
            entity_type="alert",
            entity_id=str(alert.id),
            details={
                "band": ra.band,
                "risk_index": ra.risk_index,
                "recommended_action": ra.recommended_action,
                "assessment_id": ra.id,
            },
            request_id=request_id,
        )
    return created, reassessed
