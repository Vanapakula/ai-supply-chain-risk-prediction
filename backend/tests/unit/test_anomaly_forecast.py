"""T-UNIT-003 / T-ML-015 anomaly rules; T-UNIT-004 / T-ML-014 forecasting."""

from __future__ import annotations

from datetime import date, datetime, timedelta

import numpy as np
import pytest
from sqlalchemy import insert
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import Observation
from app.services import anomaly, forecast


def _series(db: Session, values: list[float], shipment: str = "SHP-00001") -> datetime:
    start = datetime(2026, 9, 1, 8)
    db.execute(
        insert(Observation),
        [
            {
                "shipment_id": shipment,
                "supplier_id": "SUP-001",
                "observed_at": start + timedelta(hours=12 * i),
                "metric": "temperature_c",
                "value": v,
                "source": "synthetic_seed",
                "is_synthetic": True,
            }
            for i, v in enumerate(values)
        ],
    )
    db.flush()
    return start


def _flagged(db: Session, settings: Settings, shipment: str = "SHP-00001") -> list[float]:
    found = anomaly.temperature_anomalies(
        db, settings, since=datetime(2026, 1, 1), until=datetime(2026, 12, 31), shipment_id=shipment
    )
    return sorted(a.value for a in found)


@pytest.mark.parametrize(
    ("value", "flag"), [(1.99, True), (2.0, False), (8.0, False), (8.01, True)]
)
def test_t_ml_015_cold_chain_boundaries(
    db: Session, settings: Settings, value: float, flag: bool
) -> None:
    # Wide, varied background so the robust-z rule does not fire for in-range boundary values.
    background = [3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0] * 3
    _series(db, [*background, value], shipment="SHP-00002")
    assert (value in _flagged(db, settings, "SHP-00002")) is flag


def test_t_ml_015_robust_z_threshold() -> None:
    ref = np.array([0.0, 1.0, 2.0, 3.0, 4.0])  # median 2, MAD 1 → z = 0.6745 * (x - 2)
    assert anomaly.robust_z(2 + 3.49 / 0.6745, ref, 0.1) == pytest.approx(3.49)
    assert anomaly.robust_z(2 + 3.51 / 0.6745, ref, 0.1) > 3.5


def test_t_ml_015_mad_zero_uses_floor() -> None:
    ref = np.array([5.0] * 10)
    assert anomaly.robust_z(5.5, ref, 0.1) == pytest.approx(0.6745 * 0.5 / 0.1)


def test_t_unit_003_statistical_outlier_inside_range(db: Session, settings: Settings) -> None:
    _series(db, [5.0, 5.1, 4.9, 5.0, 5.05, 4.95, 5.0, 7.9], shipment="SHP-00003")
    found = anomaly.temperature_anomalies(
        db,
        settings,
        since=datetime(2026, 1, 1),
        until=datetime(2026, 12, 31),
        shipment_id="SHP-00003",
    )
    assert [a.rule for a in found] == ["statistical outlier (robust z)"]
    assert 0 < found[0].severity <= 1


def test_overdue_in_transit_is_lead_time_anomaly(db: Session, settings: Settings) -> None:
    found = anomaly.lead_time_anomalies(
        db, settings, since=date(2026, 1, 1), until=settings.demo_as_of_date
    )
    overdue = [a for a in found if a.rule == "overdue in transit"]
    assert overdue, "seed contains overdue in-transit shipments"
    assert all(a.value > settings.delay_threshold_days for a in overdue)


def _pts(values: list[float | None]) -> list[forecast.WeekPoint]:
    start = date(2026, 1, 5)
    return [
        forecast.WeekPoint(
            start + timedelta(weeks=i), v, 20.0 if v is not None else None, 1 if v else 0, 0.0
        )
        for i, v in enumerate(values)
    ]


def test_t_ml_014_insufficient_history() -> None:
    fc, ev = forecast.forecast(_pts([20.0] * 5 + [None] * 10))
    assert fc == [] and ev is None


def test_t_unit_004_constant_series_forecast_is_flat() -> None:
    fc, ev = forecast.forecast(_pts([20.0] * 20))
    assert len(fc) == forecast.HORIZON_WEEKS
    assert all(p.forecast == 20.0 and p.lower <= p.forecast <= p.upper for p in fc)
    assert ev is not None and ev.ses_mae == 0.0 and ev.naive_mae == 0.0


def test_t_unit_004_alpha_from_grid_and_interval_widens() -> None:
    rng = np.random.default_rng(1)
    values = list(20 + rng.normal(0, 2, 30))
    fc, ev = forecast.forecast(_pts(values))
    assert ev is not None and ev.alpha in forecast.ALPHAS
    widths = [p.upper - p.lower for p in fc]
    assert widths == sorted(widths)
    assert ev.ses_mae >= 0 and ev.naive_mae >= 0


def test_t_unit_004_level_shift_prefers_high_alpha() -> None:
    alpha, level, _ = forecast.fit_ses([10.0] * 10 + [30.0] * 10)
    assert alpha >= 0.8 and level == pytest.approx(30.0, abs=0.5)


def test_gaps_are_forward_filled() -> None:
    assert forecast._filled([None, 3.0, None, 5.0]) == [3.0, 3.0, 3.0, 5.0]
