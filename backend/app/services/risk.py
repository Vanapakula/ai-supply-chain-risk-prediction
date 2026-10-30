"""Composite risk index, bands and recommended actions (FR-006, ADR-009, TSD §11)."""

from __future__ import annotations

from app.constants import Band, RecommendedAction

ACTION_BY_BAND = {
    Band.LOW: RecommendedAction.MONITOR,
    Band.MEDIUM: RecommendedAction.FLAG,
    Band.HIGH: RecommendedAction.ESCALATE,
    Band.CRITICAL: RecommendedAction.MITIGATE,
}


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def composite_index(components: dict[str, float], weights: dict[str, float]) -> float:
    """Weighted sum of 0–1 components, scaled to 0–100 and rounded to 0.1."""
    total = sum(weights[k] * clamp01(components.get(k, 0.0)) for k in weights)
    return round(100.0 * total, 1)


def band_for(index: float, cutoffs: tuple[float, float, float]) -> Band:
    low_max, medium_max, high_max = cutoffs
    if index < low_max:
        return Band.LOW
    if index < medium_max:
        return Band.MEDIUM
    if index < high_max:
        return Band.HIGH
    return Band.CRITICAL


def recommended_action(band: Band) -> RecommendedAction:
    return ACTION_BY_BAND[band]


def own_risk(components: dict[str, float], weights: dict[str, float]) -> float:
    """Pre-network risk of a supplier: fusion without the network component."""
    keys = ("ml", "anomaly", "external")
    denom = sum(weights[k] for k in keys)
    if denom == 0:
        return 0.0
    return clamp01(sum(weights[k] * clamp01(components.get(k, 0.0)) for k in keys) / denom)
