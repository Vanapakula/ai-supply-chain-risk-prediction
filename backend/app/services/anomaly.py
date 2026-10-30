"""Anomaly detection for cold-chain temperatures and shipment lead times (FR-010, ADR-006).

Rules (all thresholds configurable, MLR-014):
* temperature — reading outside [COLD_CHAIN_MIN_C, COLD_CHAIN_MAX_C], or |robust z| above
  ANOMALY_Z_THRESHOLD within that shipment's own series.
* lead_time — a delivered shipment whose delay (actual − expected) has robust z above the
  threshold against the supplier's previous 90 days of deliveries and is late; or an
  in-transit shipment already overdue by more than the delay threshold.
Robust z = 0.6745 · (x − median) / MAD.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import Observation, Shipment

MAD_FLOOR_TEMP = 0.1
MAD_FLOOR_DAYS = 1.0
MIN_REFERENCE = 8


@dataclass(frozen=True)
class Anomaly:
    id: str
    kind: str  # "temperature" | "lead_time"
    supplier_id: str
    shipment_id: str | None
    observed_at: datetime
    value: float
    expected_low: float | None
    expected_high: float | None
    score: float
    severity: float
    rule: str
    description: str


def robust_z(x: float, reference: np.ndarray, mad_floor: float) -> float:
    med = float(np.median(reference))
    mad = max(float(np.median(np.abs(reference - med))), mad_floor)
    return 0.6745 * (x - med) / mad


def temperature_anomalies(
    session: Session,
    settings: Settings,
    *,
    since: datetime,
    until: datetime,
    supplier_id: str | None = None,
    shipment_id: str | None = None,
) -> list[Anomaly]:
    stmt = select(Observation).where(Observation.metric == "temperature_c")
    if supplier_id:
        stmt = stmt.where(Observation.supplier_id == supplier_id)
    if shipment_id:
        stmt = stmt.where(Observation.shipment_id == shipment_id)
    series: dict[str, list[Observation]] = defaultdict(list)
    for obs in session.scalars(stmt.order_by(Observation.observed_at)):
        if obs.shipment_id:
            series[obs.shipment_id].append(obs)
    lo, hi, thr = settings.cold_chain_min_c, settings.cold_chain_max_c, settings.anomaly_z_threshold
    out: list[Anomaly] = []
    for sid, readings in series.items():
        values = np.array([r.value for r in readings])
        for r in readings:
            if not since <= r.observed_at <= until:
                continue
            z = robust_z(r.value, values, MAD_FLOOR_TEMP)
            outside = r.value < lo or r.value > hi
            if not outside and abs(z) <= thr:
                continue
            excursion = (r.value - hi) if r.value > hi else (lo - r.value) if r.value < lo else 0.0
            severity = min(1.0, max(excursion / 4.0 + (0.4 if outside else 0.0), abs(z) / 14.0))
            rule = "outside cold-chain range" if outside else "statistical outlier (robust z)"
            out.append(
                Anomaly(
                    id=f"ANM-T-{sid}-{r.observed_at:%Y%m%d%H}",
                    kind="temperature",
                    supplier_id=r.supplier_id,
                    shipment_id=sid,
                    observed_at=r.observed_at,
                    value=round(r.value, 2),
                    expected_low=lo,
                    expected_high=hi,
                    score=round(abs(z), 2),
                    severity=round(severity, 3),
                    rule=rule,
                    description=(
                        f"Reefer reading {r.value:.1f} °C on shipment {sid} "
                        f"({rule}; expected {lo:g}–{hi:g} °C)."
                    ),
                )
            )
    return out


def lead_time_anomalies(
    session: Session,
    settings: Settings,
    *,
    since: date,
    until: date,
    supplier_id: str | None = None,
    shipment_id: str | None = None,
) -> list[Anomaly]:
    thr_days = settings.delay_threshold_days
    stmt = select(Shipment).where(Shipment.status != "cancelled")
    if supplier_id:
        stmt = stmt.where(Shipment.supplier_id == supplier_id)
    by_supplier: dict[str, list[Shipment]] = defaultdict(list)
    for s in session.scalars(stmt):
        by_supplier[s.supplier_id].append(s)
    out: list[Anomaly] = []
    for sup_id, rows in by_supplier.items():
        delivered = sorted(
            (s for s in rows if s.actual_date is not None), key=lambda s: s.actual_date or date.min
        )
        for s in rows:
            if shipment_id and s.id != shipment_id:
                continue
            if s.actual_date is None:
                overdue = (until - s.expected_date).days
                if s.status == "in_transit" and overdue > thr_days:
                    out.append(
                        Anomaly(
                            id=f"ANM-L-{s.id}",
                            kind="lead_time",
                            supplier_id=sup_id,
                            shipment_id=s.id,
                            observed_at=datetime.combine(until, time(0, 0)),
                            value=float(overdue),
                            expected_low=None,
                            expected_high=float(thr_days),
                            score=float(overdue),
                            severity=round(min(1.0, overdue / 14.0), 3),
                            rule="overdue in transit",
                            description=(
                                f"Shipment {s.id} is still in transit {overdue} days after its "
                                f"expected date ({s.expected_date.isoformat()})."
                            ),
                        )
                    )
                continue
            if not since <= s.actual_date <= until:
                continue
            delay = (s.actual_date - s.expected_date).days
            if delay <= thr_days:
                continue
            ref = np.array(
                [
                    ((r.actual_date or r.expected_date) - r.expected_date).days
                    for r in delivered
                    if r.id != s.id
                    and r.actual_date is not None
                    and s.actual_date - timedelta(days=90) <= r.actual_date < s.actual_date
                ],
                dtype=np.float64,
            )
            if ref.size < MIN_REFERENCE:
                continue
            z = robust_z(float(delay), ref, MAD_FLOOR_DAYS)
            if z <= settings.anomaly_z_threshold:
                continue
            out.append(
                Anomaly(
                    id=f"ANM-L-{s.id}",
                    kind="lead_time",
                    supplier_id=sup_id,
                    shipment_id=s.id,
                    observed_at=datetime.combine(s.actual_date, time(0, 0)),
                    value=float(delay),
                    expected_low=None,
                    expected_high=float(np.median(ref)),
                    score=round(z, 2),
                    severity=round(min(1.0, z / 14.0 + 0.2), 3),
                    rule="unusual delay vs. supplier's last 90 days",
                    description=(
                        f"Shipment {s.id} arrived {delay} days late; typical delay for this "
                        f"supplier was {float(np.median(ref)):.0f} days (robust z {z:.1f})."
                    ),
                )
            )
    return out


def detect(
    session: Session,
    settings: Settings,
    *,
    as_of: date,
    days: int,
    supplier_id: str | None = None,
    shipment_id: str | None = None,
    kind: str | None = None,
) -> list[Anomaly]:
    since = as_of - timedelta(days=days)
    out: list[Anomaly] = []
    if kind in (None, "temperature"):
        out += temperature_anomalies(
            session,
            settings,
            since=datetime.combine(since, time(0, 0)),
            until=datetime.combine(as_of, time(23, 59, 59)),
            supplier_id=supplier_id,
            shipment_id=shipment_id,
        )
    if kind in (None, "lead_time"):
        out += lead_time_anomalies(
            session,
            settings,
            since=since,
            until=as_of,
            supplier_id=supplier_id,
            shipment_id=shipment_id,
        )
    out.sort(key=lambda a: (a.observed_at, a.id), reverse=True)
    return out
