"""Lead-time trend and short-horizon forecast (FR-009, ADR-005, MLR-013).

Weekly mean observed lead time (order → delivery) per supplier, compared with the mean planned
lead time. Forecast: simple exponential smoothing (SES) with alpha chosen by one-step-ahead MAE,
evaluated against a naive last-value forecast on the final 8 weeks.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Shipment

HOLDOUT_WEEKS = 8
HORIZON_WEEKS = 4
MIN_WEEKS_FOR_FORECAST = 8
ALPHAS = tuple(round(a, 1) for a in np.arange(0.1, 1.0, 0.1))


@dataclass
class WeekPoint:
    week_start: date
    observed_mean_lead_time: float | None
    expected_lead_time: float | None
    delivered: int
    delay_rate: float | None


@dataclass
class ForecastPoint:
    week_start: date
    forecast: float
    lower: float
    upper: float


@dataclass
class ForecastEval:
    alpha: float
    holdout_weeks: int
    ses_mae: float
    naive_mae: float


def week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())


def weekly_series(
    session: Session, supplier_id: str, as_of: date, weeks: int, threshold_days: int
) -> list[WeekPoint]:
    first = week_start(as_of) - timedelta(weeks=weeks - 1)
    rows = session.scalars(
        select(Shipment).where(
            Shipment.supplier_id == supplier_id,
            Shipment.status == "delivered",
            Shipment.actual_date >= first,
            Shipment.actual_date <= as_of,
        )
    ).all()
    buckets: dict[date, list[Shipment]] = {}
    for s in rows:
        if s.actual_date is None:
            continue
        buckets.setdefault(week_start(s.actual_date), []).append(s)
    points = []
    for w in range(weeks):
        ws = first + timedelta(weeks=w)
        group = buckets.get(ws, [])
        if group:
            lead = [((s.actual_date or s.order_date) - s.order_date).days for s in group]
            planned = [(s.expected_date - s.order_date).days for s in group]
            late = [
                ((s.actual_date or s.expected_date) - s.expected_date).days > threshold_days
                for s in group
            ]
            points.append(
                WeekPoint(
                    ws,
                    round(float(np.mean(lead)), 2),
                    round(float(np.mean(planned)), 2),
                    len(group),
                    round(sum(late) / len(group), 4),
                )
            )
        else:
            points.append(WeekPoint(ws, None, None, 0, None))
    return points


def _filled(values: list[float | None]) -> list[float]:
    """Forward-fill gaps; leading gaps take the first observed value."""
    first = next((v for v in values if v is not None), None)
    if first is None:
        return []
    out: list[float] = []
    last = first
    for v in values:
        last = v if v is not None else last
        out.append(last)
    return out


def _ses_one_step(series: list[float], alpha: float) -> tuple[list[float], float]:
    """One-step-ahead forecasts for series[1:], and the final level."""
    level = series[0]
    preds = []
    for x in series[1:]:
        preds.append(level)
        level = alpha * x + (1 - alpha) * level
    return preds, level


def fit_ses(series: list[float]) -> tuple[float, float, float]:
    """Return (alpha, final_level, residual_std) using one-step MAE to choose alpha."""
    best: tuple[float, float, float, float] | None = None
    for alpha in ALPHAS:
        preds, level = _ses_one_step(series, alpha)
        errors = np.array(series[1:]) - np.array(preds)
        mae = float(np.mean(np.abs(errors))) if errors.size else 0.0
        std = float(np.std(errors, ddof=1)) if errors.size > 1 else 0.0
        if best is None or mae < best[0] - 1e-12:
            best = (mae, alpha, level, std)
    if best is None:
        raise ValueError("fit_ses needs a non-empty series")
    return best[1], best[2], best[3]


def forecast(points: list[WeekPoint]) -> tuple[list[ForecastPoint], ForecastEval | None]:
    observed = [p.observed_mean_lead_time for p in points]
    if sum(v is not None for v in observed) < MIN_WEEKS_FOR_FORECAST:
        return [], None
    series = _filled(observed)
    alpha, level, std = fit_ses(series)
    last_week = points[-1].week_start
    out = []
    for h in range(1, HORIZON_WEEKS + 1):
        width = 1.96 * std * math.sqrt(1 + (h - 1) * alpha**2)
        out.append(
            ForecastPoint(
                last_week + timedelta(weeks=h),
                round(level, 2),
                round(max(0.0, level - width), 2),
                round(level + width, 2),
            )
        )
    return out, evaluate_holdout(observed)


def evaluate_holdout(values: list[float | None]) -> ForecastEval | None:
    """Backtest on the last HOLDOUT_WEEKS: fit on the earlier weeks (gaps filled there only) and
    score only weeks that were actually observed, so filled-in values never count as hits."""
    if len(values) < HOLDOUT_WEEKS + MIN_WEEKS_FOR_FORECAST:
        return None
    train = _filled(values[:-HOLDOUT_WEEKS])
    test = [v for v in values[-HOLDOUT_WEEKS:] if v is not None]
    if len(train) < MIN_WEEKS_FOR_FORECAST or not test:
        return None
    alpha, level, _ = fit_ses(train)
    ses_mae = float(np.mean(np.abs(np.array(test) - level)))
    naive_mae = float(np.mean(np.abs(np.array(test) - train[-1])))
    return ForecastEval(alpha, HOLDOUT_WEEKS, round(ses_mae, 4), round(naive_mae, 4))


def evaluate_all(
    session: Session, supplier_ids: list[str], as_of: date, threshold_days: int
) -> dict[str, object]:
    """Aggregate SES vs naive MAE over suppliers with enough history (MLR-013)."""
    ses, naive = [], []
    for sid in supplier_ids:
        pts = weekly_series(session, sid, as_of, 52, threshold_days)
        ev = evaluate_holdout([p.observed_mean_lead_time for p in pts])
        if ev is not None:
            ses.append(ev.ses_mae)
            naive.append(ev.naive_mae)
    return {
        "method": "simple exponential smoothing (alpha by one-step MAE)",
        "baseline": "naive last value",
        "target": "weekly mean observed lead time (days), per supplier",
        "holdout_weeks": HOLDOUT_WEEKS,
        "suppliers_evaluated": len(ses),
        "ses_mae": round(float(np.mean(ses)), 4) if ses else None,
        "naive_mae": round(float(np.mean(naive)), 4) if naive else None,
    }
