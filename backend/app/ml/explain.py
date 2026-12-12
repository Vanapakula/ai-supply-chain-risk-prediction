"""Occlusion-based local explanations (MLR-009).

For each feature group we replace the entity's value(s) with the training reference value
(median, or the modal transport mode) and measure how much the calibrated probability changes.
This is an approximation: it ignores feature interactions and is labelled as such in the UI.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import numpy as np
import pandas as pd

from app.ml.features import FEATURE_GROUPS, MODE_COLUMNS

FEATURE_LABELS: dict[str, str] = {
    "planned_lead_time_days": "Planned lead time",
    "lead_time_ratio": "Planned vs. usual lead time",
    "supplier_tier": "Supplier tier",
    "supplier_criticality": "Supplier criticality",
    "supplier_delay_rate_90d": "Supplier late-delivery rate (90 days)",
    "supplier_shipments_90d": "Supplier deliveries in last 90 days",
    "supplier_mean_delay_days_90d": "Supplier average delay (90 days)",
    "supplier_open_orders": "Supplier orders already in flight",
    "upstream_delay_rate_90d": "Upstream supplier late-delivery rate (90 days)",
    "upstream_count": "Number of upstream suppliers",
    "region_event_severity_14d": "External event severity in origin region (14 days)",
    "region_event_count_30d": "External events in origin region (30 days)",
    "transport_mode": "Transport mode",
    "is_cold_chain": "Cold-chain (temperature-controlled) shipment",
    "log_quantity": "Order quantity",
    "order_month": "Order month (seasonality)",
}

_CRITICALITY = {0: "low", 1: "medium", 2: "high"}
_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def display_value(group: str, row: pd.Series) -> str:
    """Human-readable value of a feature group for one row."""
    if group == "transport_mode":
        for col in MODE_COLUMNS:
            if row[col] >= 0.5:
                return col.removeprefix("mode_")
        return "unknown"
    if group == "order_month":
        angle = float(np.arctan2(row["order_month_sin"], row["order_month_cos"]))
        month = round(angle / (2 * np.pi) * 12) % 12
        return _MONTHS[month]
    v = float(row[group])
    if group in {"supplier_delay_rate_90d", "upstream_delay_rate_90d"}:
        return f"{v:.0%}"
    if group == "lead_time_ratio":
        return f"{v:.2f}×"
    if group in {"planned_lead_time_days", "supplier_mean_delay_days_90d"}:
        return f"{v:.1f} days"
    if group == "supplier_criticality":
        return _CRITICALITY.get(round(v), str(v))
    if group == "is_cold_chain":
        return "yes" if v >= 0.5 else "no"
    if group == "log_quantity":
        return f"{np.expm1(v):,.0f} units"
    if group == "region_event_severity_14d":
        return "none" if v == 0 else f"{v:.0f} of 5"
    return f"{v:.0f}"


def occlusion_factors(
    predict: Callable[[pd.DataFrame], np.ndarray],
    X: pd.DataFrame,
    reference: dict[str, float],
    top_k: int = 5,
) -> list[list[dict[str, Any]]]:
    """Return the top-k factors per row of ``X`` (batched: one predict call)."""
    if X.empty:
        return []
    groups = list(FEATURE_GROUPS.items())
    base = predict(X)
    blocks = []
    for _, cols in groups:
        occluded = X.copy()
        for c in cols:
            occluded[c] = reference[c]
        blocks.append(occluded)
    stacked = pd.concat(blocks, ignore_index=True)
    occ_probs = predict(stacked).reshape(len(groups), len(X))
    results: list[list[dict[str, Any]]] = []
    for i in range(len(X)):
        row = X.iloc[i]
        factors: list[dict[str, Any]] = []
        for g, (name, _cols) in enumerate(groups):
            contribution = float(base[i] - occ_probs[g, i])
            factors.append(
                {
                    "feature": name,
                    "label": FEATURE_LABELS[name],
                    "display_value": display_value(name, row),
                    "contribution": round(contribution, 4),
                    "direction": "increases" if contribution >= 0 else "decreases",
                }
            )
        factors.sort(key=lambda f: abs(float(f["contribution"])), reverse=True)
        results.append(factors[:top_k])
    return results


def reference_values(X_train: pd.DataFrame) -> dict[str, float]:
    """Training medians; transport mode set to the most common training mode."""
    ref = {c: float(np.median(X_train[c].to_numpy(dtype=float))) for c in X_train.columns}
    modal = max(MODE_COLUMNS, key=lambda c: float(X_train[c].to_numpy(dtype=float).sum()))
    for c in MODE_COLUMNS:
        ref[c] = 1.0 if c == modal else 0.0
    return ref
