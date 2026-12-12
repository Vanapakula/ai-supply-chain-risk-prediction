"""Deterministic SYNTHETIC data generator (DR-001, DR-003, ADR-012).

Everything produced here is fictional. Supplier names are invented, and the delay process is
a documented simulation, so model metrics reflect this generator and not real supply chains.

Delay process (per shipment, logit scale):
    z = supplier_base + supplier_drift(t) + mode_effect + 0.9*tight_lead_time
        + 0.30*severity_known_at_order + 0.30*severity_arriving_in_transit
        + 1.4*upstream_trouble(t) + 1.4*own_trouble(t) + 0.35*cold_chain + season
    delayed ~ Bernoulli(sigmoid(z))
Some drivers (in-transit events, part of the trouble signal) are not observable at order
time, so a model can only partially predict delays — by design.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Any

import numpy as np

from app.constants import REGIONS
from app.services.signals.base import SignalEvent

DATA_START = date(2025, 4, 1)
DEMO_SUPPLIER_ID = "SUP-007"
DEMO_UPSTREAM_ID = "SUP-021"

_PREFIXES = [
    "Amberline",
    "Beacon",
    "Cobalt",
    "Deltaport",
    "Emberly",
    "Falconridge",
    "Northwind",
    "Glacierpoint",
    "Horizonte",
    "Indigo Bay",
    "Juniper",
    "Keystone",
    "Lattice",
    "Meridian",
    "Nimbus",
    "Onyx",
    "Polaris",
    "Quillfield",
    "Riverbend",
    "Sable",
    "Harbor",
    "Tidewater",
    "Upland",
    "Vantage",
    "Willowmere",
    "Zephyr",
    "Cedarcrest",
    "Ironleaf",
    "Silverline",
    "Redwood",
    "Granite Peak",
    "Lumen",
    "Orchid",
    "Pioneer",
    "Quartzite",
    "Rookwood",
    "Sterling",
    "Topaz",
    "Bluefin",
    "Summitview",
]
_SUFFIX_BY_CATEGORY = {
    "electronic_components": "Components",
    "raw_materials": "Raw Materials",
    "packaging": "Packaging Co.",
    "mechanical_parts": "Mechanical",
    "chemicals": "Chemicals",
    "temperature_controlled_materials": "Cold-Chain Materials",
}
_NAME_OVERRIDE = {
    DEMO_SUPPLIER_ID: "Northwind Components",
    DEMO_UPSTREAM_ID: "Harbor Polymer Works",
}

_MODE_EFFECT = {"sea": 0.35, "air": -0.7, "rail": 0.1, "road": -0.2}
_MODE_DAYS = {"sea": 30, "air": 7, "rail": 20, "road": 8}
_OVERSEAS = {"CN-E", "CN-S", "VN-N", "IN-W", "DE-N"}
_DESTINATIONS = [
    "Our Company — Seattle DC (synthetic)",
    "Our Company — Dallas DC (synthetic)",
    "Our Company — Columbus Plant (synthetic)",
]


@dataclass
class Trouble:
    start: date
    end: date
    intensity: float

    def level(self, d: date) -> float:
        return self.intensity if self.start <= d <= self.end else 0.0


@dataclass
class SupplierProfile:
    id: str
    name: str
    tier: int
    region: str
    category: str
    criticality: str
    base_logit: float
    weekly_rate: float
    mode_probs: dict[str, float]
    baseline_lead_time_days: int
    cold_chain_share: float
    troubles: list[Trouble] = field(default_factory=list)
    drift_start: date | None = None
    drift_max: float = 0.0

    def trouble(self, d: date) -> float:
        return max((t.level(d) for t in self.troubles), default=0.0)

    def drift(self, d: date, as_of: date) -> float:
        if self.drift_start is None or d < self.drift_start:
            return 0.0
        span = max(1, (as_of - self.drift_start).days)
        return self.drift_max * min(1.0, (d - self.drift_start).days / span)


@dataclass
class SeedData:
    suppliers: list[dict[str, Any]]
    relationships: list[dict[str, Any]]
    shipments: list[dict[str, Any]]
    observations: list[dict[str, Any]]


def _sigmoid(z: float) -> float:
    return 1.0 / (1.0 + math.exp(-z))


def _mode_probs(region: str) -> dict[str, float]:
    if region in {"CN-E", "CN-S", "DE-N"}:
        return {"sea": 0.62, "air": 0.18, "rail": 0.20, "road": 0.0}
    if region in _OVERSEAS:
        return {"sea": 0.75, "air": 0.25, "rail": 0.0, "road": 0.0}
    return {"sea": 0.0, "air": 0.10, "rail": 0.20, "road": 0.70}


def _build_suppliers(rng: np.random.Generator, as_of: date) -> list[SupplierProfile]:
    regions = list(REGIONS)
    categories = list(_SUFFIX_BY_CATEGORY)
    profiles: list[SupplierProfile] = []
    for i in range(1, 41):
        sid = f"SUP-{i:03d}"
        tier = 1 if i <= 14 else (2 if i <= 30 else 3)
        region = str(rng.choice(regions))
        category = str(rng.choice(categories))
        criticality = str(rng.choice(["low", "medium", "high"], p=[0.3, 0.45, 0.25]))
        base_logit = float(rng.normal(-1.9, 0.55))
        if sid == DEMO_SUPPLIER_ID:
            region, category, criticality, base_logit = (
                "CN-E",
                "temperature_controlled_materials",
                "high",
                -1.6,
            )
        if sid == DEMO_UPSTREAM_ID:
            region, category, base_logit = "CN-S", "chemicals", -1.5
        probs = _mode_probs(region)
        modal = max(probs, key=lambda m: probs[m])
        profile = SupplierProfile(
            id=sid,
            name=_NAME_OVERRIDE.get(sid, f"{_PREFIXES[i - 1]} {_SUFFIX_BY_CATEGORY[category]}"),
            tier=tier,
            region=region,
            category=category,
            criticality=criticality,
            base_logit=base_logit,
            weekly_rate=float(rng.uniform(0.8, 1.4)),
            mode_probs=probs,
            baseline_lead_time_days=_MODE_DAYS[modal],
            cold_chain_share=0.9 if category == "temperature_controlled_materials" else 0.03,
        )
        # Random trouble episodes (upstream disruption that is visible in delivery history).
        for _ in range(int(rng.poisson(1.6))):
            start = DATA_START + timedelta(days=int(rng.integers(0, (as_of - DATA_START).days)))
            length = int(rng.integers(30, 90))
            profile.troubles.append(
                Trouble(start, start + timedelta(days=length), float(rng.uniform(0.5, 1.0)))
            )
        if rng.random() < 0.15:
            profile.drift_start = as_of - timedelta(days=int(rng.integers(60, 150)))
            profile.drift_max = float(rng.uniform(0.4, 0.9))
        profiles.append(profile)

    by_id = {p.id: p for p in profiles}
    # Planted demo scenario (documented in docs/DEMO_SCRIPT.md).
    demo = by_id[DEMO_SUPPLIER_ID]
    demo.troubles = []
    demo.drift_start = as_of - timedelta(days=100)
    demo.drift_max = 1.3
    upstream = by_id[DEMO_UPSTREAM_ID]
    upstream.troubles = [Trouble(as_of - timedelta(days=80), as_of + timedelta(days=60), 1.0)]
    return profiles


def _build_relationships(
    rng: np.random.Generator, profiles: list[SupplierProfile]
) -> list[dict[str, Any]]:
    tier1 = [p.id for p in profiles if p.tier == 1]
    tier2 = [p.id for p in profiles if p.tier == 2]
    tier3 = [p.id for p in profiles if p.tier == 3]
    edges: dict[tuple[str, str], float] = {}

    def link(downstream: list[str], upstream_pool: list[str], lo: int, hi: int) -> None:
        unused = list(upstream_pool)
        rng.shuffle(unused)
        for target in downstream:
            for _ in range(int(rng.integers(lo, hi + 1))):
                src = unused.pop() if unused else str(rng.choice(upstream_pool))
                edges.setdefault((src, target), round(float(rng.uniform(0.3, 0.9)), 2))
        for src in unused:  # every upstream supplier has at least one customer
            edges.setdefault(
                (src, str(rng.choice(downstream))), round(float(rng.uniform(0.3, 0.9)), 2)
            )

    link(tier1, tier2, 1, 2)
    link(tier2, tier3, 1, 1)
    # Demo scenario: Harbor Polymer Works is a heavy upstream dependency of Northwind.
    edges = {k: v for k, v in edges.items() if k[1] != DEMO_SUPPLIER_ID}
    edges[(DEMO_UPSTREAM_ID, DEMO_SUPPLIER_ID)] = 0.85
    edges[("SUP-016", DEMO_SUPPLIER_ID)] = 0.3
    rel_type = {2: "supplies_component", 3: "supplies_material"}
    tiers = {p.id: p.tier for p in profiles}
    return [
        {
            "source_supplier_id": s,
            "target_supplier_id": t,
            "relation_type": rel_type[tiers[s]],
            "weight": w,
            "source": "synthetic_seed",
            "is_synthetic": True,
        }
        for (s, t), w in sorted(edges.items())
    ]


def _event_severity(
    events_by_region: dict[str, list[SignalEvent]], region: str, start: date, end: date
) -> int:
    """Max severity of events in ``region`` overlapping [start, end]."""
    best = 0
    for ev in events_by_region.get(region, []):
        ev_end = ev.end_date or ev.event_date
        if ev.event_date <= end and ev_end >= start:
            best = max(best, ev.severity)
    return best


def generate(seed: int, as_of: date, events: list[SignalEvent]) -> SeedData:
    rng = np.random.default_rng(seed)
    profiles = _build_suppliers(rng, as_of)
    relationships = _build_relationships(rng, profiles)
    by_id = {p.id: p for p in profiles}
    upstream_of: dict[str, list[tuple[str, float]]] = {}
    downstream_of: dict[str, list[str]] = {}
    for r in relationships:
        upstream_of.setdefault(r["target_supplier_id"], []).append(
            (r["source_supplier_id"], r["weight"])
        )
        downstream_of.setdefault(r["source_supplier_id"], []).append(r["target_supplier_id"])
    events_by_region: dict[str, list[SignalEvent]] = {}
    for ev in events:
        events_by_region.setdefault(ev.region, []).append(ev)

    created = datetime.combine(DATA_START, time(0, 0))
    suppliers = [
        {
            "id": p.id,
            "name": p.name,
            "tier": p.tier,
            "country": REGIONS[p.region].country,
            "region": p.region,
            "category": p.category,
            "criticality": p.criticality,
            "baseline_lead_time_days": p.baseline_lead_time_days,
            "source": "synthetic_seed",
            "is_synthetic": True,
            "created_at": created,
        }
        for p in profiles
    ]

    raw_shipments: list[dict[str, Any]] = []
    weeks = (as_of - DATA_START).days // 7 + 1
    for p in profiles:
        modes = list(p.mode_probs)
        mode_p = np.array([p.mode_probs[m] for m in modes])
        for w in range(weeks):
            for _ in range(int(rng.poisson(p.weekly_rate))):
                order_date = DATA_START + timedelta(days=7 * w + int(rng.integers(0, 7)))
                if order_date > as_of:
                    continue
                mode = str(rng.choice(modes, p=mode_p))
                planned = max(2, round(_MODE_DAYS[mode] * float(rng.uniform(0.72, 1.15))))
                expected = order_date + timedelta(days=planned)
                cold = bool(rng.random() < p.cold_chain_share)
                tight = 1.0 if planned / _MODE_DAYS[mode] < 0.85 else 0.0
                sev_known = _event_severity(
                    events_by_region, p.region, order_date - timedelta(days=14), order_date
                )
                sev_transit = _event_severity(
                    events_by_region, p.region, order_date + timedelta(days=1), expected
                )
                upstream = max(
                    (by_id[u].trouble(order_date) * wt for u, wt in upstream_of.get(p.id, [])),
                    default=0.0,
                )
                month = order_date.month
                season = 0.3 if month in (11, 12) else 0.0
                if p.region in {"CN-E", "CN-S"} and month in (1, 2):
                    season += 0.3
                z = (
                    p.base_logit
                    + p.drift(order_date, as_of)
                    + _MODE_EFFECT[mode]
                    + 0.9 * tight
                    + 0.30 * sev_known
                    + 0.30 * sev_transit
                    + 1.4 * upstream
                    + 1.4 * p.trouble(order_date)
                    + (0.35 if cold else 0.0)
                    + season
                )
                delayed = bool(rng.random() < _sigmoid(z))
                if delayed:
                    delay = 3 + round(float(rng.gamma(2.0, 2.5))) + sev_transit
                else:
                    delay = int(rng.integers(-3, 3))
                actual = max(order_date + timedelta(days=1), expected + timedelta(days=delay))
                if p.tier == 1:
                    destination = str(rng.choice(_DESTINATIONS))
                else:
                    customer = str(rng.choice(downstream_of.get(p.id, ["SUP-001"])))
                    destination = f"{by_id[customer].name} plant (synthetic)"
                cancelled = bool(rng.random() < 0.01)
                raw_shipments.append(
                    {
                        "supplier_id": p.id,
                        "origin_region": p.region,
                        "destination": destination,
                        "product_category": p.category,
                        "transport_mode": mode,
                        "order_date": order_date,
                        "expected_date": expected,
                        "_actual": actual,
                        "_cancelled": cancelled,
                        "quantity": int(max(1, round(float(rng.lognormal(6.0, 0.8))))),
                        "is_cold_chain": cold,
                    }
                )

    # Planted demo shipments for the Northwind scenario (open, cold-chain, sea).
    for order_offset, planned, excursion in ((25, 33, True), (12, 31, False)):
        order_date = as_of - timedelta(days=order_offset)
        raw_shipments.append(
            {
                "supplier_id": DEMO_SUPPLIER_ID,
                "origin_region": "CN-E",
                "destination": _DESTINATIONS[0],
                "product_category": "temperature_controlled_materials",
                "transport_mode": "sea",
                "order_date": order_date,
                "expected_date": order_date + timedelta(days=planned),
                "_actual": as_of + timedelta(days=30),
                "_cancelled": False,
                "quantity": 1800,
                "is_cold_chain": True,
                "_scenario": excursion,
            }
        )

    raw_shipments.sort(key=lambda s: (s["order_date"], s["supplier_id"], s["expected_date"]))
    shipments: list[dict[str, Any]] = []
    for i, s in enumerate(raw_shipments, start=1):
        true_end: date = s.pop("_actual")
        is_cancelled: bool = s.pop("_cancelled")
        scenario = bool(s.pop("_scenario", False))
        if is_cancelled:
            status, actual_date = "cancelled", None
        elif true_end <= as_of:
            status, actual_date = "delivered", true_end
        else:
            status, actual_date = "in_transit", None
        s.update(
            id=f"SHP-{i:05d}",
            actual_date=actual_date,
            status=status,
            source="synthetic_seed",
            is_synthetic=True,
            import_batch_id=None,
        )
        s["_scenario"] = scenario
        s["_true_end"] = true_end
        shipments.append(s)

    observations = _temperature_readings(rng, shipments, as_of)
    for s in shipments:
        s.pop("_scenario")
        s.pop("_true_end")
    return SeedData(suppliers, relationships, shipments, observations)


def _temperature_readings(
    rng: np.random.Generator, shipments: list[dict[str, Any]], as_of: date
) -> list[dict[str, Any]]:
    """Synthetic reefer readings every 12h for recent cold-chain shipments."""
    rows: list[dict[str, Any]] = []
    window_start = as_of - timedelta(days=150)
    end_of_as_of = datetime.combine(as_of, time(23, 59))
    for s in shipments:
        if not s["is_cold_chain"] or s["order_date"] < window_start or s["status"] == "cancelled":
            continue
        start = datetime.combine(s["order_date"], time(8, 0))
        end = min(datetime.combine(s["_true_end"], time(8, 0)), end_of_as_of)
        n = max(1, int((end - start).total_seconds() // (12 * 3600)) + 1)
        values = 5.0 + 0.5 * np.sin(np.arange(n) / 3.0) + rng.normal(0, 0.45, n)
        late = s["_true_end"] > s["expected_date"] + timedelta(days=2)
        if s["_scenario"]:
            values[-6:] = [6.1, 7.4, 9.6, 11.4, 10.2, 8.9][-min(6, n) :]
        elif n > 4 and rng.random() < (0.12 if late else 0.03):
            k = int(rng.integers(1, n - 2))
            values[k : k + 2] = rng.uniform(8.8, 11.5, 2)
        for j in range(n):
            rows.append(
                {
                    "shipment_id": s["id"],
                    "supplier_id": s["supplier_id"],
                    "observed_at": start + timedelta(hours=12 * j),
                    "metric": "temperature_c",
                    "value": round(float(np.clip(values[j], -5, 25)), 2),
                    "source": "synthetic_seed",
                    "is_synthetic": True,
                }
            )
    return rows
