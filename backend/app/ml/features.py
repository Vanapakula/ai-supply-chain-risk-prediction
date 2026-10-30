"""Point-in-time feature engineering (TSD §9, MLR-001/002).

Every feature for a shipment ordered on date ``d`` uses only facts knowable on ``d``:
deliveries completed before ``d``, orders placed before ``d``, and events reported on or before
``d``. Outcome fields (actual_date, status) of the scored shipment are never used.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date, timedelta

import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.constants import CRITICALITY_ORDINAL
from app.models import ExternalEvent, Shipment, Supplier, SupplierRelationship

MODES = ("sea", "air", "road", "rail")
MODE_COLUMNS = tuple(f"mode_{m}" for m in MODES)

FEATURE_NAMES: tuple[str, ...] = (
    "planned_lead_time_days",
    "lead_time_ratio",
    "supplier_tier",
    "supplier_criticality",
    "supplier_delay_rate_90d",
    "supplier_shipments_90d",
    "supplier_mean_delay_days_90d",
    "supplier_open_orders",
    "upstream_delay_rate_90d",
    "upstream_count",
    "region_event_severity_14d",
    "region_event_count_30d",
    *MODE_COLUMNS,
    "is_cold_chain",
    "log_quantity",
    "order_month_sin",
    "order_month_cos",
)

# Occlusion groups: one-hot transport mode columns are explained together.
FEATURE_GROUPS: dict[str, tuple[str, ...]] = {
    name: (name,) for name in FEATURE_NAMES if name not in MODE_COLUMNS
}
FEATURE_GROUPS["transport_mode"] = MODE_COLUMNS
FEATURE_GROUPS["order_month"] = ("order_month_sin", "order_month_cos")
del FEATURE_GROUPS["order_month_sin"], FEATURE_GROUPS["order_month_cos"]


@dataclass
class _SupplierHistory:
    actual_ord: np.ndarray  # sorted ordinals of completed deliveries
    delayed_cum: np.ndarray  # cumulative delayed counts aligned with actual_ord
    delay_days_cum: np.ndarray  # cumulative positive delay days
    order_ord: np.ndarray  # sorted ordinals of non-cancelled orders


@dataclass
class FeatureContext:
    """Snapshot of the data needed to compute features at any date."""

    suppliers: dict[str, Supplier]
    upstream: dict[str, list[str]]
    history: dict[str, _SupplierHistory]
    events_by_region: dict[str, list[ExternalEvent]]
    modal_mode: dict[str, str] = field(default_factory=dict)
    modal_cold_chain: dict[str, bool] = field(default_factory=dict)
    median_quantity: dict[str, int] = field(default_factory=dict)


def is_delayed(expected: date, actual: date, threshold_days: int) -> bool:
    return (actual - expected).days > threshold_days


def build_context(session: Session, threshold_days: int) -> FeatureContext:
    suppliers = {s.id: s for s in session.scalars(select(Supplier))}
    upstream: dict[str, list[str]] = {}
    for rel in session.scalars(select(SupplierRelationship)):
        upstream.setdefault(rel.target_supplier_id, []).append(rel.source_supplier_id)
    shipments = list(session.scalars(select(Shipment).where(Shipment.status != "cancelled")))
    events_by_region: dict[str, list[ExternalEvent]] = {}
    for ev in session.scalars(select(ExternalEvent).order_by(ExternalEvent.event_date)):
        events_by_region.setdefault(ev.region, []).append(ev)
    return _context_from_rows(threshold_days, suppliers, upstream, shipments, events_by_region)


def _context_from_rows(
    threshold_days: int,
    suppliers: dict[str, Supplier],
    upstream: dict[str, list[str]],
    shipments: list[Shipment],
    events_by_region: dict[str, list[ExternalEvent]],
) -> FeatureContext:
    by_supplier: dict[str, list[Shipment]] = {sid: [] for sid in suppliers}
    for s in shipments:
        by_supplier.setdefault(s.supplier_id, []).append(s)
    history: dict[str, _SupplierHistory] = {}
    modal_mode: dict[str, str] = {}
    modal_cold: dict[str, bool] = {}
    median_qty: dict[str, int] = {}
    for sid, rows in by_supplier.items():
        done = sorted(
            (s for s in rows if s.actual_date is not None), key=lambda s: s.actual_date or date.min
        )
        actual_ord = np.array([s.actual_date.toordinal() for s in done if s.actual_date], dtype=int)
        delayed = np.array(
            [
                is_delayed(s.expected_date, s.actual_date, threshold_days)
                for s in done
                if s.actual_date
            ],
            dtype=float,
        )
        delay_days = np.array(
            [max(0, (s.actual_date - s.expected_date).days) for s in done if s.actual_date],
            dtype=float,
        )
        history[sid] = _SupplierHistory(
            actual_ord=actual_ord,
            delayed_cum=np.concatenate([[0.0], np.cumsum(delayed)]),
            delay_days_cum=np.concatenate([[0.0], np.cumsum(delay_days)]),
            order_ord=np.sort(np.array([s.order_date.toordinal() for s in rows], dtype=int)),
        )
        if rows:
            modes = pd.Series([s.transport_mode for s in rows])
            modal_mode[sid] = str(modes.mode().sort_values().iloc[0])
            modal_cold[sid] = sum(s.is_cold_chain for s in rows) * 2 > len(rows)
            median_qty[sid] = int(np.median([s.quantity for s in rows]))
    return FeatureContext(
        suppliers=suppliers,
        upstream=upstream,
        history=history,
        events_by_region=events_by_region,
        modal_mode=modal_mode,
        modal_cold_chain=modal_cold,
        median_quantity=median_qty,
    )


def supplier_history_stats(
    ctx: FeatureContext, supplier_id: str, d: date
) -> tuple[float, int, float]:
    """(smoothed delay rate, count, mean delay days) over deliveries in [d-90, d)."""
    h = ctx.history.get(supplier_id)
    if h is None or h.actual_ord.size == 0:
        return (0.5, 0, 0.0)
    hi = int(np.searchsorted(h.actual_ord, d.toordinal(), side="left"))
    lo = int(np.searchsorted(h.actual_ord, (d - timedelta(days=90)).toordinal(), side="left"))
    n = hi - lo
    delayed = float(h.delayed_cum[hi] - h.delayed_cum[lo])
    days = float(h.delay_days_cum[hi] - h.delay_days_cum[lo])
    rate = (delayed + 1.0) / (n + 2.0)
    return (rate, n, days / n if n else 0.0)


def _open_orders(ctx: FeatureContext, supplier_id: str, d: date) -> int:
    h = ctx.history.get(supplier_id)
    if h is None:
        return 0
    ordered = int(np.searchsorted(h.order_ord, d.toordinal(), side="left"))
    delivered = int(np.searchsorted(h.actual_ord, d.toordinal(), side="left"))
    return max(0, ordered - delivered)


def region_event_stats(ctx: FeatureContext, region: str, d: date) -> tuple[int, int]:
    """(max severity reported in [d-14, d] or still active on d, count reported in [d-30, d])."""
    sev = 0
    count = 0
    for ev in ctx.events_by_region.get(region, []):
        if ev.event_date > d:
            break
        active = ev.end_date is not None and ev.end_date >= d
        if ev.event_date >= d - timedelta(days=14) or active:
            sev = max(sev, ev.severity)
        if ev.event_date >= d - timedelta(days=30):
            count += 1
    return sev, count


def feature_row(
    ctx: FeatureContext,
    *,
    supplier_id: str,
    order_date: date,
    planned_lead_time_days: int,
    transport_mode: str,
    quantity: int,
    is_cold_chain: bool,
    origin_region: str,
) -> dict[str, float]:
    sup = ctx.suppliers[supplier_id]
    rate, n, mean_delay = supplier_history_stats(ctx, supplier_id, order_date)
    ups = ctx.upstream.get(supplier_id, [])
    up_rate = max((supplier_history_stats(ctx, u, order_date)[0] for u in ups), default=0.0)
    sev, count = region_event_stats(ctx, origin_region, order_date)
    month_angle = 2 * math.pi * (order_date.month - 1) / 12
    row: dict[str, float] = {
        "planned_lead_time_days": float(planned_lead_time_days),
        "lead_time_ratio": planned_lead_time_days / max(1, sup.baseline_lead_time_days),
        "supplier_tier": float(sup.tier),
        "supplier_criticality": float(CRITICALITY_ORDINAL.get(sup.criticality, 1)),
        "supplier_delay_rate_90d": rate,
        "supplier_shipments_90d": float(n),
        "supplier_mean_delay_days_90d": mean_delay,
        "supplier_open_orders": float(_open_orders(ctx, supplier_id, order_date)),
        "upstream_delay_rate_90d": up_rate,
        "upstream_count": float(len(ups)),
        "region_event_severity_14d": float(sev),
        "region_event_count_30d": float(count),
        "is_cold_chain": 1.0 if is_cold_chain else 0.0,
        "log_quantity": math.log1p(max(0, quantity)),
        "order_month_sin": math.sin(month_angle),
        "order_month_cos": math.cos(month_angle),
    }
    for m in MODES:
        row[f"mode_{m}"] = 1.0 if transport_mode == m else 0.0
    return row


def shipment_features(ctx: FeatureContext, shipments: list[Shipment]) -> pd.DataFrame:
    rows = [
        feature_row(
            ctx,
            supplier_id=s.supplier_id,
            order_date=s.order_date,
            planned_lead_time_days=(s.expected_date - s.order_date).days,
            transport_mode=s.transport_mode,
            quantity=s.quantity,
            is_cold_chain=s.is_cold_chain,
            origin_region=s.origin_region,
        )
        for s in shipments
    ]
    return pd.DataFrame(rows, columns=list(FEATURE_NAMES), index=[s.id for s in shipments])


def reference_order_features(
    ctx: FeatureContext, supplier_id: str, as_of: date
) -> dict[str, float]:
    """Hypothetical standard order placed on ``as_of`` (ADR-003 supplier-level score)."""
    sup = ctx.suppliers[supplier_id]
    return feature_row(
        ctx,
        supplier_id=supplier_id,
        order_date=as_of,
        planned_lead_time_days=sup.baseline_lead_time_days,
        transport_mode=ctx.modal_mode.get(supplier_id, "sea"),
        quantity=ctx.median_quantity.get(supplier_id, 500),
        is_cold_chain=ctx.modal_cold_chain.get(supplier_id, False),
        origin_region=sup.region,
    )


def labeled_shipments(
    session: Session, as_of: date, threshold_days: int
) -> list[tuple[Shipment, int, date]]:
    """Shipments whose outcome is knowable on ``as_of`` (MLR-001, censoring control).

    A shipment is labelled only once ``expected_date + threshold + 1`` has passed — the first day
    on which *either* outcome is certain. Using that label-independent date for inclusion and for
    the split embargo keeps on-time and late shipments on an equal footing. Returns
    (shipment, label, date_label_knowable), ordered by (order_date, id).
    """
    rows = session.scalars(
        select(Shipment)
        .where(Shipment.status != "cancelled")
        .order_by(Shipment.order_date, Shipment.id)
    )
    out: list[tuple[Shipment, int, date]] = []
    for s in rows:
        knowable = s.expected_date + timedelta(days=threshold_days + 1)
        if knowable > as_of:
            continue
        if s.actual_date is not None and s.actual_date <= as_of:
            label = int(is_delayed(s.expected_date, s.actual_date, threshold_days))
        else:
            label = 1  # still undelivered past the threshold: late by definition
        out.append((s, label, knowable))
    return out
