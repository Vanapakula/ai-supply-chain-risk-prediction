"""T-UNIT-001 fusion, T-UNIT-002 bands/actions, T-UNIT-005 network propagation, config validation."""

from __future__ import annotations

import pytest

from app.config import Settings, parse_cutoffs, parse_weights
from app.constants import Band, RecommendedAction
from app.services.network import DECAY, network_score, upstream_paths
from app.services.risk import band_for, composite_index, own_risk, recommended_action

W = {"ml": 0.55, "anomaly": 0.15, "external": 0.15, "network": 0.15}
CUT = (45.0, 60.0, 75.0)


def test_t_unit_001_composite_is_weighted_sum() -> None:
    comp = {"ml": 0.8, "anomaly": 1.0, "external": 0.6, "network": 0.2}
    expected = 100 * (0.55 * 0.8 + 0.15 * 1.0 + 0.15 * 0.6 + 0.15 * 0.2)
    assert abs(composite_index(comp, W) - expected) <= 0.5


def test_t_unit_001_components_are_clamped() -> None:
    assert composite_index({"ml": 2.0, "anomaly": -1, "external": 0, "network": 0}, W) == 55.0


@pytest.mark.parametrize(
    ("index", "band"),
    [
        (0, Band.LOW),
        (44.9, Band.LOW),
        (45, Band.MEDIUM),
        (59.9, Band.MEDIUM),
        (60, Band.HIGH),
        (74.9, Band.HIGH),
        (75, Band.CRITICAL),
        (100, Band.CRITICAL),
    ],
)
def test_t_unit_002_band_cutoffs(index: float, band: Band) -> None:
    assert band_for(index, CUT) is band


def test_t_unit_002_action_mapping() -> None:
    assert recommended_action(Band.LOW) is RecommendedAction.MONITOR
    assert recommended_action(Band.MEDIUM) is RecommendedAction.FLAG
    assert recommended_action(Band.HIGH) is RecommendedAction.ESCALATE
    assert recommended_action(Band.CRITICAL) is RecommendedAction.MITIGATE


def test_own_risk_excludes_network() -> None:
    assert own_risk({"ml": 1, "anomaly": 1, "external": 1, "network": 0}, W) == pytest.approx(1.0)


def test_t_unit_005_propagation_decay_and_two_hop_limit() -> None:
    upstream = {"A": [("B", 0.5)], "B": [("C", 0.8)], "C": [("D", 1.0)]}
    own = {"B": 0.4, "C": 1.0, "D": 1.0}
    paths = {p.upstream_id: p for p in upstream_paths("A", upstream, own)}
    assert set(paths) == {"B", "C"}  # D is 3 hops away
    assert paths["B"].contribution == pytest.approx(0.5 * 0.4)
    assert paths["C"].contribution == pytest.approx(DECAY * 0.5 * 0.8 * 1.0)
    score, _ = network_score("A", upstream, own)
    assert score == pytest.approx(max(0.2, DECAY * 0.4))


def test_t_unit_005_cycles_terminate() -> None:
    upstream = {"A": [("B", 1.0)], "B": [("A", 1.0)]}
    score, paths = network_score("A", upstream, {"A": 1.0, "B": 0.5})
    assert [p.upstream_id for p in paths] == ["B"]
    assert score == pytest.approx(0.5)


def test_no_upstream_gives_zero() -> None:
    assert network_score("X", {}, {})[0] == 0.0


@pytest.mark.parametrize(
    "raw",
    [
        "ml=0.5,anomaly=0.5",
        "ml=0.6,anomaly=0.15,external=0.15,network=0.15",
        "ml=-1,anomaly=1,external=0.5,network=0.5",
    ],
)
def test_invalid_weights_rejected(raw: str) -> None:
    with pytest.raises(ValueError):
        parse_weights(raw)


@pytest.mark.parametrize("raw", ["50,40,70", "0,50,70", "25,50", "25,50,100"])
def test_invalid_cutoffs_rejected(raw: str) -> None:
    with pytest.raises(ValueError):
        parse_cutoffs(raw)


def test_settings_reject_wildcard_cors() -> None:
    with pytest.raises(ValueError):
        Settings(cors_origins="*")
