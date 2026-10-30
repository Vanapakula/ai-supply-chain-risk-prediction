"""Build the deterministic external-event fixture (DR-005, ADR-010).

All events are SYNTHETIC. They imitate the kinds of signals a weather/news feed would
provide, but none describe real events. Run from backend/:

    uv run python -m scripts.build_fixture
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np

FIXTURE_PATH = Path(__file__).resolve().parent.parent / "data" / "fixtures" / "external_events.json"
FIXTURE_SEED = 7
WINDOW_START = date(2025, 2, 1)
AS_OF = date(2026, 9, 30)

# (region, event_type, months, events_per_year, severity_range, duration_range, title, source)
TEMPLATES: list[
    tuple[str, str, tuple[int, ...], int, tuple[int, int], tuple[int, int], str, str]
] = [
    (
        "CN-E",
        "weather",
        (7, 8, 9),
        2,
        (2, 4),
        (2, 5),
        "Typhoon warning near Shanghai-area ports",
        "weather bulletin",
    ),
    (
        "CN-E",
        "port_congestion",
        tuple(range(1, 13)),
        2,
        (2, 3),
        (7, 18),
        "Terminal congestion at Shanghai-area ports",
        "port bulletin",
    ),
    (
        "CN-E",
        "infrastructure",
        (1, 2),
        1,
        (2, 3),
        (7, 14),
        "Holiday-period factory and trucking slowdown",
        "industry notice",
    ),
    (
        "CN-S",
        "weather",
        (6, 7, 8, 9, 10),
        3,
        (2, 4),
        (2, 5),
        "Typhoon warning near Shenzhen-area ports",
        "weather bulletin",
    ),
    (
        "CN-S",
        "infrastructure",
        (1, 2),
        1,
        (2, 3),
        (7, 14),
        "Holiday-period factory and trucking slowdown",
        "industry notice",
    ),
    (
        "VN-N",
        "weather",
        (7, 8, 9, 10),
        2,
        (2, 4),
        (2, 5),
        "Tropical storm affecting Hai Phong port",
        "weather bulletin",
    ),
    (
        "IN-W",
        "weather",
        (6, 7, 8, 9),
        3,
        (2, 4),
        (3, 8),
        "Monsoon flooding on Mumbai-area roads",
        "weather bulletin",
    ),
    (
        "DE-N",
        "weather",
        (12, 1, 2),
        2,
        (2, 3),
        (2, 4),
        "Winter storm affecting Hamburg port operations",
        "weather bulletin",
    ),
    (
        "DE-N",
        "labor_action",
        tuple(range(3, 12)),
        1,
        (2, 4),
        (2, 6),
        "Port workers' strike notice in Hamburg",
        "news digest",
    ),
    (
        "MX-N",
        "infrastructure",
        tuple(range(1, 13)),
        2,
        (2, 3),
        (3, 10),
        "Border-crossing inspection backlog near Monterrey",
        "logistics notice",
    ),
    (
        "US-W",
        "labor_action",
        tuple(range(1, 13)),
        1,
        (2, 3),
        (3, 8),
        "Dock labour slowdown at Los Angeles-area terminals",
        "news digest",
    ),
    (
        "US-W",
        "weather",
        (8, 9, 10),
        1,
        (2, 3),
        (3, 7),
        "Wildfire smoke and road closures in Southern California",
        "weather bulletin",
    ),
    (
        "US-G",
        "weather",
        (8, 9, 10),
        2,
        (3, 5),
        (3, 7),
        "Hurricane watch for the Houston-area coast",
        "weather bulletin",
    ),
    (
        "US-G",
        "weather",
        (1, 2),
        1,
        (2, 3),
        (2, 4),
        "Hard freeze disrupting Gulf Coast trucking",
        "weather bulletin",
    ),
    (
        "CN-E",
        "geopolitical",
        tuple(range(1, 13)),
        1,
        (2, 3),
        (20, 45),
        "Trade-policy documentation changes for exports",
        "policy digest",
    ),
]

SCENARIO_EVENTS = [
    {
        "id": "EVT-SCN-CNE-PORT",
        "event_date": "2026-09-18",
        "end_date": "2026-10-12",
        "region": "CN-E",
        "event_type": "port_congestion",
        "severity": 4,
        "title": "Severe terminal congestion at Shanghai-area ports (synthetic fixture)",
        "description": (
            "Synthetic demo scenario: vessel queues and yard congestion reported at "
            "Shanghai-area terminals. Not a real event."
        ),
        "source_label": "Synthetic fixture: port bulletin",
    }
]


def build() -> dict[str, object]:
    rng = np.random.default_rng(FIXTURE_SEED)
    events: list[dict[str, object]] = []
    for region, etype, months, per_year, (smin, smax), (dmin, dmax), title, src in TEMPLATES:
        for year in (2025, 2026):
            count = int(rng.poisson(per_year))
            for _ in range(count):
                month = int(rng.choice(months))
                start = date(year, month, int(rng.integers(1, 28)))
                if start < WINDOW_START or start > AS_OF:
                    continue
                duration = int(rng.integers(dmin, dmax + 1))
                severity = int(rng.integers(smin, smax + 1))
                events.append(
                    {
                        "event_date": start.isoformat(),
                        "end_date": (start + timedelta(days=duration)).isoformat(),
                        "region": region,
                        "event_type": etype,
                        "severity": severity,
                        "title": f"{title} (synthetic fixture)",
                        "description": (
                            f"Synthetic {src} for demo purposes; severity {severity}/5. "
                            "Not a real event."
                        ),
                        "source_label": f"Synthetic fixture: {src}",
                    }
                )
    events.sort(key=lambda e: (str(e["event_date"]), str(e["region"]), str(e["event_type"])))
    for i, ev in enumerate(events, start=1):
        ev["id"] = f"EVT-{i:04d}"
    events.extend(SCENARIO_EVENTS)
    ordered = [
        {
            k: ev[k]
            for k in (
                "id",
                "event_date",
                "end_date",
                "region",
                "event_type",
                "severity",
                "title",
                "description",
                "source_label",
            )
        }
        for ev in events
    ]
    return {
        "label": "SYNTHETIC FIXTURE — generated events for an educational demo; none are real",
        "generated_by": "backend/scripts/build_fixture.py",
        "seed": FIXTURE_SEED,
        "events": ordered,
    }


def main() -> None:
    FIXTURE_PATH.parent.mkdir(parents=True, exist_ok=True)
    FIXTURE_PATH.write_text(json.dumps(build(), indent=2) + "\n", encoding="utf-8")
    print(f"wrote {FIXTURE_PATH}")


if __name__ == "__main__":
    main()
